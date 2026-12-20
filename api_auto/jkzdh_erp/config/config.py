# 环境基准地址
# BASE_URL = "http://1.95.210.32:9002/api/cloud-api"

# excel格式的测试用例文件配置
EXCEL_FILE = "./data/测试用例完整版.xlsx"
SHEET_NAME = "Sheet1"

# mysql配置
# DB_HOST = "1.95.210.32"
# DB_PORT = 3306
# DB_NAME = "xingyun"
# DB_USER = "root"
# DB_PASSWORD = "xiaobeiup2025"

# mysql资源销毁
SQL1 = 'SELECT * from base_data_product ORDER BY create_time desc;'
SQL2 = 'SELECT * from base_data_product ORDER BY create_time desc;'


# 飞书相关的配置文件
# webhook地址
WEBHOOK = "https://open.feishu.cn/open-apis/bot/v2/hook/6015aeeb-aedf-4de1-a675-e2ab2c22a1a0"

# 项目名称
PROJECT = "星云ERP"

# 是否发送飞书消息的开关
FEISHU_IS_SEND = True

# 测试报告的地址
import os
if os.environ["ENV"] == "test":
    REPORT_PATH = "http://192.168.10.171:8080/view/all/job/jkzdh_git_erp/allure/"
elif os.environ["ENV"] == "prod":
    REPORT_PATH = "http://192.168.10.171:8080/job/jkzdh_git_erp_pord/allure/"
