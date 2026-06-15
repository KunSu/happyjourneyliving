#!/usr/bin/env python3
"""Render Medication Dosage Summary Markdown from schema JSON."""
import argparse
import json
import re
import sys


SLOTS = ("AM", "NN", "PM", "BT")


def load_json(path):
    with open(path) as f:
        return json.load(f)


def cell(value):
    if value is None:
        return ""
    return str(value)


def display_total(value):
    if value is None or value == "":
        return "0"
    return str(value)


def markdown_escape(text):
    return str(text or "").replace("|", "\\|").replace("\n", " ").strip()


def marker_symbols(output):
    symbols = []
    for med in output.get("routine_medications", []):
        for value in med.get("time_slots", {}).values():
            if isinstance(value, str):
                for sym in re.findall(r"(\*+)", value):
                    if sym not in symbols:
                        symbols.append(sym)
    return symbols


def default_footnotes(output):
    provided = output.get("footnotes")
    if isinstance(provided, list):
        return [str(item) for item in provided]
    symbols = marker_symbols(output)
    lines = []
    for sym in symbols:
        lines.append(f"`{sym}` See source instruction / parse log for this marked schedule.")
    return lines


def render(output):
    resident = output.get("resident", {})
    name = resident.get("name") or "UNKNOWN RESIDENT"
    dob = resident.get("dob") or "[MISSING - HUMAN GATE]"
    mrn = resident.get("mrn") or "[MISSING - HUMAN GATE]"
    allergies = resident.get("allergies") or "[MISSING - HUMAN GATE]"

    lines = [
        f"MEDICATION DOSAGE SUMMARY - {name}",
        "",
        f"DOB: {dob}        MRN #: {mrn}",
        f"ALLERGIES: {allergies}",
        "",
        "### Routine Medications",
        "",
        "| MEDICATION NAME | AM | NN | PM | BT |",
        "|---|:--:|:--:|:--:|:--:|",
    ]

    for med in output.get("routine_medications", []):
        slots = med.get("time_slots", {})
        lines.append(
            "| "
            + " | ".join(
                [
                    markdown_escape(med.get("drug_name")),
                    markdown_escape(cell(slots.get("AM"))),
                    markdown_escape(cell(slots.get("NN"))),
                    markdown_escape(cell(slots.get("PM"))),
                    markdown_escape(cell(slots.get("BT"))),
                ]
            )
            + " |"
        )

    totals = output.get("totals", {})
    lines.append(
        "| **Total** | "
        + " | ".join(markdown_escape(display_total(totals.get(slot))) for slot in SLOTS)
        + " |"
    )

    lines.extend(["", f"### PRN Medications & Instructions - {name}", ""])
    prns = output.get("prn_medications", [])
    if prns:
        lines.extend(["| MEDICATION NAME | INSTRUCTIONS |", "|---|---|"])
        for prn in prns:
            instruction = prn.get("instruction") or prn.get("instructions") or ""
            lines.append(f"| {markdown_escape(prn.get('drug_name'))} | {markdown_escape(instruction)} |")
    else:
        lines.append(f"{name} has No Current PRN Medications.")

    footnotes = default_footnotes(output)
    if footnotes:
        lines.extend(["", "### Footnotes", ""])
        for item in footnotes:
            lines.append(f"- {item}")

    parse_log = output.get("parse_log", [])
    if parse_log:
        lines.extend(["", "### Human-Gate Flags", ""])
        for item in parse_log:
            blocking = "BLOCKING" if item.get("blocking") else "routine"
            lines.append(
                f"- `{item.get('flag')}` ({blocking}) - "
                f"{item.get('medication_or_field')}: {item.get('detail')}"
            )

    lines.extend(["", output.get("human_gate_prompt", "Approve as-is, or tell me what to change?")])
    return "\n".join(lines).rstrip() + "\n"


def main():
    parser = argparse.ArgumentParser(description="render Medication Dosage Summary Markdown from schema JSON")
    parser.add_argument("json_file")
    parser.add_argument("--out")
    args = parser.parse_args()

    text = render(load_json(args.json_file))
    if args.out:
        with open(args.out, "w") as f:
            f.write(text)
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
