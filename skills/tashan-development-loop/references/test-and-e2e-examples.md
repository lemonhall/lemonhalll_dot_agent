# 测试与 E2E 示例

> 正文规则见 SKILL.md「执行：TDD 与 E2E」。这里只放具体写法和样例。

## 三类必写场景

| 类型 | 说明 | 示例 |
|---|---|---|
| 正常路径 | 标准输入 → 预期输出 | 合法邮箱 + 密码 → 登录成功 |
| 异常路径 | 非法/缺失/冲突输入 → 预期错误 | 空密码 → 报错；重复注册 → 报错 |
| 边界条件 | 极值、临界、特殊字符、并发、超时 | 密码恰好 8 位；128 位；Unicode 用户名 |

## 边界条件检查清单

- [ ] 空值 / null / undefined / 空字符串
- [ ] 最小值 / 最大值 / 刚好超出范围
- [ ] 零 / 负数 / 极大数
- [ ] 特殊字符：`<script>`、SQL 注入、Unicode、emoji、换行符
- [ ] 重复操作：连续提交两次、重复创建
- [ ] 并发 / 竞态：两个请求同时改同一资源
- [ ] 超时 / 网络异常：超时、连接断开
- [ ] 权限边界：未登录访问、越权、过期 token
- [ ] 数据量边界：空列表、单条、大量数据（分页边界）
- [ ] 状态转换边界：A → B 的合法/非法转换

按改动实际涉及的面挑，不必全填。

## 命名与追溯

命名：`test_<被测行为>_<输入条件>_<预期结果>`，例如
`test_login_with_empty_password_returns_400`。

测试文件或函数 docstring 标注 Req ID：

```python
def test_password_minimum_length():
    """
    REQ-0001-005: 密码最小长度为 8 位
    边界：7 位失败，8 位成功
    """
    assert validate_password("1234567") is False
    assert validate_password("12345678") is True
```

## E2E 文件布局

```
tests/e2e/
├── test_user_registration_flow.py   # 一个文件 = 一个用户流程
├── test_payment_checkout_flow.py
└── conftest.py                      # 共享 fixtures
```

每个 E2E 测试：写清用户故事；覆盖从入口到出口的完整流程；失败时有截图/日志/网络记录；可独立运行，不依赖其他测试的顺序。

## 工具推荐

| 项目类型 | 推荐工具 |
|---|---|
| Web 前端 / 全栈 | Playwright |
| Web API / 后端 | pytest + httpx，或 Playwright API testing |
| 移动端 | Detox（React Native）/ Maestro |
| CLI | 断言脚本 / bats-core |
| 桌面应用 | Playwright（Electron）等 |
| 游戏 / Godot | GdUnit4 + 场景级测试 |

## Playwright 示例（Web）

```python
# tests/e2e/test_user_login_flow.py
import pytest
from playwright.sync_api import Page, expect


def test_user_can_login_and_see_dashboard(page: Page):
    """用户故事：已注册用户输入正确邮箱密码，应看到 Dashboard。
    对应 REQ-0001-003。"""
    page.goto("/login")
    expect(page.get_by_role("heading", name="Login")).to_be_visible()
    page.get_by_label("Email").fill("test@example.com")
    page.get_by_label("Password").fill("secure-password-123")
    page.get_by_role("button", name="Sign In").click()
    expect(page).to_have_url("/dashboard")
    expect(page.get_by_text("Welcome, Test User")).to_be_visible()


def test_user_sees_error_on_wrong_password(page: Page):
    """对应 REQ-0001-004。"""
    page.goto("/login")
    page.get_by_label("Email").fill("test@example.com")
    page.get_by_label("Password").fill("wrong-password")
    page.get_by_role("button", name="Sign In").click()
    expect(page.get_by_text("Invalid credentials")).to_be_visible()
    expect(page).to_have_url("/login")
```

## 不适用 E2E 时写什么

文档、配置、测试基建、纯内部重构：不强制 E2E，也不要求红测。用一条能复现的检查作为替代验证，例如：

```bash
python scripts/doc_hygiene_check.py --root .   # 期望 exit 0
npm run lint                                   # 期望 exit 0
pytest tests/test_pure_parser.py               # 期望 12 passed
```

把命令与结果写进证据，并把它当作 `gate_e2e=pass` 的依据。
