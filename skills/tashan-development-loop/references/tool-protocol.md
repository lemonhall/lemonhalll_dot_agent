# `tashan_loop` 协议（DSH 工具 / 手工兜底）

工具在 DSH 的 `dsh-tashan-loop` 插件里（`E:\development\dsh-tashan-loop`），状态存在项目根
`docs/plan/.tashan-state.json`。SKILL.md 的规则是契约；下面的字段就是契约的形状。

## 五个 action

| action | 作用 | 关键参数 |
|---|---|---|
| `status` | 看版本 / 里程碑 / 阶段 / 预算 / 门禁 / 未处置发现 / 能不能发信号 | — |
| `stage` | 推进阶段、回写门禁、累加耗时 | `stage`、`gate_dod`、`gate_doc_qa`、`gate_e2e`、`version`、`milestone`、`cost_profile`、`minutes_added` |
| `review` | 记录一轮 Review，追加 `tashan-review-log.md` 并合并 findings | `verdict`、`findings[]`、`round`、`reviewer_context`、`cost_profile`、`commands_checked[]`、`residual_risks`、`evidence`、`duration_min` |
| `loop_log` | 追加一行 catch-rate 到 `tashan-loop-log.md` | `blockers_found`、`escaped_defects`、`fixed_by_permanent_check`、`duration_min`、`notes` |
| `signal` | 判断能否发完成信号，允许时给出逐字文本 | `tashan_status` |

`project_dir` 必填（项目根绝对路径）。

## 门禁（硬拦截，不是提示）

- 从 `tdd_red` 起（含之后的 tdd_green / refactor / e2e / review / ship / done）：必须 `gate_dod=pass` 且 `gate_doc_qa=pass`，否则 `stage` 报错。
- 从 `review` 起还要 `gate_e2e=pass`；从 `ship` 起还要当前里程碑至少一条 review、无 open BLOCKER/MAJOR。
- `gate_e2e` 是「端到端 / 验收验证」：改了用户可达路径 → 自动化 E2E；文档、配置、纯内部重构 → 替代验证命令的 pass 结果。
- `review` 的轮数受 `cost_profile` 限制：`light` 1 轮、`standard` 3 轮、`strict` 3 轮（耗时预算 10 / 45 / 90 分钟只作记录与提示）。超过上限只能记 `verdict=escalated`。
- 用时只累计 `stage.minutes_added` 与 `review.duration_min`，是自报数字，不是自动计时。

## findings 的合并语义（v3.0）

- 新评审轮提交的 findings 与状态里同里程碑、同签名的 **open** 发现配对：
  - `status=open`（默认）→ 保持 open；若来自更早的轮次 → 自动 `stuck=true`，severity 升为 `BLOCKER`；
  - `status=fixed|deferred|accepted` → 关闭该发现，写 `resolvedRound` 与 `disposition`。
- 本轮**没有提到**的旧 open 发现：保持 open，不会自动清掉。
- 已 `fixed` 的签名再次以 `open` 出现 → `regression=true`，severity 升为 `BLOCKER`。
- `stuck` / `regression` 也可以由调用方显式给（布尔），同样升 BLOCKER。
- finding 形状：

```json
{
  "severity": "BLOCKER",
  "signature": "e2e::REQ-0001-003::mocked-live-chain",
  "evidence": "E2E mock 了真实链路",
  "disposition": "补真实 E2E",
  "status": "open",
  "stuck": false,
  "regression": false,
  "round": 1,
  "at": "2026-12-26T00:00:00.000Z",
  "milestone": "M1",
  "firstRound": 1,
  "lastRound": 1,
  "roundsOpen": 1
}
```

关闭时字段会变成：`status: "fixed"`、`resolvedRound: 2`、`disposition: "commit abc123"` 等。

## 完成信号分级（`action=signal`）

| tashan_status | 工具放行条件 |
|---|---|
| `v_doc_writing_done` | `gate_doc_qa=pass`、有 `vN-index.md`、state 存在、无 open BLOCKER |
| `v_milestone_done` | `gate_dod/doc_qa/e2e` 都是 pass；该里程碑 review 轮数 > 0；无 open BLOCKER/MAJOR；有 index |
| `v_task_fully_done` | 同 milestone_done；「全部里程碑 done」工具读不到，以 vN-index 为准（agent 自己确认） |

`status` 不合法直接报错。放行时返回逐字 `TASHAN_COMPLETION_SIGNAL_BEGIN ... END` 文本；必须原样贴。
`status` 里的 `signal` 字段按「当前里程碑完成」判断；`signals.v_doc_writing_done` 等三项分别给出各自的判断。

## 日志格式

`tashan-review-log.md`（`action=review` 追加）：

```markdown
## Tashan Review - v2 / M1

- reviewer_context: fresh
- round: 1
- cost_profile: standard
- verdict: blocked
- blocker_count: 1
- major_count: 1
- stuck_signatures: none
- regression_signatures: none
- commands_checked: `npm test`, `npm run build`
- residual_risks: live API 未验证

| severity | signature | evidence | disposition | status |
|---|---|---|---|---|
| BLOCKER | `e2e::REQ-0001-003::mocked-live-chain` | E2E mock 了真实链路 | 补真实 E2E | open |

## Evidence

```text
npm test  PASS: 12 tests
```
```

`tashan-loop-log.md`（`action=loop_log` 追加，表头只写一次）：

```
| date | version | milestone | cost_profile | reviewer_context | blockers_found | escaped_defects | fixed_by_permanent_check | duration_min | notes |
|---|---|---|---|---|---:|---:|---:|---:|---|
```

## 手工兜底（没有 `tashan_loop` 工具的环境）

读/写同一份 `docs/plan/.tashan-state.json`，最小形状：

```json
{
  "version": "v1",
  "milestone": "M1",
  "stage": "plan",
  "costProfile": "standard",
  "rounds": {},
  "minutes": {},
  "gates": { "dod": "unknown", "docQa": "unknown", "e2e": "unknown" },
  "findings": [],
  "updatedAt": null
}
```

- `stage` 写阶段枚举（`analysis | design | plan | dod_gate | doc_qa_gate | tdd_red | tdd_green | refactor | e2e | review | ship | done`）。
- 门禁值只有 `pass | fail | unknown`；没过的门不能写成 pass。
- `rounds[M1]` 记录用了多少轮；`findings[]` 按上面的形状维护，关闭要改 `status` 而不是删掉。
- review 日志与 loop 日志按上面的格式手工追加，字段一个不能少。
- 完成信号逐字格式见 SKILL.md；发之前自己对照上面的分级条件。

> 插件实现与测试：`E:\development\dsh-tashan-loop`（`node test/smoke.mjs`、`node test/v3.mjs`）。
