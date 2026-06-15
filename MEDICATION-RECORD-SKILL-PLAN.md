# 用药记录处理 Skill / Workflow 计划（Medication Record Agent）

> 目标读者:接手本计划的 AI Agent 或工程师。
> 状态:**设计计划(尚未实现)**。本文件是"可被继续改进"的活文档。
> 业务方:HappyJourneyLiving(养老/护理机构,主 Drive 库 "Happy Valley Pines")。
> Google 账号:所有 Drive/Gmail/Calendar 操作均用 `ai@happyjourneyliving.com`。
> 最后更新:2026-06-14。

⚠️ **PHI 提醒**:全程涉及受保护健康信息(姓名、DOB、MRN/SSN、用药明细、受控药物)。所有产物按医疗隐私对待;人审环节(Human Gate)不可省略。

---

## 0. 一句话目标

构建一个**编排型 Skill/Workflow**,让 AI Agent 端到端处理 client(resident)的用药记录:
**create / update / delete / archive**。编排技能调用多个**职责单一的子技能**(每个子技能在隔离上下文里完成一件事),用 **Human Gate** 把控关键节点,最终把成果写回 **Google Drive** 和 **resident 知识图谱**。

---

## 0.5 已确认决策(2026-06-14 评审后,权威)

经一轮 AI 评审 + 业务方确认,以下为**已拍板的设计决策**,下游所有章节以此为准:

| # | 决策 | 含义 / 落地要求 |
|---|---|---|
| D1 | **输入是扫描件/传真/拍照(图片)** | 流程**必须**有 OCR 阶段 + 每字段置信度;数字/单位低置信度强制送人审。新增子技能 `ingest-full-med-list`(见 §1)。 |
| D2 | **Verify = 忠实转录核对 + 临床安全核对** | AI 不仅核对"是否忠实还原 Full Med List",还要给出**临床风险提示**(剂量异常、相互作用)。⚠️ **AI 只提示,人审做最终临床判断**。需接一个临床用药参考源(药物数据库/相互作用库)。 |
| D3 | **受控药物由第二个独立 AI 复核 + 人审** | 解析到 Schedule II–IV(morphine/oxycodone/lorazepam/tramadol 等)→ 状态机进入 `CONTROLLED_SECOND_REVIEW`:由**另一个独立 AI agent**(全新上下文,不看第一遍结果)对照原始扫描件重新核剂量/单位/频次,两份结果做 diff;再经 **Human Gate** 确认,留痕后才放行。 |
| D4 | **医生沟通 = 准备被传真的 Word 文档(非 Gmail)** | 不生成 Gmail 草稿。AI 只产出一份**fax-ready 的 Word 文档**(有专用模板,见 §4.2)。人审批准后:① **人自己把它传真/发送给医生**(AI 不代发);② 把该 Word 文档**上传到该 resident 的 Google Drive 文件夹**。 |
| D5 | **Human Gate 自带状态机,不用 minion-brain** | 本系统**自己维护审批状态机**(见 §6),对话内呈现产物等人明确批准;每次批准/退回**必须留审计记录**(审批人 + 日期 + 文件链接 + 批了什么),写进图谱 changelog。 |
| D6 | **update 模式冲突:疑似停药一律送人审** | 新清单里某药消失 → 标记"疑似停药"生成 diff,**AI 绝不自动删药行**,强制人审确认(区分真停药 vs OCR 漏读)。 |
| D7 | **一次处理一位 resident(逐人)** | 不做批量回填;单人流程先跑顺。 |
| D8 | **剂量汇总也在批准后上传 Drive** | 主/可选流程批准后,把已批准的剂量汇总 + fax-ready Word 文档都上传到该 resident 的 Drive 文件夹,并更新图谱。 |
| D9 | **§8.3 知识图谱扩展 + 评审改进项全部采纳(required)** | 版本节点、往来记录、changelog、统一审计 schema、落盘事务性、build 不覆盖 CRUD、模板升级(含 Total 行)、PHI 处理说明——均为**必做**,不再是可选。 |

---

## 0.6 第二轮评审确认(2026-06-14,权威,覆盖前文冲突项)

经第二轮评审 + 业务方确认,在 D1–D9 之上追加以下**已拍板**决策。与前文冲突处**以本节为准**。

### 工作目录与资产现状
- **实际工作目录**:`/Users/kunsu/github/happyjourneyliving/`(§10 旧路径 `/Users/kunsu/Documents/...` 作废)。
- 当前仅有本 plan + 从 Drive 下载的 `Residents/`(25 在住 + 3 离院,真实 PHI)。`templates/`、`graph/`、`dosage-summaries/(.md)` 等脚手架**尚不存在**,需从真实 docx **反推重建**。

### E1 — 双端形态:单一可移植 Skill 包(方案1),CLI 先行
- 一份 SKILL.md 包同时面向 **Claude Code(CLI)** 与 **Claude Desktop**;但**先把 CLI 全功能做完,Desktop 之后做**。
- **能力 gap(核实后)**:Desktop ❌ 读本机文件、❌ subagent/Workflow、❌ 持久化本地状态;✅ SKILL.md、✅ 沙箱(预装包,不能 pip)、✅ MCP 连接器(Google Drive)、✅ 读 PDF/DOCX。
- 取舍:按 Desktop **下限**设计流程;CLI 独有的 **Workflow 并行 / 独立 subagent** 只作**可选加速器**,不承重(缺它们也能顺序跑完)。

### E2 — 分期:Phase 1 全本地,Phase 2 接 Drive
- **Phase 1(当前)**:整套系统**全本地跑通**,状态/图谱/审计/产物落**本地文件**(CLI-only)。
- **Phase 2(之后)**:状态/产物后端切到 **Google Drive**,Desktop 随之真正可用。
- 状态存储做成**抽象层**(本地后端 / Drive 后端),Phase 2 只换后端、不改流程。

### E3 — 本期范围(2026-06-15 调整)
- **暂缓的只剩一项**:Google Drive 写回(归 Phase 2)。
- **本期要做**(全部本地):**OCR 摄入 `ingest-full-med-list`(现在就做,带逐字段置信度 + 输入质量门)**、校准标准+模板、`generate/verify-dosage-summary`、**受控药物第二独立 AI(D3)**、**人审状态机(D5)**、fax-ready Word 信函 `generate/verify-fax-letter`、**知识图谱 + changelog/审计(§8)**、`load-resident-context`、update/疑似停药(D6)、archive。

### E8 — 第三轮确认(2026-06-15,权威)
- **受控药物 = 第二独立 AI + 单个人审**即可,**不要求两个不同的人类审批人**(撤销之前的"双人双控")。medrec.py 仍强制:走过受控复核就必须有一条 `controlled_second_review` 的 approved 审计,才能进 `SUMMARY_APPROVED`。
- **OCR 现在就做**:新增 `ingest-full-med-list`(扫描/传真/拍照用视觉读,逐字段置信度,低置信度数字/单位 → `LOW-CONFIDENCE` 送人确认,绝不猜)。状态机加 `INTAKE → INGESTED → SUMMARY_DRAFT`。"输入质量门"内置其中。
- **PHI 暂不加密**(不强制 FileVault/数据目录加密);仍建议日志最小化。此项为业务方明确决定。

### E4 — 医生沟通最终定性:fax-ready Word(非 email)
- 确认采纳 **D4**:产物是 **fax-ready Word 文档**,人审后**人自己传真**;AI 不发邮件/不代发。前文/原始 brief 里"[Email] 生成邮件"措辞**作废**。

### E5 — Skill 形态与产物布局
- **每个 skill 都用 `skill-creator` 生成**;SKILL.md **只含"流程 + reference 指针"**,不内联大段数据/逻辑。
- 标准/模板 → `assets/`;图谱/状态/审计逻辑 → `scripts/`(**纯 Python stdlib**,Desktop 沙箱亦可跑);CLI 独有并行 → `workflow/`(Desktop 忽略)。
- **资产命名(已确认,fax 与剂量汇总分存,Standard/Template 分文件)**:
  ```
  assets/
  ├── medication-dosage-summary/
  │   ├── Medication-Dosage-Summary-Standard.md
  │   └── Medication-Dosage-Summary-Template.md
  └── doctor-fax-letter/
      ├── Doctor-Fax-Letter-Standard.md
      └── Doctor-Fax-Letter-Template.docx (+ .md 规格)
  ```

### E6 — 工程纪律
- **绝不 git commit**:所有产物(含本 plan 更新、设计、assets)**只存本地**。
- **多用 Workflow**;**独立、不依赖上下文、不需 Opus 性能的小任务(如批量读 docx 抽取观察)交 Sonnet subagent**;高判断的对账/综合留 Opus 主上下文。
- 完成标准:Phase 1 全流程本地跑通后交业务方 review。

### E7 — 构建顺序(每片各自 plan→实现,共用本 plan 为 spec)
0. **校准**(标准+模板,Workflow 并行反推)— 地基
1. `generate→verify→人审状态机→知识图谱` 主脊(单 resident,本地)
2. fax-ready Word 信函 `generate+verify`
3. 受控药物第二独立 AI(CLI subagent + Desktop 顺序降级)
4. update/疑似停药(D6)/archive 可选流程

---

## 1. 架构总览

```
medication-record-orchestrator   (主编排 skill/workflow,状态机)
├── ingest-full-med-list         [D1] OCR 扫描件 → 结构化药行 + 每字段置信度 + 原始页码/bbox
├── load-resident-context        读取已有图谱 + 剂量汇总 + 历史邮件,理解请求
├── generate-dosage-summary      由(已归一化的)Full Med List + 模板 + 标准 → 剂量汇总
├── verify-dosage-summary        [D2] 忠实转录核对 + 临床安全提示(人做最终判断)
├── controlled-substance-review  [D3] 第二个独立 AI(全新上下文)对受控药物重核,与第一遍 diff
├── generate-fax-letter          [D4] 由 fax 信函模板 + 已批准剂量汇总 → fax-ready Word 文档
├── verify-fax-letter            逐项核对并修正 fax 文档
├── human-gate                   [D5] 自带状态机:对话内呈现产物,阻塞等人批准,留审计记录
├── update-drive                 把已批准的剂量汇总 + fax Word 文档写入该 resident 的 Drive 文件夹
└── update-knowledge-graph       更新 resident 知识图谱(版本/往来/changelog)
```

- **隔离原则**:每个子技能输入/输出用结构化数据(JSON/Markdown),互不污染上下文。编排层只传递必要数据。
- **可扩展**:新增需求(如"发邮件给医生""归档离院 resident")= 新增/复用子技能 + 在状态机里加分支。
- **幂等**:`update-drive` / `update-knowledge-graph` 以 resident + 日期为键,可重复执行不产生重复。

### 推荐落地形式
- 用 Claude Code 的 **Skill** 机制(`.claude/skills/<name>/SKILL.md` + 资源文件),编排层是一个 skill,子技能是被它调用的 skill;或
- 用 **Workflow 脚本**(确定性 fan-out/pipeline)做编排,子任务用 subagent。
- **Human Gate**:用**本系统自带的状态机**(D5)——本地状态文件 `graph/workflow-state/<resident>.json` + 审计落 `graph/changelog/`。**不使用 minion-brain**(详见 §6)。

---

## 2. 主流程(New Client / Create)

新 client 入住,带来 **initiate Full Medication List**(初始完整用药清单,通常是 PDF/扫描件/602 表)。

| # | 步骤 | 子技能 | 产物 / 关卡 |
|---|---|---|---|
| 1 | 由 Full Med List 生成剂量汇总(按模板 + §5 标准) | `generate-dosage-summary` | 草稿剂量汇总 |
| 2 | **[Verify]** 逐项核对并修复 | `verify-dosage-summary` | 已核对剂量汇总 |
| 3 | **[Human Gate]** 提交人审批准 | `human-gate` | 人批准 / 退回修改 |
| 4 | **[Fax 文档]** 由 fax 信函模板 + 已批准汇总生成 fax-ready Word 文档 | `generate-fax-letter` | Word 草稿 |
| 5 | **[Verify]** 逐项核对并修复 | `verify-fax-letter` | 已核对 Word |
| 6 | **[Human Gate]** 提交人审批准 | `human-gate` | 人批准 / 退回修改 |
| 7 | **[Update]** 批准后:① **人自己把 fax Word 传真/发送给医生**(AI 不代发);② 上传 剂量汇总 + fax Word 到该 resident 的 Drive(**位置见 §7.5**);③ 更新知识图谱 | `update-drive` + `update-knowledge-graph` | Drive 落盘 + 图谱更新 |

> - 第 2 步 verify 后,**若含受控药物**先进 `controlled-substance-review`(第二个独立 AI,D3)再到第 3 步人审。
> - 第 3 步先批准剂量汇总;第 6 步批准 fax Word;第 7 步在 fax Word 批准后,由**人发送**、AI 负责**上传 Drive + 更图谱**。AI 全程不发送任何对外通信。

### 状态机(更新,含 OCR + 受控药物关卡)
```
INTAKE
  → INGESTED            [D1] OCR + 归一化;低置信度字段标记
  → SUMMARY_DRAFT
  → SUMMARY_VERIFIED    [D2] 转录核对 + 临床风险提示
  → (若含受控药物) CONTROLLED_SECOND_REVIEW   [D3] 第二个独立 AI 重核 → Human Gate
  → SUMMARY_APPROVED    (human gate,留审计记录 D5)
  → FAXDOC_DRAFT → FAXDOC_VERIFIED → FAXDOC_APPROVED (human gate,留审计记录)
  → HUMAN_SENDS_FAX     (人自己把 fax Word 发给医生;AI 不代发)
  → PERSISTED (先写 Drive 拿 fileId → 再更图谱版本节点;任一步失败置 PERSIST_FAILED 留痕,不静默继续)
  → DONE
任意 *_VERIFIED/*_APPROVED 失败 → 回到对应 *_DRAFT 重做
状态机由本系统自己维护(D5),不依赖 minion-brain。
```

---

## 3. 可选流程

### 3A. 新增/变更用药(Update)
触发:需要加药或改药。
1. `load-resident-context`:载入现有知识图谱 + 当前剂量汇总 + 既往邮件,理解新请求。
2. `generate-dosage-summary`(更新模式):产出**更新版剂量汇总**,生成三态 diff(新增 / 修改 / **疑似停药**)。
   - **[D6] 冲突规则**:新清单里某药消失 → 一律标记"**疑似停药**",**AI 绝不自动删药行**,强制人审区分"真停药 vs OCR 漏读"。
3. **[Verify]** `verify-dosage-summary`(转录核对 + 临床提示)。
4. **[Human Gate]** 人审批准(留审计记录)。
5. **[Update]** 批准后写回 Drive + 更新图谱(记录变更日志)。

### 3B. 需要发传真给医生(Fax to Doctor)
1. **[Fax 文档]** `generate-fax-letter`(基于 fax 信函模板 + 已批准汇总)→ fax-ready Word 文档。
2. **[Verify]** `verify-fax-letter`。
3. **[Human Gate]** 人审批准。
4. **[Send]** **人自己把 fax Word 传真/发送给医生**(AI 不代发)。
5. **[Update]** 上传 fax Word 到 Drive + 更新图谱(记录传真往来:日期/医生/对应汇总版本/摘要)。

### 3C. 离院 / 删除 / 归档(Delete / Archive)
- resident 离院:把其文件夹从 `Current Residents` 移到 `Discharged Residents`;图谱里 `status` 改 `discharged` 并记录变更日志。
- ⚠️ 当前 Drive 连接器**不能移动/重命名/删除文件夹**(见 §7),需走有写权限的执行路径。
- 原则:**软删除/归档优先**,真正删除需明确人审。

---

## 4. 模板与数据来源(Template / Reference)

### 4.1 剂量汇总模板
- 现成模板:[`templates/Template - Medication Dosage Summary.md`](templates/Template%20-%20Medication%20Dosage%20Summary.md)
- 表头字段:DOB / MRN# / Allergies;Routine 表(Medication | AM | NN | PM | BT | Total);PRN 表(Medication | Instructions)。
- **要求**:读取 Residents 目录下**所有现有剂量汇总**,据真实数据校准/完善模板与标准:
  - Drive 文件夹 "Residents":`1IXDJwR2DHQ_cFgucp6vnLhfdae4FY4UX`
  - 本地已下载 25 份样本:[`dosage-summaries/`](dosage-summaries/)(在住 22 + 已离 3)。

### 4.2 医生传真信函模板(fax-ready Word,**待建**)
- 产物形态:**一份准备被传真的 Word 文档**(不是 Gmail 邮件、不是草稿)。人审批准后由**人自己传真/发送**给医生。
- 现状:尚无独立模板。
- 来源:各 resident 文件夹 `Fax Out/` 下的 "To Dr. X to Review Full Med List" 文档即真实传真样本(清单见 [`graph/documents-inventory.json`](graph/documents-inventory.json))。
- **子任务**:读取若干 "To Dr. …" 文档,提炼出 `templates/Template - Doctor Fax Letter`(占位:fax 抬头/收件医生 + 传真号、resident 信息、用药清单/汇总、诉求、机构签名)。
- **生成**:用本环境的 **docx skill** 输出 `.docx`;模板本身可先存 Markdown 规格 + 一份 `.docx` 母版。

### 4.3 MAR 模板 / 政策(参考)
- [`templates/Template - MAR.md`](templates/Template%20-%20MAR.md)
- [`policy/Medication & Pharmacy Coordination Policy.md`](policy/Medication%20&%20Pharmacy%20Coordination%20Policy.md)(首选 Haller's LTC 药房)。

---

## 5. 剂量汇总标准(Medication Dosage Summary 标准)

子技能 `generate-dosage-summary` / `verify-dosage-summary` 必须严格执行:

### 5.1 表头字段来源
| 字段 | 来源 | 缺失处理 |
|---|---|---|
| DOB | initiate Full Med List | 翻其他文档(602 / LIC603A / 保险卡);仍缺 → Human Gate |
| MRN # | Full Med List / 保险卡 Medical Record Number | 同上 |
| Client name | Full Med List | — |
| Allergies | Full Med List | **如果没有 → Human Gate**(不可默认为"无") |
| Medication | Full Med List | — |

### 5.2 用药行解析规则(name + dosage + frequency + instructions)
每行要确定两件事:**(a) 每次吃几片(quantity-per-dose)** 和 **(b) 在哪些时段吃**。
解析**顺序**(严格按此优先级,避免"daily 一律默认 AM"的错误):

1. **有明确 instructions → 完全按 instructions**(最高优先)。
2. **看时间修饰词**:`in evening`→PM;`at bedtime`/`HS`→BT;`before breakfast`/空腹→AM(标 `*`,见 §5.3);`with meals`→对应餐次。
3. **看频次**:`2x/day`→AM+PM;`3x/day`→AM+Noon(NN)+PM;`4x/day`→AM+NN+PM+BT;`every other day`→标 `*` 说明隔日。
4. **以上都没有 → fallback 默认 AM**。

**每次片数**:单元格填的是"每次的数量",不是默认 1。例:`2 tab 3x/day` → AM=2, NN=2, PM=2(真实例:Robert Eltgroth 的 Acetaminophen、Primidone)。

| 输入特征 | 处理 |
|---|---|
| 有 instructions | 完全按 instructions |
| 时间修饰词(evening/bedtime/before breakfast…) | 先按修饰词定列(优先于"默认 AM") |
| 2x/day / 3x/day / 4x/day | AM+PM / AM+NN+PM / AM+NN+PM+BT |
| 每次 N 片 | 单元格填 N(不是 1) |
| Sliding scale / 按血糖等指标给药 | 单元格写方案词(如 `Insulin`/`per scale`),**不计入 Total**;附原始方案 |
| 非口服(inhaler/eye drop/nasal spray/cream/patch/SubQ/nebulizer/powder) | 单元格写途径词,判断时段照常,**不计入 Total** |
| PRN / as needed | 放 **PRN 表**(不进 Routine、不计 Total) |
| 隔日/周期性(every other day 等) | 填数字 + `*`,脚注说明周期 |
| 医嘱来源(hospice order / by hospice 等) | **保留来源标注**(如行尾加 `(hospice order)`),不可丢 |

### 5.3 特殊情况标注 + Total 定义
- 特殊情况 → 在**该数字旁加 `*`**(如 `1*`):表示餐前/空腹、碾碎服、隔日、跨时段(贴片 on/off)等。
- **每个 `*` 必须在该 resident 汇总底部的脚注里写明具体含义**(不要让同一个 `*` 背多种意思无法区分)。
- **Total 定义(统一口径,消除现存三种写法)**:某列 Total = 该列所有 **routine 口服数字药的片数之和**;吸入器/眼药水/鼻喷/外用/贴片/胰岛素/粉剂/sliding-scale 等**非数字项一律不计**;若该列含带 `*` 的特殊项,Total 也带 `*` 旁注。
- 输出格式示例:`AM Total: 6*`(脚注:`* 含 1 片需餐前服`)。

> 真实例子见各份剂量汇总(如 [`dosage-summaries/Sandra Alamillo - Medication Dosage Summary.md`](dosage-summaries/Sandra%20Alamillo%20-%20Medication%20Dosage%20Summary.md):`Levothyroxine` 餐前用 `1*`,Total 用 `6AM + 1*Before Breakfast`)。

### 5.4 给药途径
- 默认口服(tab/cap)。
- 非口服(吸入器 inhaler、眼药水 eye drop、鼻喷 nasal spray、外用 cream、贴片 patch、皮下注射 SubQ insulin、雾化 nebulizer、粉剂 powder)→ 在单元格写途径词,**不计入 Total 数字**。

---

## 6. Human Gate(人审关卡)机制

每个 `[Human Gate]` 必须**阻塞**直到人明确批准,且**每次批准都要留审计记录**(D5)。

### 主渠道:本系统自带状态机 + 对话内审批 + 审计记录(D5)
- **不使用 minion-brain**。本系统自己维护审批状态机(见 §2 状态机:`*_DRAFT → *_VERIFIED → *_APPROVED`,持久化到一个本地状态文件,如 `graph/workflow-state/<resident>.json`)。
- AI 在对话里呈现待审产物(剂量汇总 / fax Word 文档),等人明确说"批准"再推进状态;退回则带修改意见回到对应 `*_DRAFT`。
- **每次批准必须落一条审计记录**(进图谱 changelog,并落 `graph/changelog/<resident>.md`):

```json
{
  "gate": "summary_approval | faxdoc_approval | controlled_second_review",
  "resident": "<name>",
  "approver": "<谁批的>",
  "date": "<YYYY-MM-DD>",
  "approved_item": "Medication Dosage Summary v3 | Fax Word doc to Dr. X",
  "file_link": "<Drive 链接或 fileId>",
  "notes": "<批准/退回备注>"
}
```

### 受控药物复核(D3)— 第二个独立 AI + 人审
- 含 Schedule II–IV 药物时,在 `SUMMARY_APPROVED` 之前插入 `CONTROLLED_SECOND_REVIEW`:
  1. 派一个**全新独立的 AI agent**(空白上下文,**不看第一遍 verify 的结果**),只拿原始扫描件 + 受控药行,重新解析剂量/单位/频次。
  2. 编排层把"第一遍"与"第二个 AI"的结果做 **diff**;不一致项高亮。
  3. 再走 **Human Gate**:人对照原始扫描件确认,留一条 `controlled_second_review` 审计记录。
- 实现可用 Agent / Workflow 的子 agent(隔离上下文),保证"独立第二意见"。

### 医生 fax 文档(D4)
- AI **只产出 fax-ready 的 Word 文档**(不生成 Gmail 草稿、不发任何邮件)。人审批准后:**人自己传真/发送给医生**,AI 负责把该 Word 上传 Drive + 更图谱。AI 全程不对外发送。

---

## 7. 工具与连接器限制(务必知晓)

| 能力 | 现状 | 影响 |
|---|---|---|
| Drive 读取/搜索 | ✅ `search_files` / `read_file_content` / `list_recent_files` | 读取 Full Med List、汇总、邮件样本 |
| Drive 创建/上传 | ✅ `create_file`(text/base64) | `update-drive` 上传新汇总可行 |
| Drive **重命名/移动/更新** | ❌ 连接器无此工具 | 改名/移动(离院归档)需 **Drive API `files.update`** 或换带 update 的 Drive MCP |
| Drive **删除** | ❌ 无 | 删除需走有写权限的路径;默认只归档 |
| 医生沟通 | **不走 Gmail**(D4) | 改为生成 fax-ready **Word 文档**(docx skill),人审后**人自己传真/发送** |
| docx 生成 | ✅ docx skill | 生成 fax 文档 + 升级模板用 |
| Calendar | ✅ 完整 CRUD | 如需排提醒可用 |

> 详见同目录 README 与 `graph/README.md` 的限制说明。**执行写操作前先确认当前会话连接器是否具备对应能力**,缺失则产出"待执行请求"(如 [`rename-request.md`](rename-request.md) 那样)交给有写权限的工具/人。

---

## 7.5 Drive 上传位置规范(D8,已确认)

每位 resident 文件夹结构(本工作流维护):
```
<resident folder>/                       ← 根目录:放“最新版”剂量汇总
├── Medication Dosage Summary/           ← 子文件夹:放“过期/历史版”剂量汇总(没有就自动建)
└── Fax Out/                             ← 子文件夹:放 fax-ready Word 文档(没有就自动建)
```

| 产物 | 目标位置 | 文件名(统一标准格式) |
|---|---|---|
| **最新**剂量汇总 | resident 文件夹**根目录**(parent = resident folderId) | `<Resident Name> - Medication Dosage Summary <YYYY-MM-DD>` |
| **过期**剂量汇总 | resident 下 **`Medication Dosage Summary/`** 子文件夹(缺则自动建) | 同上(带各自日期) |
| **fax Word 文档** | resident 下 **`Fax Out/`** 子文件夹(缺则自动建) | `To Dr. <Doctor> - <Resident> Full Med List <YYYY-MM-DD>.docx` |

**规则(已确认)**
- 文件名 = **标准格式 + 日期**(不用 v2/v3);存量不规范命名(如 `Toshiko Iwanaga - Dosage Summary`、全法定名)统一改成标准格式。
- **同一天重跑** → 覆盖当天同名文件(不留同日多份)。
- **出新版**:新版进根目录;**上一版从根目录移入 `Medication Dosage Summary/` 子文件夹**。
- **不写**中央 `Dosage Summary`(`19xDeXz…`)/`MAR` 文件夹。

**连接器能力 vs 降级(重要)**
- ✅ 可做:**创建子文件夹**(`create_file` + folder mime)、**上传新文件**(汇总→根目录、fax→Fax Out)。
- ❌ 当前连接器做不到、需 **Drive API `files.update`**(或带 update 的 MCP)的:
  1. **同日覆盖**原文件(不能删/覆盖)→ 暂时:`search_files` 查同名,**已存在则跳过并报"需覆盖,待写路径"**;
  2. **把旧版移入子文件夹**(addParents/removeParents 移动)→ 暂时产出"待执行请求"(参考 `rename-request.md` 模式);
  3. **给存量旧文件改名**为标准格式 → 暂时只对**新上传**用标准名,存量改名走写路径/批处理。
- → 在写路径打通前,§2 第 7 步的"移动旧版 / 同日覆盖 / 存量改名"为**半自动**;新建汇总与 fax 文档、建子文件夹为**全自动**。

---

## 8. Resident 知识图谱(Knowledge Graph)

### 8.1 已有基础(直接复用 / 扩展)
- 目录:[`graph/`](graph/) — 已有 `build_graph.py`(构建 + 增删改查 CLI)、`graph.json`、`schema.md`、`documents-inventory.json`、`graph-visualization.html`。
- 现有节点:Resident / Medication / Doctor / Pharmacy / Allergy / Document;边:TAKES / TAKES_PRN / ALLERGIC_TO / UNDER_CARE_OF / HAS_DOCUMENT / FAXED_TO / SENT / SERVED_BY。
- CLI 示例:`python3 build_graph.py show "<name>"` / `shared-meds` / `add-resident` / `set-med` …

### 8.2 本计划要求图谱**至少**包含
- **Name**
- **DOB**
- **Medication dosage summary**:含**历史决策摘要 + change log**(每次变更:日期、改了什么、为什么、谁批准)。
- **Fax/email 记录**:每条按日期记 摘要 + change log(发/收、对方医生、对应的剂量汇总版本)。

### 8.3 图谱扩展(**必做**,D9 已全部采纳)
- 给 Resident 增加时间线:`DosageSummaryVersion` 节点(版本号、日期、fileId、approver、diff 摘要),边 `Resident -[:HAS_VERSION {date}]-> DosageSummaryVersion`。
- `Correspondence` 节点(日期、方向 fax-out/in、医生、关联汇总版本、摘要),边 `Resident -[:CORRESPONDED {date}]-> Doctor`;fax Word 文档作为 `Document` 节点关联。
- 维护 per-resident 的 `changelog`(append-only),既进图谱也落一份 `graph/changelog/<resident>.md` 方便人读。
- 每次主/可选流程结束,`update-knowledge-graph` 追加变更日志 + 审计记录(§6 schema)。
- **避免 `build` 覆盖**:changelog/version/审计 用 `build` 不会重建的独立 store(或 `update-knowledge-graph` 同步更新底层 source 再 build)。

---

## 9. 子技能契约(Input / Output 草案)

| 子技能 | 输入 | 输出 | 关键引用 |
|---|---|---|---|
| `ingest-full-med-list` | 扫描件/图片(Full Med List) | 结构化药行 + 每字段置信度 + 原始页码/bbox;低置信度标记 | §0.5 D1, OCR |
| `load-resident-context` | resident name/id | {图谱子图, 当前汇总, 既往邮件列表} | `graph/`, Drive resident 文件夹 |
| `generate-dosage-summary` | Full Med List(文件/文本) + 模式(new/update) | 剂量汇总(Markdown,按模板) + 解析说明 | §4.1 模板, §5 标准 |
| `verify-dosage-summary` | 剂量汇总 + 原始 Full Med List | 修正后的汇总 + 问题清单(含需 Human Gate 项) | §5 标准 |
| `controlled-substance-review` | 原始扫描件 + 受控药行(独立 AI,空白上下文) | 第二份解析 + 与第一遍的 diff | §0.5 D3, §6 |
| `generate-fax-letter` | 已批准汇总 + 收件医生 | fax-ready Word 文档(.docx) | §4.2 fax 模板, docx skill |
| `verify-fax-letter` | fax Word + 汇总 | 修正后的 Word + 问题清单 | §4.2 |
| `human-gate` | 待审产物 + 类型 | 批准/退回 + 审计记录 | §6 自带状态机(不用 minion-brain) |
| `update-drive` | {已批准汇总, fax Word(可选), resident folderId, 日期} | 上传后 fileId(s);需移动/覆盖时产出"待执行请求" | §7.5 位置规范 |
| `update-knowledge-graph` | resident + 本次变更 | 更新后的 graph.json + changelog 条目 | §8 |

---

## 10. 关键引用清单(Quick Reference)

**本地资产**(`/Users/kunsu/Documents/Code/Agent/medication-documentation/`)
- `templates/Template - Medication Dosage Summary.md`,`templates/Template - MAR.md`
- `policy/Medication & Pharmacy Coordination Policy.md`
- `dosage-summaries/`(25 份真实样本),`MAR/`
- `graph/`(图谱 + 构建脚本 + 文档清单 + 可视化)
- `rename-request.md` / `rename-plan.csv`(写操作"待执行请求"范例)
- `README.md`(整体说明)

**Google Drive(账号 `ai@happyjourneyliving.com`)**
- Residents:`1IXDJwR2DHQ_cFgucp6vnLhfdae4FY4UX`
- Current Residents:`17ifG-NzN_1awMtZekICvmcJuEVUUipEd`;Discharged:`1JWX0erCFKIPaREgqfyy5gz0r7puB1tqJ`
- 中央 Dosage Summary 文件夹:`19xDeXzGkPeIm65NG_MSgadg38kXpDxJp`;MAR:`1v_jW2UIKBVj6kATv7IRyGY3pPc0FfSAL`
- 每位 resident 文件夹通常含:`Fax / Fax In / Fax Out / Care Plan / Move-In Doc` 等(folderId 见 `graph/documents-inventory.json`)

**Human Gate / 状态机**
- **自带状态机**(D5):本地状态文件,建议 `graph/workflow-state/<resident>.json` + 审计落 `graph/changelog/<resident>.md`。
- ⚠️ **不使用 minion-brain** 做 human gate(此前版本曾建议,现已否决)。

---

## 11. 给下一个 AI 的 TODO(尚未完成)

1. **实现 OCR 摄入** `ingest-full-med-list`(D1):扫描件→结构化药行 + 每字段置信度 + 原始页码;低置信度(尤其数字/单位 mg/mcg/u/mEq)强制送人审;可交叉核对保险卡/602/CVS 单。
2. **建医生传真信函模板**(D4):从 "To Dr. …" 样本提炼 `templates/Template - Doctor Fax Letter`(MD 规格 + `.docx` 母版,用 docx skill);产物是 **fax-ready Word 文档,人自己传真**。
3. **校准模板与标准**:批量读 Residents 下所有剂量汇总,用 §5 规则做**round-trip 还原测试**(每份能还原才算规则达标),补边界(sliding scale/每次多片/隔日/hospice 来源/贴片 on-off 等)。
4. **接临床参考源**(D2):为 `verify-dosage-summary` 的"临床安全提示"接药物/相互作用数据库;明确 AI 只提示、人做最终判断。
5. **实现各子技能**(SKILL.md 或 workflow 脚本),按 §9 契约;受控药物 `CONTROLLED_SECOND_REVIEW` 用**第二个独立 AI**(隔离上下文)实现(D3);Human Gate 用**自带状态机**(本地状态文件,不用 minion-brain,D5)。
6. **扩展知识图谱** `build_graph.py`:加版本节点/往来记录/changelog(§8.3);**解决 `build` 覆盖 CRUD 编辑的陷阱**(changelog/version 用 build 不覆盖的独立 store,或更新底层 source 再 build)。
7. **审计 schema 贯穿**(D5):所有人审/写操作落统一审计记录(§6),进图谱 + `graph/changelog/<resident>.md`。
8. **打通写路径**(§7.5):新建上传 + 建子文件夹(create_file 已可);**同日覆盖 / 旧版移入子文件夹 / 存量改名 / 离院移动** 需 Drive API `files.update`(addParents/removeParents)或带 update 的 MCP;在此之前这几项走半自动"待执行请求"。落盘用"先 Drive 后图谱,失败置 `PERSIST_FAILED`"。
9. **升级模板**:`Template - Medication Dosage Summary.md` 补 `Total` 行 + 单元格允许限定词(途径/before breakfast/hold 条件)+ `*` 脚注区。
10. **补 PHI 处理说明**:访问控制、加密、保留期、最小化(明文 PHI 落本地是合规红线)。
11. **端到端干跑**:用一位真实 resident 走一遍主流程(只到草稿 + 人审,不真正发邮件),验证全链路。

---

## 12. 设计原则(贯穿)
- **Human Gate 不可绕过**;由自带状态机维护,agentic 产物未经人批不推进,不直接置 Done。
- **AI 不对外发送**:医生沟通只产出 fax-ready Word 文档,**人自己传真/发送**;AI 不发邮件/不传真。
- **软删除/归档优先**,真正删除需明确人审。
- **写操作前先确认连接器能力**,缺失则产出"待执行请求"。
- **每步留痕**:核对问题清单、人审记录、变更日志都进图谱/changelog。
- **PHI 全程合规**。
