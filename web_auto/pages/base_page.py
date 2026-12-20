"""页面对象基类：封装所有页面通用的操作与断言，页面对象一律继承本类"""
import re

from playwright.sync_api import Locator, Page, expect


class BasePage:
    def __init__(self, page: Page):
        self.page = page

    # ---- 通用操作 ----
    def goto(self, url: str):
        """打开页面（相对路径基于 base_url）"""
        self.page.goto(url)

    def wait_for_page_load(self):
        """等待页面加载完成"""
        self.page.wait_for_load_state("load")

    def get_title(self) -> str:
        return self.page.title()

    # ---- 通用断言（统一走 expect，自动重试）----
    def assert_visible(self, locator: Locator):
        expect(locator).to_be_visible()

    def assert_hidden(self, locator: Locator):
        expect(locator).to_be_hidden()

    def assert_text(self, locator: Locator, text: str):
        expect(locator).to_have_text(text)

    def assert_url_contains(self, keyword: str):
        expect(self.page).to_have_url(re.compile(keyword))
