# AR Council

**AR 平台议会模式——让 LLM 渗透 agent 像真实红队一样开会决策。**

给 AR 自主渗透测试平台（作战室 + 活动日志）加装的两个组件：

| 组件 | 模式 | 作用 |
|---|---|---|
| `council/council_debate.py` | **按需（阻塞式）** | "议会工具"：6 个身份两轮并行辩论 + 主席终裁。在分叉点调用：攻击方向选择、参数适配、死胡同转向。 |
| `daemon/council_daemon.py` | **常驻（非阻塞）** | "常驻参谋团"：监测任务活动，新情报触发短辩论，简报发作战室并直推任务主会话唤醒 planner。worker 全程不等待——建议流入它的下一轮决策。 |

## 为什么

单模型 agent 决策快，但会重复死路、追误报、在早该杀掉的分叉上烧 token。6 身份对抗议会（研究员/工程师/渗透手/武器师/情报员/复盘员 + 主席）把每个分叉变成真正的辩论：互相纠错、杀掉沉没成本线、主席出可执行裁决。

同目标、同模板、同 LLM 链的对照实验结果：

| 指标 | 议会 ON | 议会 OFF（单模型） |
|---|---|---|
| 首条 finding 时间 | **更快（领先约 9 分钟）** | 更慢 |
| findings（1 小时 47 分窗口） | 2（全部铁证、零误报） | 4（含 1 条"疑似"措辞、更多死循环） |
| LLM 成本 | **约对照组的 1/3** | 约 3.4 倍 |
| 每条洞成本 | **低约 45%** | — |

诚实结论：议会**不会**让洞更多——它产出的是**更便宜、验证更扎实、弯路更少的决策**。速度属于单模型，决策卫生属于议会。两者结合（真分叉开议会 + 后台参谋团简报）才是最优形态。

完整方法论与原始数据：[docs/ab-experiment.md](docs/ab-experiment.md)

## 架构

```
                ┌──────────────────────────────┐
                │          AR 平台              │
                │  作战室（共享黑板）  活动日志  │
                └───────▲──────────────▲───────┘
                        │ 发简报        │ 监测新记录
                        │               │
   ┌────────────────────┴──────┐  ┌─────┴────────────────┐
   │ council_debate.py（分叉时）│  │ council_daemon.py（循环）│
   │ 6 身份 → 两轮 → 主席决议  │  │ 短辩论 → 简报 →       │
   │ → 执行体落地              │  │ 作战室 + 任务直推      │
   └───────────────────────────┘  └───────────────────────┘
      两者均调用：Anthropic 兼容 /v1/messages（任意供应商）
```

## 快速开始

```bash
# 1) 配置（Anthropic 兼容端点，任意供应商）
cp council/council_profile.example.json council/council_profile.json
#   编辑 api_key / base_url / model

# 2) 按需议会——管道传入 JSON，返回精简决议
echo '{"question":"方向A还是B？","context":"...","rounds":2}' \
  | python3 council/council_debate.py

# 3) 常驻参谋团——数据库/平台访问走环境变量
export PGHOST=127.0.0.1 PGUSER=you PGPASSWORD=... PGDATABASE=...
export PLATFORM_URL=http://127.0.0.1:8000 PLATFORM_USER=you PLATFORM_PASS=...
cp daemon/council_daemon.example.json daemon/council_daemon.json
python3 daemon/council_daemon.py
```

## 说明

- 提示词里的"授权平台"框架是**承重墙**：去掉它，安全对齐强的模型拒绝率会明显上升（实测 6 身份 5 个空回复）。
- 议会全文落盘到调用方工作目录（`council_result_<时间戳>.md`），agent 上下文保持精简、决议可审计。
- 本仓库是独立模块，不是任何平台的 fork。发布任何部署衍生内容前先看 [SECURITY.md](SECURITY.md)。
- **只对授权目标使用。** 演示请用靶场（DVWA、vulhub、自建环境）。
