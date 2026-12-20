# CLAUDE.md

本文件用于指导在 **本项目（Excel 数据驱动接口自动化框架）** 中生成 / 维护测试用例。

---

## 1. 项目定位

- 技术栈：pytest + requests + openpyxl + jsonpath + Jinja2 + PyMySQL + allure。
- **唯一测试运行器**：`testcases/test_runner.py`。
- **用例只写在 Excel 里**，不在 Python 中新增用例函数，也不新增 test_*.py。
- 用例文件：`./data/测试用例完整版.xlsx`，sheet：`Sheet1`（见 `config/config.py`）。
- 环境基准地址：`BASE_URL = "http://127.0.0.1:8888/api/private/v1"`。
- 运行：`python run.py`（执行 → 生成 `./report/json_report` → 导出 `./report/html_report`）。
- **Python 需 ≥ 3.12**（`test_runner.py` 使用了 PEP 701 f-string 嵌套同类引号语法）。

## 2. 目录结构

```
config/config.py        BASE_URL、Excel 路径、MySQL 连接、收尾清理 SQL
data/测试用例完整版.xlsx  用例数据源
utils/excel_utils.py    读取 Excel（第 2 行为 key，第 3 行起为数据，仅 is_true 为真的行执行）
utils/analyse_case.py   解析单条用例 → requests 请求参数
utils/send_request.py   发 HTTP 请求 / 执行 SQL
utils/asserts.py        HTTP 断言 + 数据库断言
utils/extractor.py      JSON 提取 + 数据库提取（接口关联）
utils/allure_utils.py   allure feature/story/title
testcases/test_runner.py 唯一运行器
conftest.py             session 级收尾，执行 SQL1/2/3 清理测试数据
```

## 3. 单条用例执行链路（改动前必须理解）

1. `read_excel()`：读第 2 行英文 key，第 3 行起逐行组装 `dict`，**只保留 `is_true` 为真的行**。
2. `TestRunner.all = {}` 是**类属性**，跨用例共享，用于保存提取的关联变量。
3. `case = eval(Template(str(case)).render(all))`：整行数据先做 Jinja2 渲染（替换 `{{VAR}}`），再 `eval` 回 Python 对象。
4. `analyse_case()`：`url = BASE_URL + path`，并对 `headers/params/data/json/files` 逐个 `eval`。
5. `send_http_request(**request_data)`：`requests.request(...)`。
6. `http_assert()` → `jdbc_assert()`：**断言在提取之前**，断言失败即中断，不会产生关联变量。
7. `json_extractor()` → `jdbc_extractor()`：写入 `all`。

## 4. Excel 字段规范

表结构固定为 3 段：**第 1 行中文说明（代码不读）→ 第 2 行英文 key（代码按此取值）→ 第 3 行起数据**。
**列顺序可变，key 名不可改**；新增列必须同步改 `test_runner.py` 及 utils 代码。

| key | 中文 | 类型 | 填写规则 |
|---|---|---|---|
| `id` | 编号 | int / str | 唯一。用于日志与 allure 标题 `ID:{id} -- {title}` |
| `feature` | 模块 | str | allure 一级分组，如 `登录`、`用户管理` |
| `story` | 场景 | str | allure 二级分组，如 `查询成功`、`新增成功` |
| `title` | 标题 | str | 用例标题，写清“做什么 + 结果” |
| `method` | 请求方式 | str | 小写 `get/post/put/delete`，直接传给 requests |
| `path` | 路径 | str | **必须以 `/` 开头**，运行时会拼在 BASE_URL 后 |
| `headers` | 请求头 | dict 字面量 | 如 `{"Authorization": "{{TOKEN}}"}`，无需鉴权留空 |
| `params` | url 参数 | dict 字面量 | 如 `{"pagenum": 1, "pagesize": 1}` |
| `data` | data 参数 | dict 字面量 | 表单/urlencoded 场景使用 |
| `json` | json 参数 | dict 字面量 | 如 `{"username": "admin", "password": "123456"}` |
| `files` | 文件参数 | dict 字面量 | 如 `{"file": ("1.jpg", open("./file/1.jpg", "rb"), "jpg")}`，相对路径以项目根为基准 |
| `check` | 校验字段 | jsonpath 表达式 | 如 `$..msg`；**留空则退化为文本包含断言** |
| `expected` | 预期结果 | 与 check 提取值同类型 | `check` 非空时必须与 jsonpath 结果**类型和值都相等**；`check` 为空时必须是**字符串** |
| `sql_check` | 数据库校验内容 | select 语句 | 只取**首行首列**；与 `sql_expected` 同时填写才生效 |
| `sql_expected` | 数据库预期结果 | 标量 | 与 `sql_check` 成对出现，类型需与数据库返回一致 |
| `jsonExData` | json 提取 | dict 字面量 | `{"变量名": "$..jsonpath"}`，变量名全大写、语义化 |
| `sqlExData` | sql 提取 | dict 字面量 | `{"变量名": "select ... "}`，只取首行首列 |
| `is_true` | 是否执行 | 布尔 | **必须为 TRUE 才会被执行**；空白/False 一律跳过 |

### 单元格内容硬性要求

- 所有 `headers/params/data/json/files/jsonExData/sqlExData` 单元格必须是**合法 Python 字面量**（因为会被 `eval`）：
  - 用双引号，禁止中文引号、禁止注释、禁止尾随逗号；
  - 布尔写 `True/False`，空值写 `None` 或直接留空。
- 数据库相关单元格中的 SQL 若含单引号，整个单元格仍要用双引号包裹，例如：
  `{"ADMIN_NAME": "select mg_name from sp_manager where mg_name = 'admin'"}`
- `path`、`json`、`headers` 中可写 `{{变量名}}`，由 Jinja2 在运行时替换。
- 转义风险：`expected`、提取值中不要含未转义的双引号；token 等值会被直接拼进 Python 字面量。

## 5. 断言机制（生成用例时必须匹配）

### 5.1 HTTP 断言（`utils/asserts.py::http_assert`）

- `check` 非空：`jsonpath.jsonpath(res.json(), check)[0] == expected` —— **严格等值比较，不做类型转换**。
  - `expected` 在 Excel 中写成数字（如 `0`、`200`）才会得到 int；
  - 接口返回字符串 `"0"` 时必须把 `expected` 写成文本，否则类型不一致导致失败；
  - jsonpath 无匹配会抛 `IndexError`；多匹配只取**第一个**，表达式应尽量唯一定位。
- `check` 为空：`expected in res.text` —— 子串包含断言，**`expected` 必须是字符串**（写数字会 `TypeError`）。适合无统一 `msg` 字段或只校验片段文本的场景。

### 5.2 数据库断言（`jdbc_assert`）

- 条件：`sql_check` 与 `sql_expected` **都非空**，否则整段跳过。
- 语义：`select` 结果首行首列 `==` `sql_expected`。
- `sql_check` 必须是能返回单值的查询；`sql_expected` 类型（数字/字符串）要与数据库字段一致。

## 6. 接口关联机制

1. **提取**（断言通过后执行）
   - `jsonExData`：对响应体执行 jsonpath，取 `[0]`，写入 `all[变量名]`。
   - `sqlExData`：执行 SQL，取首行首列，写入 `all[变量名]`。
2. **引用**：后续用例整行先经 Jinja2 `render(all)`，再 `eval`。
   - 字符串场景必须带引号：`{"Authorization": "{{TOKEN}}"}`；
   - 数字/JSON 内嵌数字不能带引号：`{"rid": {{ROLE_BOSS_ID}}}`、`/users/{{JAY_ID}}/state/true`。
3. **传递范围**：`TestRunner.all` 为类属性，**整个测试 session 共享**，按 Excel 行顺序依次覆盖。
4. **顺序依赖**：变量必须先被提取再被引用。上游用例被 `is_true` 关闭、断言失败或排在下游之后 → 变量不存在 → Jinja 渲染为空字符串，请求会静默变成缺参/空 token（不报语法错），极难排查。
5. **推荐变量命名**（与现有用例保持一致）：

| 变量 | 来源 |
|---|---|
| `TOKEN` | `POST /login` → `$..token` |
| `JAY_ID` | `POST /users` → `$..id` |
| `ROLE_BOSS_ID` | `POST /roles` → `$..roleId` |
| `CAT_ID` | `POST /categories` → `$..cat_id` |
| `ATTR_ID` | `POST /categories/{id}/attributes` → `$..attr_id` |
| `GOODS_ID` | `POST /goods` → `$..goods_id` |
| `ORDER_ID` | `GET /orders` → `$..order_id` |

## 7. 生成新用例的流程

1. 先读 `data/测试用例完整版.xlsx` 现有行，确认模块、场景、`id`、变量名风格与序号段（现有执行段为 100–137）。
2. 按业务链路排序：**登录 → 查询 → 新增 → 修改 → 删除**，被依赖的用例必须排在前面。
3. 每条用例补齐 18 个字段；无内容的列留空（不要写 `None` 字符串）。
4. 新增/修改数据的用例，字段值要能与 `config/config.py` 中的清理 SQL（`SQL1/2/3`）或自身删除用例对应，避免脏数据残留。
5. 写完后自检（见第 8 节），再运行 `python run.py` 验证。

## 8. 自检清单

- [ ] `id` 唯一；`is_true` 为 TRUE。
- [ ] `path` 以 `/` 开头且不含 `BASE_URL`。
- [ ] 所有 dict 单元格是合法 Python 字面量（英文双引号、无尾逗号）。
- [ ] `check` 非空时，`expected` 与 jsonpath 取值类型一致；`check` 为空时 `expected` 是字符串。
- [ ] `sql_check` 与 `sql_expected` 成对出现。
- [ ] 引用的 `{{变量}}` 已由前序用例提取，且字符串场景加了引号、数字场景未加引号。
- [ ] 删除/新增类用例的执行顺序与数据依赖一致，不会互相污染。
- [ ] 仅新增 Excel 行；**不要修改 `test_runner.py`、`utils/*`、`config/config.py`**，除非明确要求改框架。
