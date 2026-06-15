#!/usr/bin/env python3
"""medrec.py — durable state machine + audit/changelog + resident knowledge graph
for the medication-record workflow.

Pure Python stdlib only (no pip installs) so it also runs inside the Claude Desktop
code sandbox in Phase 2. Phase 1 backend = local files. Phase 2 will swap the backend
to Google Drive without changing this CLI surface.

Data layout (under --data-dir, default $MEDREC_DATA_DIR or ./med-workflow-data):
    graph.json                  single source of truth for the knowledge graph
    workflow-state/<slug>.json  per-resident workflow state
    audit/<slug>.jsonl          append-only audit records (one JSON per line)
    changelog/<slug>.md         human-readable changelog (append-only)

Design notes:
  - The graph is ONE json store that is edited in place (CRUD). There is no separate
    "build" step that could overwrite hand edits — avoiding the plan's build-overwrite trap.
  - Writes are atomic (temp file + os.replace).
  - Dates default to today (UTC) but can be passed with --date for determinism/backfill.
"""
import argparse
import datetime
import json
import os
import re
import sys
import tempfile

STATES = [
    "INTAKE",
    "INGESTED",
    "SUMMARY_DRAFT",
    "SUMMARY_VERIFIED",
    "CONTROLLED_SECOND_REVIEW",
    "SUMMARY_APPROVED",
    "FAXDOC_DRAFT",
    "FAXDOC_VERIFIED",
    "FAXDOC_APPROVED",
    "HUMAN_SENDS_FAX",
    "PERSISTED",
    "DONE",
    "PERSIST_FAILED",
    "ARCHIVED",
]

# Forward-only DAG. Rework edges (*_VERIFIED -> *_DRAFT) allow a returned gate to redo.
# PERSIST_FAILED and ARCHIVED are reachable from any state (failure / discharge can interrupt).
VALID_TRANSITIONS = {
    "INTAKE": {"INGESTED", "SUMMARY_DRAFT"},
    "INGESTED": {"SUMMARY_DRAFT"},
    "SUMMARY_DRAFT": {"SUMMARY_VERIFIED"},
    "SUMMARY_VERIFIED": {"CONTROLLED_SECOND_REVIEW", "SUMMARY_APPROVED", "SUMMARY_DRAFT"},
    "CONTROLLED_SECOND_REVIEW": {"SUMMARY_APPROVED", "SUMMARY_DRAFT"},
    "SUMMARY_APPROVED": {"FAXDOC_DRAFT", "PERSISTED"},
    "FAXDOC_DRAFT": {"FAXDOC_VERIFIED"},
    "FAXDOC_VERIFIED": {"FAXDOC_APPROVED", "FAXDOC_DRAFT"},
    "FAXDOC_APPROVED": {"HUMAN_SENDS_FAX"},
    "HUMAN_SENDS_FAX": {"PERSISTED"},
    "PERSISTED": {"DONE"},
    "DONE": set(),
    "PERSIST_FAILED": {"SUMMARY_DRAFT", "FAXDOC_DRAFT", "PERSISTED"},
    "ARCHIVED": set(),
}
# Gates that require a matching approved audit record before the target state can be set.
APPROVAL_GATED = {
    "SUMMARY_APPROVED": "summary_approval",
    "FAXDOC_APPROVED": "faxdoc_approval",
}


def data_dir(args):
    d = args.data_dir or os.environ.get("MEDREC_DATA_DIR") or os.path.join(os.getcwd(), "med-workflow-data")
    return os.path.abspath(d)


def slug(name):
    s = re.sub(r"[^a-zA-Z0-9]+", "-", name.strip().lower()).strip("-")
    return s or "unknown"


def med_key(name):
    s = re.sub(r"[^a-zA-Z0-9]+", "-", name.strip().lower()).strip("-")
    return s or "unknown-medication"


def today(args):
    if getattr(args, "date", None):
        return args.date
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")


def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _atomic_write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path))
    try:
        with os.fdopen(fd, "w") as f:
            f.write(text)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def _read_json(path, default):
    if not os.path.exists(path):
        return default
    with open(path) as f:
        return json.load(f)


def _append_line(path, line):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a") as f:
        f.write(line + "\n")


def audit_path(args):
    return os.path.join(data_dir(args), "audit", slug(args.resident) + ".jsonl")


def _read_audits(args):
    p = audit_path(args)
    if not os.path.exists(p):
        return []
    out = []
    with open(p) as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def _has_approved_audit(args, gate):
    return any(a.get("gate") == gate and a.get("decision") == "approved" for a in _read_audits(args))


# ---------- state ----------

def state_path(args):
    return os.path.join(data_dir(args), "workflow-state", slug(args.resident) + ".json")


def cmd_state_get(args):
    st = _read_json(state_path(args), {"resident": args.resident, "state": "INTAKE", "history": []})
    print(json.dumps(st, indent=2))


def cmd_state_set(args):
    if args.to not in STATES:
        sys.exit(f"unknown state {args.to!r}; valid: {', '.join(STATES)}")
    p = state_path(args)
    st = _read_json(p, {"resident": args.resident, "state": "INTAKE", "history": []})
    cur = st.get("state", "INTAKE")
    forced = getattr(args, "force", False)

    if not forced:
        # 1) forward-only DAG (PERSIST_FAILED / ARCHIVED always allowed as interrupts)
        if args.to not in ("PERSIST_FAILED", "ARCHIVED"):
            allowed = VALID_TRANSITIONS.get(cur, set())
            if args.to not in allowed and args.to != cur:
                sys.exit(f"invalid transition {cur} -> {args.to}. allowed: {sorted(allowed) or 'none'}. "
                         f"use --force only for recovery.")
        # 2) approval-gated states require a matching approved audit record
        gate = APPROVAL_GATED.get(args.to)
        if gate and not _has_approved_audit(args, gate):
            sys.exit(f"cannot enter {args.to}: no approved '{gate}' audit record exists for "
                     f"{args.resident!r}. Record the human approval first (medrec.py audit add).")
        # 3) if controlled review happened, it must be approved before SUMMARY_APPROVED
        if args.to == "SUMMARY_APPROVED":
            went_controlled = any(h.get("to") == "CONTROLLED_SECOND_REVIEW" for h in st.get("history", []))
            if went_controlled and not _has_approved_audit(args, "controlled_second_review"):
                sys.exit("cannot enter SUMMARY_APPROVED: controlled-substance second review is required "
                         "and has no approved audit record.")

    note = args.note or ""
    if forced:
        note = ("[FORCED] " + note).strip()
    st["history"].append({"from": cur, "to": args.to, "at": now_iso(), "note": note})
    st["state"] = args.to
    st["updated"] = now_iso()
    _atomic_write(p, json.dumps(st, indent=2))
    print(json.dumps({"resident": args.resident, "state": args.to, "from": cur, "forced": forced}, indent=2))


def cmd_state_list(args):
    d = os.path.join(data_dir(args), "workflow-state")
    if not os.path.isdir(d):
        print("[]")
        return
    out = []
    for fn in sorted(os.listdir(d)):
        if fn.endswith(".json"):
            st = _read_json(os.path.join(d, fn), {})
            out.append({"resident": st.get("resident"), "state": st.get("state")})
    print(json.dumps(out, indent=2))


# ---------- audit ----------

def cmd_audit_add(args):
    # Controlled-substance gate = independent SECOND AI review + ONE human approval (no second human required).
    # --second-approver is optional; use it to record the independent AI reviewer id if you want.
    second = getattr(args, "second_approver", None)
    rec = {
        "gate": args.gate,
        "resident": args.resident,
        "approver": args.approver,
        "second_approver": second or "",
        "date": today(args),
        "recorded_at": now_iso(),
        "model_version": getattr(args, "model_version", None) or "",
        "skill_version": getattr(args, "skill_version", None) or "",
        "approved_item": args.item,
        "file_link": args.file_link or "",
        "decision": args.decision,
        "notes": args.notes or "",
    }
    _append_line(audit_path(args), json.dumps(rec))
    md = os.path.join(data_dir(args), "changelog", slug(args.resident) + ".md")
    if not os.path.exists(md):
        _atomic_write(md, f"# Changelog — {args.resident}\n\n")
    line = (f"- **{rec['date']}** [{rec['gate']}] **{rec['decision']}** — {rec['approved_item']} "
            f"(approver: {rec['approver']}"
            + (f" + {rec['second_approver']}" if rec['second_approver'] else "") + ")"
            + (f" — {rec['notes']}" if rec['notes'] else "")
            + (f" — {rec['file_link']}" if rec['file_link'] else ""))
    _append_line(md, line)
    print(json.dumps({"ok": True, "audit": rec}, indent=2))


def cmd_audit_list(args):
    print(json.dumps(_read_audits(args), indent=2))


def cmd_changelog_add(args):
    md = os.path.join(data_dir(args), "changelog", slug(args.resident) + ".md")
    if not os.path.exists(md):
        _atomic_write(md, f"# Changelog — {args.resident}\n\n")
    _append_line(md, f"- **{today(args)}** {args.entry}")
    print(json.dumps({"ok": True}, indent=2))


# ---------- graph ----------

def graph_path(args):
    return os.path.join(data_dir(args), "graph.json")


def _load_graph(args):
    return _read_json(graph_path(args), {"residents": {}})


def _save_graph(args, g):
    _atomic_write(graph_path(args), json.dumps(g, indent=2))


def _resident_node(g, name):
    g.setdefault("residents", {})
    r = g["residents"].setdefault(name, {
        "name": name, "dob": None, "mrn": None, "allergies": None,
        "status": "current", "versions": [], "correspondence": [], "changelog": [],
        "confirmed_slots": {},
    })
    r.setdefault("versions", [])
    r.setdefault("correspondence", [])
    r.setdefault("changelog", [])
    r.setdefault("confirmed_slots", {})
    return r


def cmd_graph_upsert_resident(args):
    g = _load_graph(args)
    r = _resident_node(g, args.name)
    if args.dob is not None:
        r["dob"] = args.dob
    if args.mrn is not None:
        r["mrn"] = args.mrn
    if args.allergies is not None:
        r["allergies"] = args.allergies
    if args.status is not None:
        r["status"] = args.status
    _save_graph(args, g)
    print(json.dumps(r, indent=2))


def cmd_graph_add_version(args):
    g = _load_graph(args)
    r = _resident_node(g, args.resident)
    v = {
        "date": today(args), "file": args.file or "", "approver": args.approver or "",
        "diff": args.diff or "", "recorded_at": now_iso(),
    }
    r["versions"].append(v)
    r["changelog"].append({"date": v["date"], "kind": "version", "summary": args.diff or "new dosage summary version"})
    _save_graph(args, g)
    print(json.dumps(v, indent=2))


def cmd_graph_add_correspondence(args):
    g = _load_graph(args)
    r = _resident_node(g, args.resident)
    c = {
        "date": today(args), "direction": args.direction, "doctor": args.doctor or "",
        "summary": args.summary or "", "summary_version": args.version or "", "recorded_at": now_iso(),
    }
    r["correspondence"].append(c)
    r["changelog"].append({"date": c["date"], "kind": "correspondence",
                           "summary": f"{args.direction} fax {args.doctor or ''}: {args.summary or ''}".strip()})
    _save_graph(args, g)
    print(json.dumps(c, indent=2))


def cmd_graph_confirm_slot(args):
    g = _load_graph(args)
    r = _resident_node(g, args.resident)
    key = med_key(args.medication)
    existing = r["confirmed_slots"].get(key, {})
    history = existing.get("history", [])
    rec = {
        "medication": args.medication,
        "slot": args.slot,
        "confirmed_by": args.confirmed_by,
        "date": today(args),
        "source_sig": args.source_sig or "",
        "notes": args.notes or "",
        "recorded_at": now_iso(),
    }
    if existing:
        history.append({
            "slot": existing.get("slot", ""),
            "confirmed_by": existing.get("confirmed_by", ""),
            "date": existing.get("date", ""),
            "source_sig": existing.get("source_sig", ""),
            "notes": existing.get("notes", ""),
            "recorded_at": existing.get("recorded_at", ""),
        })
    rec["history"] = history
    r["confirmed_slots"][key] = rec
    r["changelog"].append({
        "date": rec["date"],
        "kind": "confirmed_slot",
        "summary": f"{args.medication}: {args.slot} confirmed by {args.confirmed_by}",
    })
    _save_graph(args, g)
    print(json.dumps({"key": key, "confirmed_slot": rec}, indent=2))


def cmd_graph_confirmed_slots(args):
    g = _load_graph(args)
    r = g.get("residents", {}).get(args.resident)
    if not r:
        sys.exit(f"no resident {args.resident!r} in graph")
    print(json.dumps(r.get("confirmed_slots", {}), indent=2))


def cmd_graph_show(args):
    g = _load_graph(args)
    r = g.get("residents", {}).get(args.resident)
    if not r:
        sys.exit(f"no resident {args.resident!r} in graph")
    print(json.dumps(r, indent=2))


def build_parser():
    p = argparse.ArgumentParser(description="medication-record state / audit / graph")
    p.add_argument("--data-dir", help="data root (default $MEDREC_DATA_DIR or ./med-workflow-data)")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("state", help="workflow state")
    ss = s.add_subparsers(dest="sub", required=True)
    g = ss.add_parser("get"); g.add_argument("--resident", required=True); g.set_defaults(func=cmd_state_get)
    se = ss.add_parser("set"); se.add_argument("--resident", required=True); se.add_argument("--to", required=True)
    se.add_argument("--note")
    se.add_argument("--force", action="store_true", help="bypass transition/approval guards (recovery only; logged)")
    se.set_defaults(func=cmd_state_set)
    ls = ss.add_parser("list"); ls.set_defaults(func=cmd_state_list)

    a = sub.add_parser("audit", help="audit / approval records")
    asub = a.add_subparsers(dest="sub", required=True)
    aa = asub.add_parser("add")
    aa.add_argument("--resident", required=True)
    aa.add_argument("--gate", required=True, help="summary_approval | faxdoc_approval | controlled_second_review")
    aa.add_argument("--approver", required=True)
    aa.add_argument("--second-approver", dest="second_approver",
                    help="optional independent AI reviewer id for controlled_second_review")
    aa.add_argument("--item", required=True, help="what was approved, e.g. 'Dosage Summary 2026-06-14'")
    aa.add_argument("--decision", required=True, choices=["approved", "returned"])
    aa.add_argument("--file-link", dest="file_link")
    aa.add_argument("--model-version", dest="model_version", help="model id that produced the artifact")
    aa.add_argument("--skill-version", dest="skill_version", help="skill package version, e.g. medication-record@2026-06-14")
    aa.add_argument("--notes")
    aa.add_argument("--date")
    aa.set_defaults(func=cmd_audit_add)
    al = asub.add_parser("list"); al.add_argument("--resident", required=True); al.set_defaults(func=cmd_audit_list)

    c = sub.add_parser("changelog", help="free-text changelog")
    csub = c.add_subparsers(dest="sub", required=True)
    ca = csub.add_parser("add"); ca.add_argument("--resident", required=True); ca.add_argument("--entry", required=True)
    ca.add_argument("--date"); ca.set_defaults(func=cmd_changelog_add)

    gr = sub.add_parser("graph", help="resident knowledge graph")
    grs = gr.add_subparsers(dest="sub", required=True)
    ur = grs.add_parser("upsert-resident")
    ur.add_argument("--name", required=True); ur.add_argument("--dob"); ur.add_argument("--mrn")
    ur.add_argument("--allergies"); ur.add_argument("--status", choices=["current", "discharged"])
    ur.set_defaults(func=cmd_graph_upsert_resident)
    av = grs.add_parser("add-version")
    av.add_argument("--resident", required=True); av.add_argument("--file"); av.add_argument("--approver")
    av.add_argument("--diff"); av.add_argument("--date"); av.set_defaults(func=cmd_graph_add_version)
    ac = grs.add_parser("add-correspondence")
    ac.add_argument("--resident", required=True)
    ac.add_argument("--direction", required=True, choices=["fax-out", "fax-in"])
    ac.add_argument("--doctor"); ac.add_argument("--summary"); ac.add_argument("--version"); ac.add_argument("--date")
    ac.set_defaults(func=cmd_graph_add_correspondence)
    cs = grs.add_parser("confirm-slot", help="remember a human-confirmed med time slot")
    cs.add_argument("--resident", required=True)
    cs.add_argument("--medication", required=True, help="drug row label, ideally including strength")
    cs.add_argument("--slot", required=True, help="confirmed time slot, e.g. AM, NN, PM, BT, AM+PM")
    cs.add_argument("--confirmed-by", dest="confirmed_by", required=True)
    cs.add_argument("--source-sig", dest="source_sig")
    cs.add_argument("--notes")
    cs.add_argument("--date")
    cs.set_defaults(func=cmd_graph_confirm_slot)
    cl = grs.add_parser("confirmed-slots", help="list remembered human-confirmed med time slots")
    cl.add_argument("--resident", required=True)
    cl.set_defaults(func=cmd_graph_confirmed_slots)
    sh = grs.add_parser("show"); sh.add_argument("--resident", required=True); sh.set_defaults(func=cmd_graph_show)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
