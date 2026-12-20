"""项目配置：统一从环境变量读取，禁止在脚本中硬编码敏感信息"""
import os


class Settings:
    # 被测系统地址（WMS 仓库管理系统）
    BASE_URL: str = os.getenv("BASE_URL", "http://192.168.10.130")
    # 测试账号
    USERNAME: str = os.getenv("TEST_USERNAME", "admin")
    PASSWORD: str = os.getenv("TEST_PASSWORD", "123456")
    # 登录验证码（演示环境固定验证码）
    CAPTCHA: str = os.getenv("TEST_CAPTCHA", "2")
    # Playwright 默认超时（毫秒）
    DEFAULT_TIMEOUT: int = int(os.getenv("DEFAULT_TIMEOUT", "10000"))


settings = Settings()
