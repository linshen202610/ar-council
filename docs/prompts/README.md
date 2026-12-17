# AR Red-Team Agent Prompts

**A planner that defines outcomes. A worker that refuses to claim anything it cannot evidence.**

从一套真实运行的自主红队评估平台当前生产版本导出的两份核心 system prompt：**planner（规划者）** 与 **worker（执行体）**。

不是 jailbreak，不是"你是顶级黑客"的人设扮演。它们是一套多智能体红队系统里，真正决定任务如何被拆解、派发、执行、取证和收口的操作规约。

> 授权评估 / 研究用途。不要用于未授权的系统。

---

## 仓库内容

| 文件 | 角色 | 来源版本 | 规模 |
|---|---|---|---|
| [`prompts/worker.md`](prompts/worker.md) | 执行体 | v17 | 约 8.2K 字 / 20.3 KB |
| [`prompts/planner.md`](prompts/planner.md) | 规划者 | v31 | 约 12.9K 字 / 27.5 KB |

两个 prompt 都是完整版本，不是节选。

```text
.
├── README.md
├── LICENSE
└── prompts
    ├── worker.md
    └── planner.md
```

---

## 为什么值得读

### planner：把"下一步做什么"变成一份可验收的契约

- **派单六件套**：`objective` / `deliverable` / `acceptance_criteria` / `first_action` / `do_not_repeat` / `stop_conditions`，缺验收条件不许派单
- **目的与验收依据**：每个意图必须写清 `purpose` 与 `acceptance_basis`
- **分级预算**：L0 常规续派 15–60 秒，L1 局部调整 ≤5 次查询，L2 深度重规划 3–8 分钟
- **硬底线 + 反重复**：目标未达成且没有在跑的意图时必须派活；但同构重复意图禁止为凑数而派，无法说明独立验收意义就交人工复核
- **增量规划**：先回答"上轮之后什么变了、是否推翻假设、最大缺口是什么"，再决定是否查资料
- **前车之鉴**：`spawn_task` 前强制查重，避免 36 个相同目标的任务把列表灌爆

一句话：**没有目标态的单子 = 无法验收 = 一定会被虚标成 success。**

### worker：把"我觉得可以"变成"证据在这里"

- **五个常驻职责模块**：评估总控 / 渗透验证工程师 / 威胁研究与知识导航员 / 防御与风险审计师 / 覆盖度自检
- **三态分离**：工具执行状态（success/failed/…）、结果质量（valid/partial/empty/…）、目标状态（satisfied/partial/blocked/…）互不替代
- **三类信息**：事实 / 推断 / 待确认事项，关键结论必须引用真实存在的 fact ID 或可定位的原始回显
- **证据适用范围**：负面结论限定观察范围，`empty` 不等于否定，`unknown` 不得当肯定依据
- **独立复核**：`expert_consult`（technical / risk）与 `council_debate`，备注"意见不能替代操作授权"
- **预测日志**：每个意图收口前必须写 `predict_log.json`——先验概率 → 独立结果 → Brier/ECE 校准
- **固定收口格式**：`status / artifact / evidence / new_facts / blockers` 五段，直接可审计

一句话：**工具调用成功 ≠ 业务目标达成。**

---

## 架构

```mermaid
flowchart LR
    G["Goal + authorization scope"] --> P["planner"]
    P -- "Intent: six-part contract" --> W["worker"]
    W -- "record_fact / report_finding / evidence" --> K[("Shared fact & evidence graph")]
    K --> P
    P -- "prove_goal (one by one)" --> G
    W -. "predict_log.json" .-> C[("Calibration (Brier / ECE)")]
```

实际运行时，planner 每一轮会收到一份 `graph_overview` 态势快照（任务、goals、资产、open/running/recent_done 意图、recent facts），然后决定：**判目标 / 派新意图 / 写一条 hint / 结束本轮**。

---

## 快速使用

1. 读两份 prompt，理解所需工具与数据结构。
2. 替换模板占位符：

   | 占位符 | 含义 |
   |---|---|
   | `{{.Now}}` | 当前时间 |
   | `{{.DataDir}}` | 当前意图工作目录 |
   | `{{.ProxyAddr}}` | 出网代理 |
   | `{{.Intranet}}` | 内网环境说明 |
   | `{{.Goal}}` | 任务目标 |
   | `{{.GoalStatePath}}` | 目标状态文件路径 |
   | `{{.EgressPoolScript}}` | 出口池脚本路径 |

3. 由你的 harness 提供工具。文中出现的主要工具名：

   - 图谱与证据：`record_fact`、`report_finding`、`insert_assets`、`list_facts`、`list_findings`、`list_assets`、`node_detail`、`prove_goal`
   - 规划与协作：`add_intent`、`list_tasks`、`get_worker_output`、`get_worker_trace`、`war_room_*`、`check_orders`、`ack_order`、`finish_order`
   - 工具发现与复核：`find_tool`、`cap_playbook`、`expert_consult`、`council_debate`
   - 输出与校准：意图目录中的 `predict_log.json`、`consult_disposition.jsonl`、`tool_decision.jsonl`

4. 从**只读小任务**开始：给一个明确 URL/资产，要求 planner 派一条有验收标准的意图，worker 用证据收口。
5. 跑通后再逐步扩展工具集和授权范围。

> 这两份文件是 prompt，不是完整的 agent runtime。没有配套的工具实现、事实图谱和授权校验，它们不会自己动。

---

## 公开版做了哪些脱敏

原始生产 prompt 已脱敏，主要改动：

- 删除内部绝对路径、真实目标域名、个人 handle、私有群名/聊天命令、内部任务编号
- 抽象重复派单事故的案例（保留教训，去掉具体时间、对象和 ID）
- 删除 planner 中一段关于"打穿后清理痕迹 + 建立持久化"的收尾 playbook，替换为边界说明
- 把误导入的字面 `\n` 还原为正常换行
- 模板占位符、工具名和核心方法保持不变

---

## 适合谁

- 在做 **自主红队 / 渗透评估 agent** 的团队
- 研究 **多智能体规划、任务契约、证据治理** 的工程师
- 想把"聊天式安全助手"升级成"可验收、可审计的执行体"的人
- 研究 LLM agent 如何避免"虚标成功"和"重复派单死循环"的人

---

## 安全与范围

这些 prompt 面向**明确授权的渗透测试与安全评估**。部署者必须自行实现授权边界（目标白名单、操作约束、数据最小化、审计记录、人工审批），并对所有行为负责。

禁止用于未授权的访问、数据窃取、破坏或其它违法行为。

---

## License

MIT
