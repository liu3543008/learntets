# 星云ERP 接口自动化测试框架

Excel 数据驱动的接口自动化框架，技术栈：pytest + openpyxl + requests + jinja2 + jsonpath + pymysql + allure + ddddocr。
**核心职责：根据用户给出的接口信息，向 `jkzdh_erp/data/测试用例完整版.xlsx` 的 Sheet1 追加测试用例行。**

## 目录结构与运行机制

```
jkzdh_erp/
├── run.py                  # 入口: python run.py test|prod, 设置环境变量 URL/DB/ENV → pytest → allure报告 → 飞书通知
├── conftest.py             # session 结束后执行 config.SQL1/SQL2 做数据清理
├── config/config.py        # EXCEL_FILE/SHEET_NAME、飞书 webhook、清理 SQL
├── data/测试用例完整版.xlsx  # ★ 测试用例文件 (Sheet1)
├── testcases/test_runner.py # 唯一测试运行器, @pytest.mark.parametrize 驱动, 每行Excel=一条用例
└── utils/
    ├── excel_utils.py      # read_excel(): 第2行为字段名key, 第3行起为数据, is_true 为真才读取
    ├── analyse_case.py     # 解析 method/url/headers/params/data/json/files, 字符串值会被 eval()
    ├── send_request.py     # send_http_request(=requests.request); send_jdbc_request 返回 fetchone()[0]
    ├── asserts.py          # http_assert(两种模式) / jdbc_assert
    ├── extractor.py        # json_extractor / jdbc_extractor → 写入全局字典 all
    ├── ocr_utils.py        # get_res_sn_captcha() 验证码OCR识别, 返回 {"sn":.., "captcha":..}
    └── allure_utils.py     # allure 报告 feature/story/title
```

执行流程（每条用例）：
1. `case = eval(Template(str(case)).render(all))` — 整条用例经 Jinja2 渲染，`{{变量名}}` 替换为全局字典 all 中的值（变量不存在时渲染为空字符串）
2. `analyse_case(case)` — 解析请求；url = 环境变量URL + path；headers/params/data/json/files 是字符串则 eval()
3. `send_http_request(**request_data)` — 透传给 requests.request
4. `http_assert(case, res)` + `jdbc_assert(case)` — 断言
5. `json_extractor(case, all, res)` + `jdbc_extractor(case, all)` — 断言通过后提取关联数据

用例按 **Excel 行顺序**执行；`@pytest.mark.flaky(reruns=3)` 失败重试 3 次。

## Excel 用例规范（生成用例必须严格遵守）

- Sheet1 第 1 行：中文表头（说明用，框架不读）；第 2 行：英文字段名（框架读取的 key）；第 3 行起：用例数据
- 新用例**追加到已有数据下方**，不得改动表头和既有用例
- 共 18 列，顺序固定：`id, feature, story, title, method, path, headers, params, data, json, files, check, expected, sql_check, sql_expected, jsonExData, sqlExData, is_true`

| 字段 | 必填 | 填写规则 |
|---|---|---|
| id | 是 | 递增数字 |
| feature / story / title | 是 | 简洁中文，进入 Allure 报告（模块/场景/标题） |
| method | 是 | 小写 get/post/put/delete |
| path | 是 | 以 `/` 开头，**不含域名**（域名在 run.py 环境变量 URL 中） |
| headers | 否 | 字典字符串，如 `{"accept":"application/json, text/plain, */*","x-auth-token":"{{token}}"}` |
| params | 否 | 字典字符串（query 参数），如 `{"pageIndex":1,"pageSize":20}` |
| data | 否 | 字典字符串，表单请求体；可内嵌 Python 表达式 |
| json | 否 | 字典字符串，JSON 请求体（与 data 按接口要求二选一） |
| files | 否 | 字典字符串，文件上传 |
| check | 否 | 列表字符串，如 `["code","scName"]`，要断言的响应字段名 |
| expected | **是** | 列表字符串，如 `[200,"某某"]`，与 check 按位置一一对应；check 为空时做响应文本包含断言 |
| sql_check | 否 | SQL 语句，被校验的值放 SELECT 第一列 |
| sql_expected | 否 | 与 SQL 结果第一行第一列做相等断言（需与 sql_check 同时填写才生效） |
| jsonExData | 否 | `{"变量名":"jsonpath表达式"}`，如 `{"token":"$..token"}` |
| sqlExData | 否 | `{"变量名":"SQL语句"}`，提取结果第一行第一列 |
| is_true | 是 | 填 `TRUE` 才执行 |

### 单元格语法硬性规则（eval 决定）

1. headers/params/data/json/files/check/expected/jsonExData/sqlExData 都会被 **Python eval()**，必须是合法 Python 字面量：
   - 布尔写 `True`/`False`（**不是** JSON 的 `true`/`false`）
   - 空值写 `None`（**不是** `null`）
   - 字符串一律用**双引号**；**禁止单引号**（会破坏 test_runner 对整条用例的 str+eval）
2. data/json 等字段可直接调用 `analyse_case` 模块可见的函数，如：
   `{"username":"1000@admin","password":"admin","sn":get_res_sn_captcha()["sn"],"captcha":get_res_sn_captcha()["captcha"]}`
3. expected 必填且必须是列表（`asserts.py` 无条件先 eval expected）

## 断言机制（生成 check/expected 时遵循）

- **check 有值**：check 与 expected 按位置 zip；实际值 = `jsonpath(res.json(), "$..字段名")[0]`（`$..` 递归下降，**只取第一个匹配**）；**相等断言、类型敏感**（响应 code 是数字，expected 就写 `200` 不写 `"200"`）；字段不存在会直接报错
- **check 为空**：expected 中每个值做 `str(e) in res.text` 子串包含断言
- **数据库断言**：sql_check 与 sql_expected 同时有值才执行；取 SQL 结果**第一行第一列**做相等断言

## 接口关联机制（生成 jsonExData/{{变量}} 时遵循）

- 全局字典 `TestRunner.all` 跨用例共享
- 提取：`jsonExData = {"变量名":"$..字段"}` → all[变量名]；`sqlExData = {"变量名":"SQL"}` → all[变量名]
- 引用：后续用例任意字段写 `{{变量名}}`（Jinja2 渲染），典型如 headers 中 `"x-auth-token":"{{token}}"`
- **提取方必须排在引用方之前**（按行序执行）；**提取发生在断言之后**，断言失败则后续关联用例连锁失败
- 登录依赖链：id=1 获取验证码（提取 sn/image）→ id=2 登录（data 中用 `get_res_sn_captcha()`，提取 token）→ 业务接口用 `{{token}}`。新增需要鉴权的用例直接引用 `{{token}}`，不要重复写登录用例

## 生成用例自检清单

- [ ] path 以 `/` 开头且不含域名；method 小写
- [ ] 需要鉴权的接口 headers 带 `"x-auth-token":"{{token}}"`，且排在登录用例之后
- [ ] 每个 eval 单元格可被 Python 正确解析（双引号、True/False/None、无单引号）
- [ ] check 与 expected 列表长度一致、位置对应、类型与响应一致
- [ ] 时间范围类参数（如 createStartTime/createEndTime）在有效范围内
- [ ] is_true 填 `TRUE`；id 递增不重复
- [ ] 写入 Excel 时用 openpyxl 读写，保持 Sheet1 结构、第2行字段名不动

## 运行与验证

```bash
cd jkzdh_erp
python run.py test   # 测试环境
python run.py prod   # 生产环境
# 报告: report/html_report/index.html (需本机已安装 allure 命令行)
```
