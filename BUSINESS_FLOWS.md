# 职护 Career Guardian · 业务链路说明（逐模块）

> 依据：仓库代码（`zhihu/zhihu-backend`、`zhihu/zhihu-frontend`、`zhihu/market-data`）及 `README.md`、`zhihu/docs/*`。
> 路径均相对 `zhihu/`。标注【推测】的内容是根据命名或局部代码推断的，未逐行核实。
> 运行状态核查时间：2026-11-01（北京时间）。

---

## 0. 总览：一条职业证据链

README 把产品定义为五个守护串成的一条链（`README.md`「产品为什么这样设计」）：

```
市场与岗位 → 机会守护 → 决策守护(Offer) → 权益守护(合同) → 收支守护(工资/支出) → 成长守护 → 回到新的机会
```

每个模块都遵循同一套处理模式：原始材料 → 程序保存来源/版本 → 确定性规则 → AI 解释/草拟 → 用户确认 → 形成正式事实 → 回写给下游。AI 不能单独产生“事实”，未确认的候选不进入统计或下游。

技术栈：Next.js 前端（`zhihu-frontend/src/app/(main)/*`）→ FastAPI 业务后端（`zhihu-backend/app/main.py`，约 30 个路由文件、约 276 个接口）→ MySQL；岗位/市场数据由独立的 FastAPI 服务 `market-data` 提供，后端通过 `MarketInsightClient`（`app/services/market_insight_client.py`）以 HTTP 调用。

---

## 1. 机会守护（`/opportunity`）

**解决什么问题**：应届生面对招聘信息时，不清楚岗位是否真实、数据是否新，也不清楚“我和这个岗位差多少”。系统提供有质量门的岗位事实，再用本人简历的证据去对照。它不承诺录用，也不替用户投递（README）。

### 用户旅程
1. **市场全景 / 方向下钻**：`OpportunityWorkspace`（`components/opportunity`）调用 `/market/insights/overview`、`/market/insights/salary`、`/market/insights/skills`、`/market/directions/resolve`。后端在 `app/api/routes/market.py` 转发给 market-data 服务的 `/api/insights/*`。专业到方向的映射有 LLM 功能 `major_direction_match`（`services/major_direction_service.py`）。
2. **岗位列表与详情**：`/market/jobs`、`/market/jobs/{id}`，前端页面是 `/opportunity/jobs/[jobId]`。数据来自 market-data 的 `/api/jobs`，返回 `availability`、`data_mode`（如 `historical`）等质量字段。
3. **简历**：在 `/profile` 上传或粘贴简历（`/resumes/upload|paste`），然后解析（`/resumes/{id}/parse`，LLM 功能 `resume_parsing`，见 `services/resume_parsing_service.py`），生成 `structured_profile` 和 `extracted_skills`，再设为当前简历（`/activate`）。表：`resume_versions`，原件存在 `personal_attachment_versions`。
4. **岗位 × 简历分析**：`POST /api/opportunity/guard`（`api/routes/opportunity_guard.py`）
   - 先做确定性打分 `score_resume_against_job`（`services/opportunity_analysis_service.py`）。总分 100：**方向 35 + 背景门槛 30（学历/专业/经验年限）+ 技能证据 35**。缺证据得 0 分；有硬门槛不满足时总分最高 70。分数带 `SCORING_VERSION`，口径变了会在 GET 时重算。
   - 再调用 LLM（`opportunity_match`）。Prompt 要求以“学长/学姐”的口吻、用第二人称输出 JSON：matched/missing_skills、strengths、risks、suggestions、summary，并**明确规定不得修改系统分数**、不推断录用概率、硬门槛不能说成短期可补。LLM 不可用时退回纯规则结果。
   - 结果存入 `opportunity_analyses`，并同步 finding 和目标建议（`_sync_finding_score`、`_sync_target_advice`）。
5. **设为目标岗位**：`POST /api/opportunity/targets`，表 `job_targets`（`api/routes/opportunity_targets.py`）。
6. **准备与训练**（入口主要在 `/profile` 的目标卡片里）：
   - 能力路线 `learning-plan`（LLM `target_learning_plan`），可生成语音解说 `/learning-plan/audio`（TTS `target_plan_tts`，见 `services/speech_service.py`）。
   - 简历微调草稿 `resume-drafts`（LLM `resume_tailoring`，表 `resume_tailoring_drafts`）。草稿只有经 `/resume-drafts/{id}/confirm` 确认后才生成**新的简历版本**，不会覆盖原简历。
   - 模拟面试 / 自我介绍练习：`POST /targets/{id}/mock-interviews` 创建会话（表 `mock_interview_sessions`）。接着前端连接 WebSocket `/api/opportunity/mock-interviews/{id}/realtime`（`api/routes/mock_interviews.py`），后端用一次性 ticket 鉴权，再用 `websockets` 代理到模型方的实时语音接口（需要 `realtime_enabled`、`realtime_model`、`realtime_voice_id`）。结束后用 LLM 复盘（`mock_interview_review` / `self_introduction_review`，见 `services/mock_interview_service.py`）。

**输出**：带质量说明的岗位事实、证据匹配度及其分项、优势/风险/建议、能力路线、简历微调草稿、面试复盘。
**和其他模块的联系**：目标岗位作为 Offer 报告的 `target` 上下文传给决策守护（`generate_offer_report(..., target=...)`）；成长守护的交接目标里有 `opportunity` 和 `resume`（`growth_integration_service.TARGET_LABELS`）；成长守护“未来的路”也会复用市场技能信号。

---

## 2. 决策守护（Offer：`/decision`、`/offer/*`、`/salary`）

**解决什么问题**：拿到 Offer 后，用户分不清哪些是书面承诺、哪些是口头说法，算不清到手和结余，也不知道该问 HR 什么。系统不替用户做选择，只帮用户把选择的依据留下来（`docs/decision-guardian.md`）。

### 用户旅程
1. **录入**：`/offer/new` 支持上传文件（`/documents/upload-offer`）、粘贴文本（`/documents/paste-offer`），也有演示 Offer（`/documents/demo-offer`）。
   - 文件解析在 `services/document_service.py`：支持 PDF/DOCX/TXT/图片，PDF 用 PyMuPDF 按坐标重排；图片和扫描页走本机 Tesseract OCR（`parse_mode` 取值 text/hybrid/ocr…）。
   - 字段抽取 `extract_offer_fields`（`services/assistant_service.py`，LLM `offer_extraction`）：每个字段输出 value、confidence 和原文证据 `evidence_text`。**LLM 不可用时返回空字段，由用户手填。**
2. **确认**：`/offer/confirm` 页面中，用户核对字段后创建 Offer（`POST /api/offers`，表 `offers`），同时建立一个职业事件 `career_event`（Offer 上有 `career_event_id`）。
3. **事实账本与版本**：`/offers/{id}/facts`、`/revisions`、`/validate`（`services/offer_fact_service.py`），涉及表 `offer_revisions`、`offer_fact_assertions`。`validate_offer_facts` 会检查单位/周期冲突、数量级异常等，并标出哪些问题会阻断收入计算（`blocks_income`）。
4. **分析报告**：`/offer/report` 调用 `GET /api/reports/offer/{id}`（`services/report_service.generate_offer_report`）：
   - **三种情景**：保守底线（浮动和额外月数的兑现率都按 0）、当前预期（默认浮动兑现 0.7，可调）、条件兑现（全按 1）。只有校验通过、`calculation_ready` 为真时才计算。
   - 到手收入由 `calculator_service.calculate_salary` 计算（按城市估算社保、公积金和个税）；生活成本和储蓄目标来自用户档案 `user_profiles`。
   - 市场位置 `build_market_position`：通过 market-data 的 `/api/insights/salary` 取 P25/P50/P75，样本不足时降级显示。
   - 还会生成决策维度 `_build_decision_axes`（收入/生活/方向…）和整体态度 `_build_stance`。
   - 用户保存的假设存为快照（表 `offer_analysis_snapshots`）。
5. **偏好与底线**：`/offer/preferences`，存入 `offer_decision_contexts`（现实替代方案、红线、取舍），优先项存在 `user_profiles.priorities`。
6. **HR 问题与谈薪**：`/offer/hr-questions` 页面，接口为 `/reports/offer/{id}/hr-questions`、`/hr-confirmations`、`/negotiation-brief`（`generate_hr_questions`、`generate_negotiation_brief`）。这些在 `report_service.py` 里是规则模板生成，代码中没有看到 LLM 调用【就该文件而言】。用户保存 HR 回复后，形成新的 Offer 事实版本。
7. **比较**：`/offer/compare` 调用 `POST /api/offer-comparisons`（`services/offer_comparison_service.py`），取两份报告的“当前预期”情景，按优先项做条件化比较。表：`offer_comparisons`。
8. **记录决定**：先做决定前检查 `POST /offers/{id}/decision-preflight`，再 `POST /offers/{id}/decision`（`api/routes/offers.py` 中的 `decide_offer`）：
   - 有未确认或冲突的事实时，必须带上 `acknowledge_blockers` 才能记录；如果 Offer 版本、档案、偏好或决策上下文在分析快照之后有改动，返回 409，要求重新分析。
   - 写入 `decision_records`，并冻结 `preflight_snapshot`（事实、偏好、分析上下文、市场来源）。
   - 选择 `on_hold` 时必须填写未来的复盘时间，并生成一个行动项。
   - **选择 `accepted` 时**，`_upsert_acceptance_handoffs` 会建立三个下游职业事件和待办（`_ACCEPTANCE_HANDOFFS`）：
     - rights：「上传劳动合同并核对 Offer 承诺」→ `/contract/new`
     - income：「收到首份工资条后核对 Offer—合同—工资」→ `/payslip`
     - growth：「确认入职 30 天阶段任务」→ `/growth`
     文案特意写明“只建立待办，不代表合同已收到/工资已发放”。拒绝 Offer 时会把这些交接归档。
   - 下游完成后，`decision_handoff_service.record_decision_handoff_outcome` 把结果作为 `outcomes` 写回原 Offer 事件，并保证幂等。
9. **辅助工具 `/salary`**：到手计算器（`/reports/salary/calculate`、`/salary/cities`、`/cost-breakdown`），计算记录可保存（`/salary-calcs`，表 `salary_calculations`），也能从 Offer 带参进入。

---

## 3. 权益守护（合同：`/rights`、`/contract/new`、`/contract/review`、`/contract/consistency`、`/checklist`）

**解决什么问题**：签约前或签约后，帮劳动者看懂合同条款对自己的影响，每条结论都要能回到原文。不替代律师，也不给出安全总分（`docs/rights-guardian.md`）。

### 用户旅程
1. **录入**：`/contract/new` 页面可以上传（`POST /api/contracts/upload`）或粘贴（`/contracts/paste`），可选关联一份 Offer。原件进入个人附件，文本存在 `contracts.raw_text`。解析器同样是 `document_service`（PDF 坐标重排、Tesseract OCR）。`classify_labor_document` 和 `infer_document_kind` 会识别文档类型：劳动合同、实习、竞业、保密、培训服务期等。
2. **排队审查**：`POST /contracts/{id}/review-task` 立即返回，状态变为 `reviewing`；后台线程 `ContractReviewWorker`（`services/contract_review_worker.py`，在 `main.py` 的 lifespan 里启动）负责异步执行。
3. **审查流程**（`services/contract_review_service.py`）：
   - `segment_contract_text`：把合同拆成条款段并分类（每段最多约 1200 字，识别目录、页码范围）。
   - `extract_contract_fields`：用正则抽取关键字段（岗位、工资、试用期、工时、社保等）。
   - `review_contract`：**确定性规则**，包括内置规则和数据库表 `review_rules` 中的规则（`rule_engine_service`，支持 keyword/regex/contains_any/contains_all，管理员可以在 `/admin` 里通过 `/review-rules` 维护）。
   - AI 分段解读 `contract_ai_review_service.review_redacted_contract_clauses`（LLM `labor_contract_review`）：**先在本地脱敏**（有 `REDACTION_VERSION` 和 redaction_report），只发送必要条款。Prompt 要求：每一项都引用同一 clause_id 中逐字一致的 `evidence_quote`，证据不足就不输出；最多 8 项，优先关注试用期、工资社保、工时加班、调岗、竞业、违约、解除终止；不得把“已脱敏”的内容当成“未填写”。
   - `_attach_ai_evidence` 做原文证据门禁，`_merge_findings` 合并规则结果和 AI 结果，最后存入 `contract_review_snapshots`。**模型不可用时保留规则结果。**
4. **结果页 `/contract/review`**：按“优先关注 / 建议核对 / 一般提醒”分级展示，可以定位到原文。条款追问：`POST /contracts/{id}/review-follow-up`（LLM `labor_contract_follow_up`，表 `contract_follow_up_turns`）。
5. **Offer 一致性 `/contract/consistency`**：`POST /contracts/{id}/consistency`。规则部分是 `consistency_service.check_consistency`，做简单比对，例如检查合同工资文本里是否出现 Offer 月薪的数字；AI 部分是 `offer_contract_consistency`。
6. **签约清单 `/checklist`**：`POST /contracts/{id}/checklist`，由 `contract_review_service.generate_checklist(findings, offer_data)` 生成，属于规则逻辑。

**输出**：带原文证据的条款发现、审查快照、追问回答、与 Offer 的差异表、签约检查清单。
**和其他模块的联系**：上游接收 Offer 接受后生成的 rights 交接；下游，工资条核对会读取合同中的工资、发薪日和调薪条款（见第 4 节 `payslip_service`）。

---

## 4. 收支守护（`/income`、`/income/ledger`、`/income/tools`、`/payslip`、`/finance`）

**解决什么问题**：核对工资条和实际到账；把微信、支付宝、银行和截图等多个来源归并成“不重复、不漏算”的可信账本；所有统计只用用户确认过的事实（`docs/income-guardian.md`）。

### 4a. 工资条（`/payslip`，`api/routes/payslips.py`，约 2200 行）
1. **识别**：`POST /payslips/recognize`（`services/payslip_intake_service.recognize_payslip_upload`）
   - CSV/TSV/XLSX：按表头映射，用规则解析，原件不保留。
   - PDF 或图片：**必须由用户勾选同意外部处理**。先在本机提取文字或做 Tesseract OCR，脱敏后交给 LLM 结构化（`payslip_ocr_structure`）；LLM 失败时退回正则 `_regex_ocr_candidate`。
   - 识别结果以候选批次的形式存在（`payslip_recognition_candidate_drafts`），用户可以修改、排除、重开，再通过 `/recognition-batches/{id}/confirm-selected` 确认，写入 `payslips`。
2. **分析**：`/payslips/analyze`（`payslip_service.analyze_payslip`，对比 Offer 的税前月薪和城市）；`/month-comparison` 做环比；`/guardian-summary` 汇总；`build_material_comparisons` 把工资条和 Offer、合同对照（雇主名、应发、发薪日 `_pay_schedule_check`、合同调薪条款）；`/agreed-pay-date-suggestions` 根据合同推算约定的发薪日。
3. **到账核对**：`/arrival-suggestions` 先用规则在 `financial_transactions` 中找候选到账，再可选用 LLM 辅助推理（`payslip_arrival_reasoning`）。用户确认后建立 `payslip_arrival_links`（有修订表）。**工资条上的“实发”不会自动当作银行到账。**

### 4b. 流水与可信账本（`/income*`，`CashflowGuardianWorkspace`；`api/routes/cashflow.py` 约 4700 行、`cashflow_imports.py`）
1. **导入**（`/cashflow/imports`）：
   - 文件：`cashflow_import_parser` 能识别微信、支付宝、银行和通用表头，并生成稳定的外部 ID 用于去重。
   - 自然语言记账 `/imports/text`（LLM `cashflow_text_parse`）。
   - 截图或长截图 OCR `/imports/ocr`、`/ocr/sequence`：优先用腾讯云 OCR（`cashflow_tencent_ocr_service`，有每批调用上限和月度额度软限制），失败时降级到 Tesseract；疑难行交给视觉模型（`cashflow_vision_parse`）。长截图切片和跨图去重在 `cashflow_long_image_service`（`cashflow_cross_image_duplicate_reasoning`）。
   - `/imports/capabilities` 会按配置告诉前端哪些通道可用。
   - 以上所有导入只生成**候选**（`financial_import_batches`、`financial_transaction_candidates`、`financial_recognition_artifacts`）。程序先查重，AI 辅助判断重复（`cashflow_import_*_duplicate_reasoning`），用户确认后（`/imports/{id}/confirm`）才写入 `financial_transactions`。
2. **经济事实层**（`services/economic_fact_service.py`）：多条流水可以归并为一次真实发生的经济事实（`economic_facts`、`economic_fact_allocations`）。事实之间的关系包括退款、报销、内部转账、拆分到账、信用卡还款等（`economic_fact_relations`）。合并和关系由规则给出建议，再用 LLM 辅助（`cashflow_same_fact_reasoning`、`cashflow_relation_reasoning`），最后由用户确认。所有改动都有修订和审计表（`*_revisions`、`financial_ledger_revision_events`）。
3. **分析**：`/summary`、`/monthly-report`（可导出）、`/budgets`、`/monthly-closes`（月结）、`/recurring-expenses`（周期性支出识别和决定）。
4. **可信账本问询**：`/cashflow/ask`、`/ask/stream`（`cashflow_chat_service`，LLM `cashflow_confirmed_ledger_qa`，SSE 流式输出）。上下文只取已确认的账本（`build_cashflow_chat_context`），对话存入 `cashflow_conversations`。
5. **`/finance` 工具**：退休年龄、养老金、医保、公积金估算（`api/routes/finance.py`、`finance_service.py`），都是规则计算。

**和其他模块的联系**：Offer 接受后生成 income 交接；工资条与 Offer、合同对照；工资条与流水做到账匹配；成长守护交接目标里有 `income`；知识库有收支专题文章（`knowledge_service.CASHFLOW_ARTICLES`）。

---

## 5. 成长守护（`/growth`、`/growth/work`、`/growth/assets`、`/growth/direction`、`/growth/integration`）

**解决什么问题**：入职后，把正在做的工作沉淀成可以带走的证据、能力和方向。它不是打卡工具（`docs/growth-guardian.md`）。`/growth` 首页只分流到三个视角。

### 5a. 当下的事 `/growth/work`（`growth_work_service`、`growth_material_service`、`growth_ai_service`）
- 用户提交会议纪要、聊天记录或零散进展，并手填项目、时间和下次跟进时间：`/work-materials`、`/work-inbox/analyze`、`/intakes/analyze`。
- LLM（`growth_work_intake`、`growth_work_material`）扮演“长期项目跟进 Agent”。它只能用输入原文，不得猜测日期、承诺或负责人；需要把材料归入已有的工作线或节点，并判断这份材料对项目总目标起了什么作用：推进、受挫、方向变化等。只有原文能支撑独立交付目标时，才允许新建工作线（Prompt 见 `growth_ai_service.py:1204` 附近）。
- 建议先处于 `suggested` 状态，用户确认后才改变正式进展。涉及表：`growth_project_profiles`、`growth_work_items`、`growth_work_nodes`、`growth_work_updates`、`growth_work_progress_events` 等。
- 衍生功能：工作看板 `/work-board`、进展回顾 `/progress-review`、周报 `/weekly-reports`、私密情绪笔记 `/emotion-notes`（默认不外流）。

### 5b. 过去的果 `/growth/assets`（`growth_asset_service`）
- 作品 → 证据 → 能力 → 筹码：`/assets/portfolio`、`/evidence`、`/skills`、`/reflections`。作品分析 `/portfolio/{id}/analyze`（LLM `growth_portfolio_analysis`，Prompt 要求只依据输入事实提出能力候选）。能力需要用户 `/skills/{id}/confirm` 后才成为正式事实。支持 `/assets/export` 导出。

### 5c. 未来的路 `/growth/direction`（`growth_direction_service`）
- 创建并确认目标（`growth_future_targets`），然后刷新市场信号（`refresh_market_signals` 调用 market-data 的技能洞察，存入 `growth_market_signals` 并记录样本量和质量等级）。
- 生成差距快照（`growth_gap_snapshots`，对照已确认能力和市场信号），差距需要用户确认。
- 生成里程碑（`growth_milestones`），可以通过 `/action-proposal` 把里程碑反推回“当下的事”的行动。

### 5d. 协同 `/growth/integration`（`growth_integration_service`）
- 沟通草稿 `/communication-drafts`，可以多次修订。
- **跨守护交接** `/handoffs`：可发往 opportunity、decision、rights、income、resume。流程是提议 → 确认 → 可撤销，下游从 `/handoffs/inbox/{domain}` 读取（表 `growth_handoffs`）。
- 成长问询 `/inquiries/stream`（`growth_inquiry_service`，只读助手，只依据已确认的上下文回答）。整体导出接口是 `/growth/export`。

**和其他模块的联系**：上游接收 Offer 接受后生成的 growth 交接（入职 30 天任务）；下游通过 handoff 把已确认的证据交给机会守护和简历；`guardian_state_service` 会统计成长模块的待确认项，供 `/today` 显示。

---

## 6. 支撑页面

| 页面 | 实际做什么（依据） |
|---|---|
| `/` → `/welcome` | `app/page.tsx` 重定向到欢迎页；欢迎页（引导、登录或注册）完成后 `router.push("/today")`。 |
| `/today` | 全局驾驶舱，调用 `/guardian/state`、`/profiles`、`/market/insights/overview`。`guardian_state_service.build_guardian_state` 按五个守护取各自最近的 `career_event`、成长待确认数和交接数，生成五张状态卡；空状态文案和入口写在 `DOMAIN_CONFIG` 中。另有 `/guardian/demo-journey`，会用 fixture `integrated_graduate_journey.json` 生成一套演示旅程（`integrated_demo_service`，data_mode=fixture），以及 `/guardian/growth-draft`。 |
| `/tasks` | **静态入口页**。“说说你现在遇到了什么？”输入框和按钮没有绑定事件（页面里 0 个 onClick），只列出 Offer、合同、工资条、`/salary`、`/finance` 等链接。 |
| `/checklist` | 合同签约清单（见第 3 节）。 |
| `/events/[id]` | `CareerEventWorkspace` 页面：职业事件的统一工作区（`api/routes/events.py`）。事件下挂 evidence、findings、actions、decisions、outcomes 五类子对象（表 `career_events`、`evidence`、`guardian_findings`、`action_items`、`decision_records`、`outcomes`）。各守护的跨模块待办都落在这里。 |
| `/rights`、`/income*`、`/decision`、`/opportunity` | 各守护的首页组件。 |
| `/knowledge` | 知识文章，`/knowledge`、`/knowledge/search`、`/knowledge/{slug}`。内容写在 `knowledge_service.py` 的常量列表里（ARTICLES、CASHFLOW_*、OPPORTUNITY_ARTICLES），表为 `knowledge_articles`。 |
| `/persona/[id]` | 人群专场（如“实习生专场”），完全由前端常量 `lib/personas.ts` 驱动（工具、文章、旅程话题），没有后端接口。 |
| `/profile` | 个人中心：档案（`/profiles`）、简历版本、目标岗位与训练、Offer、合同、计算记录、附件、职业形象、收支导出、删除数据或注销账号（`/auth/data`、`/auth/account`）。 |
| `/dashboard` | 重定向到 `/profile#records`。 |
| `/admin` | 需要管理员（`api/deps.require_admin`，`users.is_admin`）。功能包括：AI 服务配置、测试、审计、调用日志（`/admin/ai/*`）；用户管理；审查规则；市场采集管理（来源、公司渠道、任务、Raw 证据、质量门草稿/预览/发布、核心公司/学校/岗位）；职业形象审计。 |
| 旧版 `journey`、`cases`、`findings` | `journey_service` 提供阶段模板和 next action，`career_cases` 是 Offer 的归属容器（Offer 通过 `case_id` 连到用户）。【推测】这些是早期版本的遗留结构，目前仍作为底层关联在用。 |
| 职业形象 | `/career-images/*`（`career_image_service`），调用图像模型生成横图和方图（`IMAGE_MODEL=senseaudio-image-2.0…`），异步轮询结果。 |

---

## 7. 用户生命周期（跨模块）

1. 访问 `/welcome`，注册或登录（JWT，72 小时），进入 `/today`。
2. 在 `/profile` 填写档案（生活成本、储蓄目标、优先项），上传并解析简历。
3. **机会**：看市场 → 选岗位 → 简历对照打分 → 设为目标 → 能力路线、简历微调、模拟面试。
4. **决策**：录入 Offer（可关联目标岗位）→ 事实核对 → 三种情景和市场位置 → 底线 → HR 问题 → 比较 → 记录决定。接受后自动建立 rights、income、growth 三个职业事件和待办。
5. **权益**：上传合同 → 规则加 AI 脱敏审查 → 原文证据 → 追问 → 和 Offer 做一致性核对 → 签约清单。
6. **收支**：工资条识别并确认 → 与 Offer、合同对照 → 匹配银行到账；导入日常流水 → 候选确认 → 经济事实归并 → 月报、月结、问询。
7. **成长**：入职 30 天任务 → 当下工作材料 → 项目进展 → 作品、证据、能力 → 目标与市场差距 → 里程碑。确认过的证据可以交接回机会守护和简历，开始下一轮选择。
8. 全程由 `/today` 汇总五个守护的状态；下游的实际结果通过 `outcomes` 写回原 Offer 决策事件。

---

## 8. 共享基础设施

- **认证与账号**：`api/routes/auth.py`，包括 login/register/me、删除数据、注销账号、管理员用户管理和附件清理重试。`user_record_deletion_service` 负责级联删除。
- **用户档案**：`user_profiles`（`/profiles`）提供优先项、预算、储蓄目标，被 Offer 报告和决定快照引用。Persona 是前端静态内容，和用户档案无关。
- **个人附件**：`personal_attachment_service`，原件存在私有目录 `UPLOAD_DIR`，按版本记录在 `personal_attachment_versions`，只能通过鉴权接口 `/attachments/{id}/file` 读取。孤儿文件由后台线程 `PersonalAttachmentCleanupWorker` 定期清理（`personal_attachment_cleanup_jobs`）。
- **AI 配置与审计**：配置存在 `ai_provider_settings` 中，由管理员在 `/admin` 填写，密钥加密存储（`AI_CONFIG_ENCRYPTION_KEY`）。Base URL 有白名单 `AI_ALLOWED_BASE_HOSTS`，当前为 api.senseaudio.cn 和 dashscope.aliyuncs.com。每次调用记录到 `ai_invocation_logs`，只记功能名、状态、耗时和用量，不保存 Prompt；功能名和中文标签见 `ai_configuration_service.FEATURE_LABELS`（约 33 项）。配置变更记录在 `ai_configuration_audits`。【推测】`.env` 中的 `LLM_*` 是备用来源，`effective_ai_configuration` 的取值优先级未逐行核实。
- **职业事件与任务引擎**：`career_events` 及其子对象（第 6 节）、`decision_handoff_service`、`guardian_state_service`。代码里没有独立的任务调度器，“任务”就是 `action_items`。
- **市场数据服务** `market-data`：采集链路为：管理员配置公司和渠道 → 浏览器或 API 适配器采集（`market_data/adapters`：api、html、playwright、company_channel）→ 原文存入 `market_raw` → 标准化（可调用后端 `/api/internal/market/semantic-normalize`，LLM `market_semantic_cleaning`，只整理不补写）→ 去重 → 质量门（`quality_gate.py`，可配置并经草稿/发布流程）→ 晋级到 `zhihu.market_*`（`market_jobs` 等）。对外接口是 `/api/jobs`、`/api/insights/*`。解析规则失效时，后端线程 `StrategyRepairWorker` 让 LLM 生成声明式策略候选（`market_strategy_repair_candidate`），需回放并审批后才生效（`docs/data/recruitment-collection-pipeline.md`）。
- **后台线程**：在 `main.py` 的 lifespan 中启动三个：策略修复、合同审查、附件清理。

---

## 9. 依赖缺失配置的功能（2026-11-01 实测本机环境）

实测结果：后端 `/api/health/ready` 正常（数据库 ok），market-data 服务 `:18100` 在线（data_mode=historical）。

| 缺失项 | 现状 | 受影响功能 |
|---|---|---|
| **LLM 密钥** | `.env` 中 `LLM_BASE_URL`、`LLM_API_KEY` 为空，`ai_provider_settings` 表为 0 行 | Offer 字段抽取会返回空字段，用户只能手填；简历解析、岗位分析的 AI 解释（打分仍按规则出）、能力路线、简历微调、TTS、模拟面试（实时 WS 会以 1011 关闭）和复盘、专业方向推荐；合同 AI 审查、追问和一致性 AI（保留规则结果）；工资条 OCR 结构化（退回正则）和到账推理；流水的文本记账、视觉解析、重复/关系推理、账本问询；成长三个视角的 AI 整理、作品分析、问询；职业形象生成；采集语义清洗和策略自修复。capabilities 接口会把 text/ocr 通道标为 unavailable。 |
| **腾讯云 OCR** | `TENCENT_OCR_ENABLED=false`，SecretId 和 SecretKey 为空 | 流水截图走云 OCR 的路径不可用；按配置会降级到 Tesseract。 |
| **Tesseract** | 本机 `which tesseract` 找不到 | 本机 OCR 降级也不可用，因此扫描版 PDF、图片形式的 Offer、合同、工资条以及流水截图都无法识别文字。capabilities 会提示“腾讯云和本机 OCR 均尚未就绪”。 |
| **岗位数据为空** | `zhihu.market_jobs` 为 0；`/api/jobs` 返回 total=0、`insufficient_sample` | 机会守护的岗位列表、详情、岗位分析无数据可用；Offer 市场位置会显示“样本不足”；成长守护的市场信号偏弱；`/today` 的市场概览为空。需要管理员在 `/admin` 发起采集并通过质量门后才会有数据。 |
| **Redis** | 只在 `core/config.py` 中定义了 `REDIS_URL`，业务代码没有任何引用（grep 只命中 config），本机也没有安装 redis | 目前**不影响**任何功能。 |
| **WebSocket** | 唯一的 WS 是模拟面试的 realtime 代理，依赖 AI 配置里的 `realtime_enabled`、模型和音色，以及反向代理放行 WS 升级【后者为推测】 | 模拟面试 / 自我介绍实时语音。 |
| 业务数据 | users=2，其余（offers、contracts、payslips、流水、简历、目标）都是 0 | 各页面都显示空状态；可以用 `/guardian/demo-journey` 生成演示数据。 |
