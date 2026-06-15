const path = require("path");
const fs = require("fs");
const DOCX = require("/opt/homebrew/lib/node_modules/docx");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  Header, Footer, AlignmentType, LevelFormat, HeadingLevel, BorderStyle,
  WidthType, ShadingType, VerticalAlign, PageNumber, PageBreak, TabStopType,
  TabStopPosition,
} = DOCX;

// ---------- palette ----------
const NAVY = "1F3A5F";
const BLUE = "2E75B6";
const LIGHT = "EAF1F8";
const GREY = "595959";
const HEADERFILL = "1F3A5F";
const ROWALT = "F4F7FB";
const GREENFILL = "E7F1E4";

const CONTENT = 9360;
const BODY_SIZE = 21;
const TABLE_SIZE = 19;
const SMALL_SIZE = 18;
const H1_SIZE = 30;
const H2_SIZE = 24;
const H3_SIZE = 21;
const CLIENT = "HappyJourneyLiving";
const PROVIDER = "Little Minion AI Studio";
const PROVIDER_EMAIL = "littleminion.ai@gmail.com";
const PROPOSAL_DATE = "2026 年 6 月 15 日";

// ---------- helpers ----------
const border = { style: BorderStyle.SINGLE, size: 1, color: "CCCCCC" };
const borders = { top: border, bottom: border, left: border, right: border };
const cellMargins = { top: 80, bottom: 80, left: 120, right: 120 };

function t(text, opts = {}) { return new TextRun({ text, ...opts }); }

function p(text, opts = {}) {
  return new Paragraph({
    spacing: { after: opts.after ?? 120, before: opts.before ?? 0, line: 276 },
    alignment: opts.align,
    children: Array.isArray(text) ? text : [t(text, opts.run || {})],
    ...(opts.para || {}),
  });
}

function h1(text) {
  return new Paragraph({ heading: HeadingLevel.HEADING_1, children: [t(text)] });
}
function h2(text) {
  return new Paragraph({ heading: HeadingLevel.HEADING_2, children: [t(text)] });
}
function h3(text) {
  return new Paragraph({ heading: HeadingLevel.HEADING_3, children: [t(text)] });
}

function bullet(text, level = 0) {
  return new Paragraph({
    numbering: { reference: "bullets", level },
    spacing: { after: 80, line: 276 },
    children: Array.isArray(text) ? text : [t(text)],
  });
}

function labeled(label, body) {
  return new Paragraph({
    spacing: { after: 100, line: 276 },
    children: [t(label + "  ", { bold: true, color: NAVY, size: BODY_SIZE }), t(body, { size: BODY_SIZE })],
  });
}

function hCell(text, w) {
  return new TableCell({
    borders, width: { size: w, type: WidthType.DXA }, margins: cellMargins,
    shading: { fill: HEADERFILL, type: ShadingType.CLEAR },
    verticalAlign: VerticalAlign.CENTER,
    children: [new Paragraph({ children: [t(text, { bold: true, color: "FFFFFF", size: TABLE_SIZE })] })],
  });
}
function bCell(children, w, opts = {}) {
  return new TableCell({
    borders, width: { size: w, type: WidthType.DXA }, margins: cellMargins,
    shading: opts.fill ? { fill: opts.fill, type: ShadingType.CLEAR } : undefined,
    verticalAlign: VerticalAlign.CENTER,
    children: (Array.isArray(children) ? children : [new Paragraph({
      alignment: opts.align,
      children: [t(String(children), { size: TABLE_SIZE, bold: opts.bold, color: opts.color })],
    })]),
  });
}

function flowCell(title, body, w, opts = {}) {
  return new TableCell({
    borders,
    width: { size: w, type: WidthType.DXA },
    margins: { top: 120, bottom: 120, left: 120, right: 120 },
    shading: { fill: opts.fill || "FFFFFF", type: ShadingType.CLEAR },
    verticalAlign: VerticalAlign.CENTER,
    children: [
      new Paragraph({
        alignment: AlignmentType.CENTER,
        spacing: { after: 40 },
        children: [t(title, { bold: true, color: opts.color || NAVY, size: TABLE_SIZE })],
      }),
      new Paragraph({
        alignment: AlignmentType.CENTER,
        spacing: { after: 0, line: 240 },
        children: [t(body, { color: "333333", size: SMALL_SIZE })],
      }),
    ],
  });
}

// ================= DOCUMENT =================

const cover = [
  new Paragraph({ spacing: { before: 1600, after: 0 }, children: [] }),
  new Paragraph({
    spacing: { after: 60 },
    children: [t("LITTLE MINION AI STUDIO", { bold: true, size: 28, color: BLUE })],
  }),
  new Paragraph({
    border: { bottom: { style: BorderStyle.SINGLE, size: 12, color: BLUE, space: 6 } },
    spacing: { after: 600 },
    children: [t("AI 自动化解决方案 · Automation Proposal", { size: 20, color: GREY })],
  }),
  new Paragraph({
    spacing: { before: 800, after: 200 },
    children: [t("用药记录全流程自动化", { bold: true, size: 56, color: NAVY })],
  }),
  new Paragraph({
    spacing: { after: 120 },
    children: [t("Medication Record Workflow Automation", { size: 30, color: GREY })],
  }),
  new Paragraph({
    spacing: { before: 200, after: 600 },
    children: [t("商业方案与报价建议书 · Business Proposal", { size: 24, color: BLUE, italics: true })],
  }),
  new Paragraph({
    spacing: { before: 1400, after: 60 },
    children: [t("提交对象:", { bold: true, color: NAVY }), t(` ${CLIENT} 运营与合规决策层`)],
  }),
  new Paragraph({ spacing: { after: 60 }, children: [t("方案提供方:", { bold: true, color: NAVY }), t(` ${PROVIDER}`)] }),
  new Paragraph({ spacing: { after: 60 }, children: [t("方案日期:", { bold: true, color: NAVY }), t(` ${PROPOSAL_DATE}`)] }),
  new Paragraph({ spacing: { after: 60 }, children: [t("有效期:", { bold: true, color: NAVY }), t(" 自方案日期起 60 天")] }),
  new Paragraph({ spacing: { after: 60 }, children: [t("联系:", { bold: true, color: NAVY }), t(` ${PROVIDER_EMAIL}`)] }),
  new Paragraph({ children: [new PageBreak()] }),
];

// ----- Executive summary -----
const execSummary = [
  h1("一、执行摘要"),
  p(`${PROVIDER} 建议为 ${CLIENT} 建立一套「用药记录全流程自动化」服务,覆盖每位住户用药记录的新建、更新、医生确认、归档与留痕。Phase 1 由 11 个可独立安装的功能组成,每个功能只负责一个清晰任务,关键节点都由工作人员确认后才继续。Phase 2 追加追踪提醒与定期自查功能。`),
  p([
    t("核心价值:", { bold: true }),
    t("把目前由护理 / 行政人员手工誊抄、核对、写传真信、归档的高风险重复劳动,转化为「AI 起草 + 人工批准」的标准流程。AI 负责繁重的整理、核对、生成与留痕;"),
    t("人始终保留最终临床与合规判断权", { bold: true, color: NAVY }),
    t("。"),
  ]),
  p([
    t("合规定位:", { bold: true }),
    t("全程按受保护健康信息(PHI)对待。Human Gate 不可绕过、受控药物由第二个独立 AI 复核、每一次批准都留审计记录、AI 绝不对外发送任何通信——这四条是本系统的合规底线,直接对应医疗隐私与州法监管要求。"),
  ]),
  p([
    t("投资回报:", { bold: true }),
    t("按 25 位在住住户测算,系统每年可节省约 ", { }),
    t("225 个人工工时、约 $6,750 的人力成本", { bold: true, color: NAVY }),
    t(";Phase 1 系统首年总成本约 $1,680,"),
    t("预计 3 个月内回本,首年净收益约 $5,070(详见第七章)", { bold: true, color: NAVY }),
    t("。系统成熟稳定之后会显著降低因用药差错而引起的运营风险。"),
  ]),
  p([
    t("报价概览:", { bold: true }),
    t("大多数功能初装一次性 $20、月费 $10;生成剂量汇总功能初装 $40、月费 $20。Phase 1 上线 11 个功能,初装合计 "),
    t("$240、月费合计 $120", { bold: true }),
    t(";含 Phase 2 两个增强功能的完整 13 项方案,初装合计 "),
    t("$280、月费合计 $140", { bold: true }),
    t("(详见第八章)。"),
  ]),
];

// ----- Problem statement -----
const problem = [
  h1("二、为什么要做:现状与痛点"),
  p("当前用药记录处理高度依赖人工,主要痛点集中在以下方面:"),
  bullet([t("转录易出错:", { bold: true }), t("住户的完整用药清单(Full Med List)多为扫描件、传真、拍照件,人工誊抄剂量、单位(mg / mcg / u / mEq)、频次极易看错。")]),
  bullet([t("标准不统一:", { bold: true }), t("剂量汇总各人写法不一(例如 Total 行就存在三种口径),导致后续核对、交班、查证困难。")]),
  bullet([t("受控药物风险高:", { bold: true }), t("Schedule II–IV 受控药物(morphine / oxycodone / lorazepam / tramadol 等)一旦剂量出错后果严重,且受 DEA 与州法严管,人工“双人复核”常常流于形式、缺乏留痕。")]),
  bullet([t("缺乏审计轨迹:", { bold: true }), t("谁在何时批准了什么、为什么改药、上一版汇总长什么样——这些信息散落在文件夹和记忆里,面对州查、家属质询或事故调查时难以快速举证。")]),
  bullet([t("对外沟通有泄露风险:", { bold: true }), t("给医生发传真涉及大量 PHI,手工操作既慢又容易把信息发错收件人。")]),
  p([t("本系统针对每一个痛点,都用一个或多个职责单一的功能来解决,并在", { }), t("合规与安全", { bold: true }), t("层面提供明确的控制点。后续章节会用流程图和逐功能说明展开。")]),
];

// ----- Architecture -----
const architecture = [
  h1("三、方案总览:AI 辅助流程"),
  p("系统像一位流程总管,按固定顺序带工作人员完成每一步。每个功能只做自己的任务:有的负责读取记录,有的负责生成汇总,有的负责核对,有的负责审批留痕。整体流程如下:"),
  new Paragraph({
    spacing: { before: 120, after: 120 },
    shading: { fill: LIGHT, type: ShadingType.CLEAR },
    border: { left: { style: BorderStyle.SINGLE, size: 18, color: BLUE, space: 8 } },
    children: [t("上传新的资料 → 读取客户信息图谱 → 生成剂量汇总 → 核对 →（受控药物第二独立 AI 复核）→ 人审批准 → 生成传真文档 → 核对 → 人审批准 →（员工自己传真给医生）→ 归档落盘 + 更新客户信息图谱", { color: NAVY, bold: true })],
  }),
  p([t("三大设计原则贯穿始终:", { bold: true })]),
  bullet([t("人审关卡不可绕过:", { bold: true }), t("任何 AI 产物未经工作人员明确批准,流程不继续、不标记完成。")]),
  bullet([t("AI 不对外发送:", { bold: true }), t("医生沟通只产出可传真的 Word 文档,由员工自己传真 / 发送,AI 不发邮件、不传真。")]),
  bullet([t("每步留痕:", { bold: true }), t("核对问题清单、人审记录、变更日志全部写入住户记录台账,方便日后查证。")]),
  h2("重点业务场景覆盖"),
  bullet([t("新入住 / 新完整用药清单:", { bold: true }), t("从原始清单生成剂量汇总,核对后交人批准,再准备给医生 review/sign 的传真文件。")]),
  bullet([t("用药变更 / 疑似停药:", { bold: true }), t("新增、修改、疑似停药分开呈现。某个药从新清单里消失时,系统只标记“疑似停药”,必须由人确认后才可移除。")]),
  bullet([t("医生沟通 / 离院归档:", { bold: true }), t("医生传真文件统一生成、核对、留痕;住户离院时优先归档而不是删除,保留未来查证需要的历史记录。")]),
  bullet([t("失败不静默:", { bold: true }), t("如果归档、上传或写入记录失败,系统会暴露问题并列出待处理事项,不会假装流程已经完成。")]),
];

function buildWorkflowFlowchart() {
  const steps = [
    ["1. 触发场景", "新入住 / 用药变更 / 医生确认 / 离院归档", "EAF1F8", NAVY],
    ["2. 读取资料", "原始用药清单 + 当前剂量汇总 + 过敏信息 + 医生往来信息", "F4F7FB", NAVY],
    ["3. 生成草稿", "剂量汇总或 fax-ready Word 文档", "F4F7FB", NAVY],
    ["4. AI 核对", "逐项比对原始资料,提示剂量、单位、频次、版本和收件信息风险", "F4F7FB", NAVY],
    ["5. 人工批准", "工作人员确认、退回修改;受控药物先做第二次独立复核", "E7F1E4", "3D6B33"],
    ["6. 归档留痕", "保存最新版与历史版,更新住户时间线、审批记录和医生往来", "EAF1F8", NAVY],
  ];
  const arrowRow = () => new TableRow({
    children: [new TableCell({
      borders,
      width: { size: CONTENT, type: WidthType.DXA },
      margins: { top: 30, bottom: 30, left: 120, right: 120 },
      children: [new Paragraph({
        alignment: AlignmentType.CENTER,
        spacing: { after: 0 },
        children: [t("↓", { bold: true, color: BLUE, size: H2_SIZE })],
      })],
    })],
  });
  const rows = [];
  steps.forEach((s, i) => {
    rows.push(new TableRow({ children: [flowCell(s[0], s[1], CONTENT, { fill: s[2], color: s[3] })] }));
    if (i < steps.length - 1) rows.push(arrowRow());
  });
  return new Table({
    width: { size: CONTENT, type: WidthType.DXA },
    columnWidths: [CONTENT],
    rows,
  });
}

const coverageRows = [
  ["新入住 / 新完整用药清单", "从原始清单生成剂量汇总,核对后交人审批。", "已批准剂量汇总 + 医生确认传真"],
  ["用药新增或变更", "先读取既往记录,再生成新增 / 修改 / 疑似停药清单。", "更新版剂量汇总 + 变更记录"],
  ["疑似停药", "药品从新清单消失时只标记,不自动删除。", "工作人员确认后才移除或保留"],
  ["受控药物", "触发第二次独立复核,差异交人确认。", "受控药复核记录 + 审批留痕"],
  ["医生 review / sign", "生成传真 Word,核对医生、页数、汇总版本。", "fax-ready Word + 往来记录"],
  ["离院 / 归档", "优先归档,保留历史版本和审批线索。", "住户状态更新 + 可查历史记录"],
];

function buildCoverageTable() {
  const wUse = 2500, wHow = 4100, wOut = 2760;
  const head = new TableRow({ tableHeader: true, children: [
    hCell("现有 use case", wUse), hCell("系统如何覆盖", wHow), hCell("输出 / 风险控制", wOut),
  ]});
  const rows = coverageRows.map((r, i) => new TableRow({
    children: [
      bCell(r[0], wUse, { fill: i % 2 ? ROWALT : "FFFFFF", bold: true, color: NAVY }),
      bCell(r[1], wHow, { fill: i % 2 ? ROWALT : "FFFFFF" }),
      bCell(r[2], wOut, { fill: i % 2 ? ROWALT : "FFFFFF" }),
    ],
  }));
  return new Table({ width: { size: CONTENT, type: WidthType.DXA }, columnWidths: [wUse, wHow, wOut], rows: [head, ...rows] });
}

const useCaseFlow = [
  h1("四、流程图:现有 Use Cases 如何被覆盖"),
  p("无论是新入住、改药、医生确认还是离院归档,系统都走同一条受控流程:先整理资料,再生成草稿,再核对,最后由人批准并留痕。区别只在于入口和最终输出。"),
  buildWorkflowFlowchart(),
  new Paragraph({ spacing: { before: 180, after: 100 }, children: [t("Use Case 覆盖表", { bold: true, size: H3_SIZE, color: NAVY })] }),
  buildCoverageTable(),
];

// ----- per-skill -----
function skillBlock(num, zh, en, phaseTag, problemTxt, complianceTxt, install = "$20", monthly = "$10") {
  return [
    h3(`${num}. ${zh}（${en}）`),
    new Paragraph({
      spacing: { after: 80 },
      children: [t(phaseTag, { size: SMALL_SIZE, italics: true, color: phaseTag.includes("Phase 1") ? BLUE : GREY })],
    }),
    labeled("解决的问题:", problemTxt),
    labeled("合规与安全作用:", complianceTxt),
    labeled("费用:", `初装一次性 ${install};月费 ${monthly}。`),
  ];
}

const skills = [
  h1("五、逐技能详解:每个技能解决什么 + 合规安全作用"),
  p([t("以下 13 个功能均可独立安装与计费。Phase 1 完成前 11 项核心功能;Phase 2 增加追踪提醒与定期自查。除生成剂量汇总外,功能价格为 ", {}), t("初装 $20、月费 $10", { bold: true }), t(";生成剂量汇总为 ", {}), t("初装 $40、月费 $20", { bold: true }), t("。")]),

  h2("模块 A · 用药清单整合"),
  ...skillBlock("1", "完整用药清单整合", "ingest-full-med-list", "Phase 1",
    "很多完整用药清单来自扫描件、传真或照片,人工逐字输入时最容易看错数字、单位和频次。本功能把原始文件整理成清晰的药品列表,并标出哪些地方看不清或不确定。",
    "凡是剂量、单位、频次看不清,系统都会强制交给人确认,不会让 AI 自己猜。这能从源头降低转录错误,也是患者安全的第一道防线。"),
  ...skillBlock("2", "加载客户信息图谱", "load-resident-context", "Phase 1",
    "改药或加药时,工作人员需要同时看当前汇总、过敏信息、医生往来和历史版本,否则容易漏看背景信息。本功能先把该住户相关资料集中到一处。",
    "减少因资料分散造成的误判。过敏信息缺失时,系统会要求人确认,绝不默认“无过敏”。"),

  h2("模块 B · 剂量汇总生成与核对"),
  ...skillBlock("3", "生成剂量汇总", "generate-dosage-summary", "Phase 1",
    "把完整用药清单整理成 HappyJourneyLiving 日常使用的剂量汇总表,需要判断早、中、晚、睡前、每次几片、特殊说明和总数。人工做起来费时,且不同人写法容易不一致。",
    "统一格式和计算口径,减少交班、查账、医生确认时的歧义。特殊医嘱、非口服药、按需用药等信息会保留下来,方便后续核对。",
    "$40", "$20"),
  ...skillBlock("4", "核对剂量汇总", "verify-dosage-summary", "Phase 1",
    "生成后的汇总仍需要逐项对回原始清单,确认药名、剂量、单位、时间和总数没有错。本功能先替工作人员做一轮细致核对,并提示明显需要关注的用药风险。",
    "AI 只做提示,不替代护士、药房或医生判断。这样既多了一道检查,又保持“人做最终决定”的合规边界。"),

  h2("模块 C · 受控药物双重复核"),
  ...skillBlock("5", "受控药物第二独立复核", "controlled-substance-review", "Phase 1",
    "止痛药、镇静类等受控药物一旦剂量或频次错了,风险远高于普通药。本功能在发现受控药物时,安排一次独立复核,重新对照原始文件看剂量、单位、频次是否一致。",
    "把“第二人复核”的要求做成可追踪流程:两次结果不一致时会高亮,必须由人对照原件确认并记录。这是受控药物安全和监管风险控制的关键节点。"),

  h2("模块 D · 医生传真文档"),
  ...skillBlock("6", "生成医生传真文档", "generate-fax-letter", "Phase 1",
    "给医生确认用药清单时,传真文档需要包含正确的医生、传真号、住户信息、用药汇总、签字位置和机构信息。人工写容易格式不一或漏项。",
    "AI 只生成可传真 Word 文档,不发送、不传真。工作人员确认收件人后自己发送,从流程上降低 PHI 发错对象的风险。"),
  ...skillBlock("7", "核对传真文档", "verify-fax-letter", "Phase 1",
    "传真文档是对外文件,必须确认医生信息、页数、签字位置和嵌入的用药汇总都正确。本功能在发送前做最后一轮检查。",
    "确保发给医生的内容与已批准版本一致,防止把错误、漏项或未经批准的信息发出去。"),

  h2("模块 E · 人审关卡与流程编排"),
  ...skillBlock("8", "人审关卡（状态机）", "human-gate", "Phase 1",
    "医疗记录不能让 AI 自动决定完成。每个关键产物都需要工作人员明确说“批准”或提出修改。本功能负责把待审内容、风险提示和需要确认的字段清楚呈现出来。",
    "每次批准或退回都会记录审批人、日期、文件、决定和备注。疑似停药必须由人确认,AI 绝不自动删除药品。"),
  ...skillBlock("9", "主流程编排引擎", "medication-record-orchestrator", "Phase 1",
    "用药记录流程包含很多步骤和文件,靠人工记忆推进容易漏审、跳步或重复做。本功能负责提醒当前进度,并按顺序调用其他功能。",
    "让流程按规定顺序走完:未核对、未审批就不能进入下一步。同一住户同一天重复运行时,也会避免重复生成混乱版本。"),

  h2("模块 F · 归档与客户信息图谱"),
  ...skillBlock("10", "归档落盘", "update-drive", "Phase 1",
    "批准后的汇总和传真文档需要按固定名称、固定位置保存。人工归档容易放错文件夹、覆盖旧版或找不到最新版。",
    "用统一命名和版本规则保护记录完整性。系统不会静默删除或移动文件;当前权限不够时,会生成待执行清单让人确认。"),
  ...skillBlock("11", "更新客户信息图谱", "update-knowledge-graph", "Phase 1",
    "用药变化、医生传真、审批记录如果散在不同文件里,日后很难快速回答“什么时候改的、为什么改、谁批准”。本功能维护每位住户的记录时间线。",
    "形成完整证据链:每次变更都记录日期、内容、原因、审批人和对应文件。面对州查、家属询问或事故回溯时,可以快速举证。"),

  h2("模块 G · Phase 2 运营增强"),
  ...skillBlock("12", "医生回签追踪", "doctor-response-tracking", "Phase 2",
    "员工把 doctor letter 传真给医生后,常常需要靠人工记忆或临时表格追踪谁还没回复。本功能为每次传真生成 tracking ticket,让员工按 ticket 查看未回复、已回复、需跟进的 case。",
    "减少医生回签漏追、超期未跟进和责任不清的风险。每个 ticket 都关联住户、医生、传真日期、对应剂量汇总版本和跟进记录。"),
  ...skillBlock("13", "双周剂量汇总自我审查", "biweekly-summary-self-audit", "Phase 2",
    "每两周自动检查当前所有客户的剂量汇总是否与现有资料一致,把需要人工确认的差异列成清单。",
    "用定期自查降低长期运营中的版本漂移、旧资料误用、漏改药和归档不一致风险;AI 只提示差异,最终仍由员工确认。"),
];

// ----- compliance consolidated -----
const compliance = [
  h1("六、合规与安全:整体控制框架"),
  p("除各技能自带的控制点外,本系统在整体层面建立了五道合规防线:"),
  h3("1. PHI 全程受保护"),
  p("全流程涉及姓名、DOB、MRN / SSN、用药明细、受控药物等受保护健康信息。所有产物按医疗隐私对待;Phase 1 数据全本地处理,配套访问控制、加密、保留期与最小化策略(明文 PHI 落盘有明确的合规规范约束)。"),
  h3("2. Human Gate 不可绕过"),
  p("所有关键节点(剂量汇总批准、传真文档批准、受控药物复核)都必须由人明确批准才能推进;状态机从机制上保证“未批不前进、不置完成”。"),
  h3("3. 受控药物独立第二意见 + 人审"),
  p("Schedule II–IV 药物经第二个独立 AI 重核 + 差异比对 + 人工对照原始件确认,三重把关后才放行,全程留痕。"),
  h3("4. AI 绝不对外发送"),
  p("医生沟通只产出可传真的 Word 文档,由员工自己传真 / 发送;AI 不发邮件、不传真、不进行任何对外通信,从根本上杜绝 PHI 误发。"),
  h3("5. 每步留痕、软删除优先"),
  p("核对问题清单、人审记录、变更日志统一写入客户信息图谱与 changelog;归档以“软删除 / 归档优先”,真正删除需明确人审。完整审计轨迹随时可供监管查证。"),
];

// ----- ROI -----
const roiAssumptionRows = [
  ["在住住户数", "25 位", "本机构当前规模"],
  ["每位住户每年用药记录事件", "约 6 次", "入住初始清单 + 改药 / 加药 / 定期复核"],
  ["全年事件总数", "150 次", "25 × 6"],
  ["手工单次耗时", "约 2.0 小时", "誊抄 + 核对 + 受控复核 + 写传真 + 归档"],
  ["自动化后人工单次耗时", "约 0.5 小时", "仅保留人工审阅与批准"],
  ["单次节省", "约 1.5 小时", "AI 承担转录 / 生成 / 核对 / 留痕"],
  ["全年节省工时", "约 225 小时", "150 × 1.5"],
  ["人力成本(加载费率)", "$30 / 小时", "护理 / 行政人员综合成本(保守估)"],
  ["全年人力成本节省", "约 $6,750", "225 × $30"],
];

function buildAssumptionTable() {
  const wA = 3000, wB = 2160, wC = 4200;
  const head = new TableRow({ tableHeader: true, children: [hCell("测算项", wA), hCell("数值", wB), hCell("说明", wC)] });
  const rows = roiAssumptionRows.map((r, i) => new TableRow({
    children: [
      bCell(r[0], wA, { fill: i % 2 ? ROWALT : "FFFFFF", bold: true }),
      bCell(r[1], wB, { fill: i % 2 ? ROWALT : "FFFFFF", align: AlignmentType.CENTER, color: NAVY, bold: true }),
      bCell(r[2], wC, { fill: i % 2 ? ROWALT : "FFFFFF" }),
    ],
  }));
  return new Table({ width: { size: CONTENT, type: WidthType.DXA }, columnWidths: [wA, wB, wC], rows: [head, ...rows] });
}

const roi = [
  h1("七、投资回报(ROI)测算"),
  p("以下按本机构 25 位在住住户、保守假设测算。所有假设均透明列出,可按实际情况调整。"),
  buildAssumptionTable(),
  new Paragraph({ spacing: { before: 200, after: 100 }, children: [t("收益与成本对比", { bold: true, size: H3_SIZE, color: NAVY })] }),
  bullet([t("Phase 1 系统首年成本:", { bold: true }), t("约 $1,680(初装 $240 一次性 + 月费 $120 × 12)。")]),
  bullet([t("Phase 1 后续年成本:", { bold: true }), t("约 $1,440 / 年(月费 $120 × 12)。")]),
  bullet([t("Phase 1 首年净收益:", { bold: true, color: NAVY }), t("约 $6,750 − $1,680 ≈ $5,070。")]),
  bullet([t("完整 13 项方案首年成本:", { bold: true }), t("约 $1,960(初装 $280 一次性 + 月费 $140 × 12)。")]),
  bullet([t("投资回收期:", { bold: true, color: NAVY }), t("不到 3 个月。")]),
  bullet([t("Phase 1 首年投资回报率:", { bold: true, color: NAVY }), t("约 300%。")]),
  new Paragraph({
    spacing: { before: 160, after: 120 },
    shading: { fill: GREENFILL, type: ShadingType.CLEAR },
    border: { left: { style: BorderStyle.SINGLE, size: 18, color: "5B8C4F", space: 8 } },
    children: [
      t("长期风险价值:", { bold: true, color: "3D6B33" }),
      t("系统成熟稳定之后会显著降低因用药差错而引起的运营风险。标准化、双重核对、人工批准和完整留痕会让机构更容易发现问题、追踪责任并持续改进。", { color: "3D6B33" }),
    ],
  }),
];

// ----- pricing -----
const pricingRows = [
  ["1", "完整用药清单整合 (ingest-full-med-list)", "Phase 1", "$20", "$10"],
  ["2", "加载客户信息图谱 (load-resident-context)", "Phase 1", "$20", "$10"],
  ["3", "生成剂量汇总 (generate-dosage-summary)", "Phase 1", "$40", "$20"],
  ["4", "核对剂量汇总 (verify-dosage-summary)", "Phase 1", "$20", "$10"],
  ["5", "受控药物第二独立复核 (controlled-substance-review)", "Phase 1", "$20", "$10"],
  ["6", "生成医生传真文档 (generate-fax-letter)", "Phase 1", "$20", "$10"],
  ["7", "核对传真文档 (verify-fax-letter)", "Phase 1", "$20", "$10"],
  ["8", "人审关卡 (human-gate)", "Phase 1", "$20", "$10"],
  ["9", "主流程编排引擎 (medication-record-orchestrator)", "Phase 1", "$20", "$10"],
  ["10", "归档落盘 (update-drive)", "Phase 1", "$20", "$10"],
  ["11", "更新客户信息图谱 (update-knowledge-graph)", "Phase 1", "$20", "$10"],
  ["12", "医生回签追踪 (doctor-response-tracking)", "Phase 2", "$20", "$10"],
  ["13", "双周剂量汇总自我审查 (biweekly-summary-self-audit)", "Phase 2", "$20", "$10"],
];

function buildPricingTable() {
  const wNo = 640, wName = 5320, wPhase = 1000, wInstall = 1200, wMonth = 1200;
  // adjust to sum 9360
  // 640+5320+1000+1200+1200 = 9360
  const head = new TableRow({ tableHeader: true, children: [
    hCell("#", wNo), hCell("子技能 / 功能", wName), hCell("阶段", wPhase),
    hCell("初装(一次性)", wInstall), hCell("月费", wMonth),
  ]});
  const rows = pricingRows.map((r, i) => new TableRow({ children: [
    bCell(r[0], wNo, { fill: i % 2 ? ROWALT : "FFFFFF", align: AlignmentType.CENTER }),
    bCell(r[1], wName, { fill: i % 2 ? ROWALT : "FFFFFF" }),
    bCell(r[2], wPhase, { fill: i % 2 ? ROWALT : "FFFFFF", align: AlignmentType.CENTER, color: r[2] === "Phase 1" ? BLUE : GREY }),
    bCell(r[3], wInstall, { fill: i % 2 ? ROWALT : "FFFFFF", align: AlignmentType.CENTER }),
    bCell(r[4], wMonth, { fill: i % 2 ? ROWALT : "FFFFFF", align: AlignmentType.CENTER }),
  ]}));
  const subRow = new TableRow({ children: [
    new TableCell({ borders, columnSpan: 3, width: { size: wNo + wName + wPhase, type: WidthType.DXA }, margins: cellMargins, shading: { fill: LIGHT, type: ShadingType.CLEAR }, children: [new Paragraph({ children: [t("Phase 1 小计(本期上线 11 项)", { bold: true, size: TABLE_SIZE, color: NAVY })] })] }),
    bCell("$240", wInstall, { fill: LIGHT, align: AlignmentType.CENTER, bold: true, color: NAVY }),
    bCell("$120 / 月", wMonth, { fill: LIGHT, align: AlignmentType.CENTER, bold: true, color: NAVY }),
  ]});
  const totalRow = new TableRow({ children: [
    new TableCell({ borders, columnSpan: 3, width: { size: wNo + wName + wPhase, type: WidthType.DXA }, margins: cellMargins, shading: { fill: "D5E3F2", type: ShadingType.CLEAR }, children: [new Paragraph({ children: [t("完整方案合计(含 Phase 2,13 项)", { bold: true, size: TABLE_SIZE, color: NAVY })] })] }),
    bCell("$280", wInstall, { fill: "D5E3F2", align: AlignmentType.CENTER, bold: true, color: NAVY }),
    bCell("$140 / 月", wMonth, { fill: "D5E3F2", align: AlignmentType.CENTER, bold: true, color: NAVY }),
  ]});
  return new Table({ width: { size: CONTENT, type: WidthType.DXA }, columnWidths: [wNo, wName, wPhase, wInstall, wMonth], rows: [head, ...rows, subRow, totalRow] });
}

const pricing = [
  h1("八、报价明细"),
  p([t("按功能逐项计费,定价清晰透明。除生成剂量汇总外,每个功能初装一次性 $20、月费 $10;生成剂量汇总因规则复杂,初装 $40、月费 $20。", {})]),
  buildPricingTable(),
  new Paragraph({ spacing: { before: 160 }, children: [t("说明", { bold: true, size: H3_SIZE, color: NAVY })] }),
  bullet("初装费为一次性费用,涵盖该功能的部署、按本机构标准与模板的校准、以及上线验证。"),
  bullet("月费涵盖运行、维护、标准 / 模板的持续更新与技术支持。"),
  bullet("Phase 1 完成 11 项核心功能,覆盖上传资料、读取客户信息图谱、生成、核对、人审、传真文档、归档与客户信息图谱更新。"),
  bullet("Phase 2 增加医生回签追踪与双周剂量汇总自我审查,用于提升日常运营跟进和长期质量控制。"),
];

// ----- roadmap & next steps -----
const roadmap = [
  h1("九、实施分期与下一步"),
  h3("Phase 1 — 核心流程完工"),
  p("Phase 1 完成 11 项核心功能:上传新的资料、读取客户信息图谱、生成剂量汇总、AI 核对、受控药物第二独立复核、人审批准、生成和核对医生传真文档、归档落盘、更新客户信息图谱。先以单个客户逐人跑顺,再扩大到日常运营。"),
  h3("Phase 2 — 运营追踪与定期自查"),
  p("Phase 2 增加两个运营增强功能:员工传真 doctor letter 后生成 tracking ticket,用于追踪尚未收到医生回复的 case;同时每两周执行一次剂量汇总自我审查,检查当前所有客户的剂量汇总与现有资料是否一致。"),
  h3("下一步建议"),
  bullet("确认 Phase 1 选购范围(建议 11 项核心功能全上),启动标准与模板校准。"),
  bullet("用一位真实住户做端到端干跑(只到草稿 + 人审,不真正对外发送),验证全链路。"),
  bullet("验收通过后规划 Phase 2 的医生回签追踪和双周剂量汇总自我审查。"),
  new Paragraph({
    spacing: { before: 240, after: 120 },
    border: { top: { style: BorderStyle.SINGLE, size: 12, color: BLUE, space: 8 } },
    children: [t(`本方案由 ${PROVIDER} 提交给 ${CLIENT},有效期自方案日期起 60 天。如需调整选购范围或安排演示,请联系 ${PROVIDER_EMAIL}。`, { italics: true, color: GREY })],
  }),
];

const children = [
  ...cover,
  ...execSummary,
  new Paragraph({ children: [new PageBreak()] }),
  ...problem,
  ...architecture,
  new Paragraph({ children: [new PageBreak()] }),
  ...useCaseFlow,
  new Paragraph({ children: [new PageBreak()] }),
  ...skills,
  new Paragraph({ children: [new PageBreak()] }),
  ...compliance,
  new Paragraph({ children: [new PageBreak()] }),
  ...roi,
  new Paragraph({ children: [new PageBreak()] }),
  ...pricing,
  new Paragraph({ children: [new PageBreak()] }),
  ...roadmap,
];

const doc = new Document({
  styles: {
    default: { document: { run: { font: "Arial", size: BODY_SIZE, color: "222222" } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: H1_SIZE, bold: true, font: "Arial", color: NAVY },
        paragraph: { spacing: { before: 320, after: 200 }, outlineLevel: 0,
          border: { bottom: { style: BorderStyle.SINGLE, size: 8, color: BLUE, space: 6 } } } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: H2_SIZE, bold: true, font: "Arial", color: BLUE },
        paragraph: { spacing: { before: 240, after: 120 }, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: H3_SIZE, bold: true, font: "Arial", color: NAVY },
        paragraph: { spacing: { before: 180, after: 80 }, outlineLevel: 2 } },
    ],
  },
  numbering: {
    config: [
      { reference: "bullets", levels: [
        { level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: 540, hanging: 280 } } } },
        { level: 1, format: LevelFormat.BULLET, text: "◦", alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: 1080, hanging: 280 } } } },
      ]},
    ],
  },
  sections: [{
    properties: { page: {
      size: { width: 12240, height: 15840 },
      margin: { top: 1440, right: 1440, bottom: 1440, left: 1440 },
    }},
    headers: { default: new Header({ children: [new Paragraph({
      tabStops: [{ type: TabStopType.RIGHT, position: 9360 }],
      border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: "CCCCCC", space: 4 } },
      children: [t(`${CLIENT} · 用药记录全流程自动化`, { size: 16, color: GREY }), t(`\t${PROVIDER}`, { size: 16, color: GREY })],
    })] }) },
    footers: { default: new Footer({ children: [new Paragraph({
      alignment: AlignmentType.CENTER,
      border: { top: { style: BorderStyle.SINGLE, size: 4, color: "CCCCCC", space: 4 } },
      children: [t("机密 · 仅供内部决策使用    |    第 ", { size: 16, color: GREY }),
        new TextRun({ children: [PageNumber.CURRENT], size: 16, color: GREY }),
        t(" 页", { size: 16, color: GREY })],
    })] }) },
    children,
  }],
});

Packer.toBuffer(doc).then((buf) => {
  const out = path.join(__dirname, "用药记录全流程自动化-商业方案.docx");
  fs.writeFileSync(out, buf);
  console.log("WROTE", out, buf.length, "bytes");
});
