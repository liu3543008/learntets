# CLAUDE.md — Web 自动化测试项目规范

本文件是 Claude 在本项目中的工作准则。所有脚本的生成、修改、执行、报告输出都必须遵循本规范。

---

## 1. 项目概述

基于 **Python + Playwright + MCP** 的 Web 自动化测试项目。核心工作流：

```
[自然语言需求 / MCP 页面探索]
        ↓
[生成 / 修复 Playwright 测试脚本]
        ↓
[Playwright Test Runner 本地执行 或 CI/CD 执行]
        ↓
[生成测试报告（Allure）]
```

**对 Claude 的核心要求**：任何测试脚本生成或修复后，必须实际运行验证通过才算完成，不允许只交付未运行的代码。

---

## 2. 技术栈

| 用途 | 技术 |
|---|---|
| 语言 | Python 3.10+ |
| 浏览器自动化 | Playwright（sync API） |
| 测试框架 | pytest + pytest-playwright |
| 设计模式 | Page Object Model（POM） |
| 测试报告 | Allure（allure-pytest） |
| 页面探索 | Playwright MCP（accessibility snapshot） |

---

## 3. 项目结构

```
10web自动化讲解项目/
├── tests/                  # 测试用例，按业务模块分子目录
│   ├── test_login.py
│   └── ...
├── pages/                  # 页面对象（POM）
│   ├── base_page.py        # BasePage：封装通用操作
│   └── login_page.py
├── config/
│   └── settings.py         # 环境地址、超时等配置（从环境变量读取）
├── data/                   # 测试数据（json/yaml/csv）
├── reports/                # 报告与产物输出目录（不入库）
├── conftest.py             # 全局 fixture（base_url、登录态等）
├── pytest.ini
├── requirements.txt
└── CLAUDE.md
```

---

## 4. Playwright 脚本生成规范（最重要）

### 4.1 定位器策略（严格按优先级）

1. **`page.get_by_role()`** —— 首选，如 `page.get_by_role("button", name="登录")`
2. **`page.get_by_label()` / `page.get_by_placeholder()` / `page.get_by_text()`** —— 表单和文本元素
3. **`page.get_by_test_id()`** —— 页面有 `data-testid` 时使用
4. **CSS / XPath** —— 最后手段

**禁止**使用以下脆弱定位方式：
- 动态 class（如 `.css-1a2b3c`）、`nth-child` 层级链、绝对 XPath
- 纯文本内容定位易被文案变更打碎的，优先用 role + name 组合

### 4.2 等待策略

- **禁止** `time.sleep()` 和 `page.wait_for_timeout()` 硬等待
- 利用 Playwright 自动等待 + `expect()` 的 Web First Assertion（自动重试）
- 需要显式等待时用：`expect(locator).to_be_visible()`、`page.wait_for_url()`、`page.wait_for_load_state()`

### 4.3 断言规范

- 统一使用 `expect()`，不用 `assert locator.is_visible()` 这类无重试的写法
- **每个用例至少包含 1 个显式断言**，禁止"只操作不验证"
- 断言信息明确：验证 URL、可见性、文本内容、元素状态

### 4.4 用例独立性

- 每个用例独立可运行，禁止用例之间共享状态、相互依赖
- 测试数据在用例内准备，禁止依赖执行顺序
- 禁止 `try/except` 吞掉异常后 `pass` —— 失败必须暴露

### 4.5 POM 规范

- 页面操作一律封装到 `pages/` 下的页面对象，测试文件不出现大段裸定位器
- 页面对象继承 `BasePage`，通过 `self.page` 访问 Playwright page
- 页面方法命名用动词：`login()`、`goto()`、`submit_form()`
- 页面跳转后返回下一个页面对象，支持链式调用

```python
# pages/login_page.py 示例（WMS 真实代码）
import re

from playwright.sync_api import Page, expect
from pages.base_page import BasePage


class LoginPage(BasePage):
    URL = "/login"

    def __init__(self, page: Page):
        super().__init__(page)
        self.username_input = page.get_by_placeholder("账号")
        self.password_input = page.get_by_placeholder("密码")
        self.captcha_input = page.get_by_placeholder("验证码")
        self.submit_button = page.get_by_role("button", name="登 录")

    def goto(self):
        self.page.goto(self.URL)

    def login(self, username: str, password: str, captcha: str):
        self.username_input.fill(username)
        self.password_input.fill(password)
        self.captcha_input.fill(captcha)
        self.submit_button.click()
        expect(self.page).to_have_url(re.compile("index"))
```

### 4.6 用例结构（AAA）

```python
# tests/test_login.py 示例
import re

from playwright.sync_api import Page, expect
from pages.login_page import LoginPage


def test_login_success(page: Page):
    # Arrange：准备数据与页面
    login_page = LoginPage(page)

    # Act：执行登录
    login_page.goto()
    login_page.login("admin", "123456", "2")

    # Assert：登录成功跳转到工作台
    expect(page).to_have_url(re.compile("index"))
```

> 注意：Python 版 `to_have_url()` 只接受字符串（精确/glob）或 `re.compile()` 正则，**不支持 lambda**（那是 JS 版的特性）。"URL 包含某关键字"一律用 `re.compile("关键字")`。

### 4.7 命名与标记

- 测试文件：`test_<模块>.py`；用例：`test_<场景>_<预期结果>`
- 页面对象类：`<页面名>Page`；模块名用 snake_case
- 用例打标记：`@pytest.mark.smoke`（冒烟）、`@pytest.mark.regression`（回归）
- 中文注释说明业务含义，复杂操作必须注释

---

## 5. MCP 页面探索 → 脚本生成工作流

1. **探索**：用 Playwright MCP 打开目标页面，基于 **accessibility snapshot**（元素 `ref`）识别页面元素，不依赖截图猜坐标
2. **产出页面元素清单**：记录关键元素的 role / name / 用途，作为编写 Page Object 的依据
3. **生成 Page Object**：元素清单 → `pages/xxx_page.py`
4. **生成测试用例**：自然语言需求 → `tests/test_xxx.py`（AAA 结构）
5. **运行验证**：`pytest tests/test_xxx.py -v` 实际执行，失败则修复后重跑
6. **出报告**：见第 7 节

---

## 6. 脚本修复规范

- **Flaky 用例优先修根因**：换稳定定位器、修正等待条件，不轻易开 retry
- 确需重试的，用 `pytest-rerunfailures` 并注明原因，最多重试 2 次
- 修复后**连续运行 3 次全部通过**才算修复完成
- 页面变更导致的大面积失败：先更新 Page Object，不要逐个用例打补丁

---

## 7. 测试执行与报告

### 本地执行

```bash
pytest                          # 全量执行
pytest -m smoke                 # 冒烟
pytest --headed                 # 有头模式调试
pytest --tracing retain-on-failure --screenshot only-on-failure --video retain-on-failure
```

失败用例必须保留 **截图 + trace + video**（用 `playwright show-trace reports/` 排查）。

### Allure 报告

```bash
pytest --alluredir=reports/allure-results
allure serve reports/allure-results
```

- 用例用 `@allure.feature` / `@allure.story` / `@allure.title` 标注，报告按业务可读
- 失败时在 conftest 中自动附加截图到 Allure 报告

### CI/CD

- 无头执行，开启 trace/screenshot/video 失败保留
- 报告产物（allure-results）作为构建 artifact 归档

---

## 8. 环境配置

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
```

`requirements.txt` 至少包含：`playwright`、`pytest`、`pytest-playwright`、`allure-pytest`。

---

## 9. 配置与敏感信息

- 环境地址、账号密码等**从环境变量读取**（`config/settings.py` 统一封装），禁止硬编码进脚本或提交到仓库
- 默认环境：测试环境，切换环境通过 `BASE_URL` 环境变量
