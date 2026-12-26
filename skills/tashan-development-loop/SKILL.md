---
name: tashan-development-loop
description: Use when 项目需要 PRD/Spec、版本化执行计划（docs/plan/vN-*）、TDD/E2E、独立 Review Loop、完成信号和可审计追溯来交付中大型功能；尤其适用于担心文档漂移、测试后补、E2E 逃逸、追溯断链、过早宣称 done 的场景。
---

# 塔山项目循环

把「愿景 → 版本化计划 → 里程碑 → 红绿重构 → 独立 Review → 差异 → 下一版」做成可验证的闭环。只认三样：可执行的计划、可重复的证据、有边界的评审。名字取自塔山阻击战：目标锁定，只认结果。

## 档位：先选体量

| 档位 | 什么时候用 | 要写的文档 | 验证 | Review 预算 |
|---|---|---|---|---|
| 不进循环 | ≤10 行 bugfix、一次性 spike、纯文案/配置勘误 | 无 | 一条能复现的检查 | 无 |
| `light` | 局部功能/修复 | vN-index 里的 Goal + 验收即可 | 行为改动：红→绿测试；文档/配置：一条命令 | 1 轮 / 10 分钟 |
| `standard` | 中大型功能 | PRD（含 Req ID）+ vN-index + vN-topic 计划 | 单测 + 用户可达路径的 E2E | ≤3 轮 / 45 分钟 |
| `strict` | 发布、数据迁移、安全/支付/权限 | 同 standard + ECN 全量留痕 | 全量 + 第二 reviewer 或人工复核 | ≤3 轮 / 90 分钟 |

档位同时约束**文档体量、验证深度、review 预算**；选了就写进 state，不混用。轮数是硬挡（以 `tashan_loop` 状态为准），分钟数是自报提示；轮数用尽仍不通过 → `verdict=escalated`，交给下一版或人类。

## 状态机：用 `tashan_loop` 工具

DSH 里用 `tashan_loop`（状态存 `docs/plan/.tashan-state.json`，两个日志按下面格式落盘）。**进阶段、过门禁、记 Review、发信号前都先调它**：

- `action=status project_dir=<绝对路径>`：看现在到哪、还剩几轮、是否有未处置发现。
- `action=stage`：填 `version`、`milestone`、`cost_profile`、`stage`；过门禁后填 `gate_dod` / `gate_doc_qa` / `gate_e2e`（`pass|fail|unknown`）。
- `action=review`：每轮 Review 一条，findings 带 `severity`、`signature`、`evidence`、`disposition`、`status`。
- `action=loop_log`：追加 catch-rate 行。
- `action=signal tashan_status=...`：过门才给逐字信号；**工具说禁止就不发**，按它给的 reason 补。

阶段顺序：`analysis → design → plan → dod_gate → doc_qa_gate → tdd_red → tdd_green → refactor → e2e → review → ship → done`。一次只推进一个 `in_progress`。没工具的环境按 `references/tool-protocol.md` 手工维护同一份 state。

## 十步速查

| # | 做什么 | 产物 |
|---|---|---|
| 0 | 选档位，写 Goal、边界、里程碑 | `docs/plan/vN-index.md` |
| 1 | standard+ 写 PRD，每条需求有 Req ID 与可二元判定的验收 | `docs/prd/PRD-NNNN-<topic>.md` |
| 2 | 拆计划：Goal / PRD Trace / Scope / Acceptance / Files / Steps / Risks | `docs/plan/vN-<topic>.md` |
| 3 | index 含里程碑表、计划索引、追溯矩阵、ECN 索引、差异列表 | `docs/plan/vN-index.md` |
| 4 | DoD 硬度自检 → `gate_dod=pass` | 未过不写代码 |
| 5 | Doc QA 自检 → `gate_doc_qa=pass` | 未过不写代码 |
| 6 | 写红测 → 跑到红 → 实现 → 跑到绿 → 重构仍绿 | 测试与证据 |
| 7 | 端到端/等价验证 → `gate_e2e=pass` | E2E Gate |
| 8 | 独立 Review，≤ 预算轮 | `docs/plan/tashan-review-log.md` |
| 9 | 差异写进 v(N+1)，commit + push，发信号 | 收尾 |

## 两道硬门禁（写代码之前）

**DoD 硬度自检**，不过就停在 plan：

1. 每条验收可二元判定或可量化，有阈值/数字。
2. 每条验收绑定可重复的验证方式：命令/测试 + 预期输出（exit code、关键日志、产物路径）。
3. 至少 1 条反作弊条款：验证**行为结果**，不是改名、文件存在或凑测试数量。
4. Scope 写明不做什么。

反面例子：`tests/ 下无 *smoke* 文件名`（只是改名）、`每个测试文件 ≥10 个用例`（会凑数）。
正面例子：`POST /login 用错密码返回 401，且不写 session cookie`，命令 `pytest tests/test_login.py -k wrong_password`，期望 exit 0 且 `1 passed`。

**Doc QA**：每条 Req ID 有范围、验收口径、优先级；每个计划能追到 Req ID，或明确标 `基础设施/偿债`；每个验收带命令与预期；术语/ID 一致；ECN 已同步到 PRD 与 vN-index。细项见 `references/doc-review-checklist.md`。

## 文档约定

- **PRD**：`docs/prd/PRD-NNNN-<topic>.md`；需求编号 `REQ-NNNN-NNN`（前四位对应 PRD 编号，如 `REQ-0001-003`）。模板见 `references/prd-template-openspec.md`。
- **vN-index**（`docs/plan/vN-index.md`）必须含：愿景/Goal、里程碑表（范围、DoD、验证命令、状态）、计划索引、追溯矩阵（`Req ID → 计划 → 测试 → 证据`，断链要补）、ECN 索引、差异列表。
- **vN 计划**（`docs/plan/vN-<topic>.md`）至少：Goal、PRD Trace、Scope（含不做）、Acceptance、Files、Steps（红→绿→重构）、Risks。
- **ECN**：只有改变需求范围、验收口径或设计约束才写。放 `docs/ecn/ECN-NNNN-<topic>.md`，模板 `references/ecn-template.md`；同步 PRD 标注 `[已由 ECN-NNNN 变更]` 与 vN-index。错别字与实现细节不写 ECN。小改可 3–5 行，但必须留痕。
- **计划变更**：未开工可原地改并记原因；已开工要改验收口径走 ECN；大改把原条目作废、写入差异列表与下一版。

## 执行：TDD 与 E2E

- 行为改动：先写失败测试并跑到红（记命令与预期失败原因）→ 实现 → 跑到绿 → 必要重构仍绿。测试覆盖正常/异常/边界，docstring 标 Req ID。示例与边界清单见 `references/test-and-e2e-examples.md`。
- **不改运行时行为的改动**（文档、配置、测试基建、纯重构）不要求红测：用一条能复现的检查（`doc_hygiene_check.py`、lint、构建、快照）证明前后，把命令与结果写进证据。
- **E2E 只在改到用户可达路径时强制**：每个这样的里程碑至少 1 条自动化、有断言、可独立运行的流程测试，失败时带截图/日志。文档/配置/纯内部重构不强制 E2E，但要把 `gate_e2e=pass` 记为替代验证的结果并写清命令。
- 工具推荐：Web → Playwright；API → pytest + httpx；CLI → 断言脚本 / bats；Godot → GdUnit4 场景级测试。

## 独立 Review Loop

进入前：`gate_dod`、`gate_doc_qa`、`gate_e2e` 都是 pass，代码在工作区/分支里可看。

- **独立性**：用新鲜上下文的 reviewer（子 agent 或人工），只给 PRD、vN、测试输出、diff，不给 maker 的推理链。prompt 让 reviewer 专门找 PRD 漂移、DoD 软化、测试后补、E2E 逃逸、追溯断链、空实现。同模型要写 `reviewer_context=same-model`。
- **严重度**：`BLOCKER` 阻塞（违反 PRD/DoD、测试失败、E2E 断、追溯断链、完成信号不合法、安全/数据风险）；`MAJOR` 本轮修，或有理由地延后并写进下一版；`MINOR` / `NOTE` 可携带。**BLOCKER 未处置不得发信号**；MAJOR 必须有 `fixed / deferred / accepted` 之一与去向。
- **不重报 ≠ 修复**：用 `action=review` 记录时，上一轮还 open 的发现默认保持 open。只有本轮明确带同签名 `status=fixed|deferred|accepted`（或新评审重新给出结论）才关闭。工具不会静默 supersede。
- **签名**：`<area>::<requirement-or-file>::<failure-mode>`。同签名下一轮仍 open → `stuck`；已 `fixed` 的签名再出现 → `regression`；两者自动升为 BLOCKER。
- **有界**：默认最多 3 轮（light 1 轮）。第 2 轮起只复查上轮 BLOCKER/MAJOR 与回归。预算用尽 → `verdict=escalated`，写残余风险，交人/下一版。最后一轮后要么修复完毕，要么升级；不许带着 BLOCKER 发信号。
- **落盘**：`action=review` 会追加 `docs/plan/tashan-review-log.md`（字段：reviewer_context / round / cost_profile / verdict / counts / stuck_signatures / regression_signatures / commands_checked / residual_risks / Findings / Evidence）。格式见 `references/tool-protocol.md`。

## 触发审计与跨运行记忆

- 每个 vN-index 的回顾区记：`expected_review_triggers / actual_review_runs / skipped_triggers / skip_reasons / mitigation`。连续 2 个里程碑有跳过 → 下轮先修触发。
- catch-rate 日志 `docs/plan/tashan-loop-log.md` 用 `action=loop_log` 追加；`escaped_defects` 在逃逸被发现后补填，谁发现谁补。
- 同类 BLOCKER 第 2 次出现 → 固化成永久检查（脚本、CI、hook）。连续 5 次标准档 review 0 blocker 且 0 escape → 可降档或缩窄抽检；一旦有 escape → 升档或补检查。

## 完成信号

只有对应层级真的完成才发；不确定就不发。逐字格式，单独占行：

```text
TASHAN_COMPLETION_SIGNAL_BEGIN
tashan_version=vN
tashan_status=v_doc_writing_done|v_milestone_done|v_task_fully_done
tashan_milestone=M1|M2|M3|none
tashan_verdict=done
TASHAN_COMPLETION_SIGNAL_END
```

| 状态 | 允许条件 |
|---|---|
| `v_doc_writing_done` | 本轮 PRD / plan / index / 追溯矩阵写完，`gate_doc_qa=pass`，无 open BLOCKER |
| `v_milestone_done` | 该里程碑 DoD 满足；三道门禁 pass；该里程碑至少 1 条 review；无 open BLOCKER/MAJOR |
| `v_task_fully_done` | 全部里程碑 done（以 vN-index 为准）；满足上一行；commit + push 与差异收尾完成 |

- `tashan_milestone` 只在 `v_milestone_done` 时填真实里程碑，其余填 `none`。
- 必须先 `tashan_loop action=signal tashan_status=...`，**只把它返回的 text 贴进收尾回复**。工具只校验它读得到的 state / index；「全部里程碑完成」以 `vN-index` 为准。
- 还差测试、push、文档、人工确认、review → 不发信号；自然语言里也不能说 done。文字里出现“还没…/待补…”通常就不该发。

## 提交与推送

- 每个可验收 slice 一个 commit；push 按里程碑（remote 可用时）。提交信息 `vN: <type>: <简述>`，type 用 `feat / test / doc / fix / refactor / chore`。
- push 失败写进 vN-index 回顾区（原因 + 下一步），不假装已交付。

## 跳步信号 → 必须动作

| 你想说的话 | 必须做什么 |
|---|---|
| 先写实现更快，测试后补 | 停下，先写红测；文档/配置用可复现检查替代 |
| 我已经手动测过了 | 固化成自动断言；E2E 只对用户可达路径强制 |
| E2E 太重 / 这次只改文档 | 改到用户路径才要 E2E；否则记替代验证命令 |
| 这个小改动不用写 ECN | 只有改验收口径/范围才要 ECN；其他写 commit 说明 |
| 只差 live smoke / push，先说 done | 补完再发；工具会拒绝 |
| Review 太贵，跳过吧 | 降档到 light，别静默跳过；跳过记入触发审计 |
| 我自己检查过了 | 自检不是独立 Review：换新鲜上下文，给对抗式 prompt |
| 还有 BLOCKER，但用户能先用 | 不发信号；修复、证伪或 escalated |
| 差不多 / 应该没问题 | 改写成可二元判定的验收 + 命令 + 预期输出 |

## 自动检查

```bash
# 在项目根执行（脚本路径按本机 skill 安装位置）
python "C:/Users/lemon/.agents/skills/tashan-development-loop/scripts/doc_hygiene_check.py" --root .
```

它实际检查：治理文档（prd/ecn/plan）里的模糊词（忽略代码块与行内代码）；PRD 的 Req ID 是否被计划引用、计划是否引用了不存在的 Req；每个 vN 计划是否有 PRD Trace 或 `基础设施/偿债` 标注；ECN 是否在 PRD 与计划中出现；docs 内相对 Markdown 链接是否指向存在的文件。state 标了 `costProfile=light` 时跳过 PRD/ECN 追溯检查。Review 记录、门禁、成本档位、完成信号由 `tashan_loop` 校验，脚本不重复。参数见 `--help`。

## 参考文件（按需读）

- `references/prd-template-openspec.md` — PRD 模板
- `references/ecn-template.md` — ECN 模板
- `references/doc-review-checklist.md` — Doc QA 清单
- `references/traceability-matrix-template.md` — 追溯矩阵
- `references/test-and-e2e-examples.md` — 测试 / E2E 示例与边界清单
- `references/project-structure-example.md` — 推荐目录结构
- `references/tool-protocol.md` — `tashan_loop` 状态字段、Review 日志格式、手工兜底

## 版本变更日志

| 版本 | 日期 | 变更内容 |
|---|---|---|
| v3.0 | 2026-12-26 | 正文从 973 行精简到约 160 行，模板/示例下沉 references；四张重复表合一；接入 `tashan_loop`；修掉坏 DoD 示例；档位覆盖全流程；E2E/TDD/ECN/push 改为按条件强制；ECN 只在范围/验收变化时写 |
| v2.2 | 2026-06-18 | 按 meta-loop 评审补强闭环设计：独立 Review Loop、严重度门禁、3 轮上限、发现签名/回归、触发审计、成本档位、catch-rate 日志、废弃/缩窄标准 |
| v2.1 | 2026-04-19 | 新增 stop hook 友好的完成信号协议与三种状态 |
| v2.0 | 2026-02-09 | 新增 ECN、E2E Gate、测试规范、编号规则、计划变更规则 |
| v1.0 | — | 初始版本 |
