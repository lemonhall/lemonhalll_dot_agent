# 推荐目录结构与追溯矩阵示例

## 目录

```
project-root/
├── docs/
│   ├── prd/
│   │   ├── VISION.md                     # 可选；也可写在 PRD 顶部
│   │   ├── PRD-0001-user-auth.md
│   │   └── PRD-0002-payment-flow.md
│   ├── ecn/
│   │   ├── ECN-0001-auth-token-expiry.md
│   │   └── ECN-0002-password-policy-update.md
│   └── plan/
│       ├── v1-index.md                   # 里程碑、计划索引、追溯矩阵、ECN 索引、差异
│       ├── v1-auth-backend.md
│       ├── v1-auth-frontend.md
│       ├── v2-index.md
│       ├── v2-payment-integration.md
│       ├── tashan-review-log.md          # tashan_loop action=review 追加
│       ├── tashan-loop-log.md            # tashan_loop action=loop_log 追加
│       └── .tashan-state.json            # tashan_loop 机器状态
├── tests/
│   ├── unit/
│   ├── integration/
│   └── e2e/
└── src/
```

## 追溯矩阵示例（写在 vN-index 或单独文件）

| Req ID | PRD | vN Plan | 单元/集成测试 | E2E 测试 | 证据 | 状态 |
|---|---|---|---|---|---|---|
| REQ-0001-001 | PRD-0001 §2.1 | v1-auth-backend Step1 | `test_auth_service.py::test_create_user_*` | `test_user_registration_flow.py` | CI log #42 | done |
| REQ-0001-002 | PRD-0001 §2.2 | v1-auth-backend Step3 | `test_auth_service.py::test_login_*` | `test_login_flow.py` | CI log #43 | done |
| REQ-0001-003 | PRD-0001 §2.3 | v1-auth-frontend Step1 | `test_auth_api.py::test_token_*` | `test_login_flow.py` | — | blocked |
| REQ-0001-004 | PRD-0001 §2.4 [已由 ECN-0001 变更] | v1-auth-backend Step5 | `test_auth_service.py::test_token_expiry_*` | — | — | in progress |

状态为 blocked / in progress 或证据为 `—` 的行，就是断链，补齐前不能宣称该需求已交付。
E2E 列为 `—` 而状态为 done 时，应该能指出不适用的理由与替代验证命令。
