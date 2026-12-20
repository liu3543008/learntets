"""WMS 登录页页面对象"""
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
        # 按钮文本为"登 录"（中间有空格），与页面可访问名保持一致
        self.submit_button = page.get_by_role("button", name="登 录")

    def goto(self):
        self.page.goto(self.URL)

    def login(self, username: str, password: str, captcha: str):
        """登录成功自动跳转到 /index 工作台，URL 变化代表登录流程完成"""
        self.username_input.fill(username)
        self.password_input.fill(password)
        self.captcha_input.fill(captcha)
        self.submit_button.click()
        expect(self.page).to_have_url(re.compile("index"))
