"""物料-分类管理列表页页面对象"""
from playwright.sync_api import Page, expect

from pages.base_page import BasePage


class ItemTypePage(BasePage):
    def __init__(self, page: Page):
        super().__init__(page)
        self.name_input = page.get_by_placeholder("请输入物料类型名称")
        self.search_button = page.get_by_role("button", name="搜索")
        self.reset_button = page.get_by_role("button", name="重置")
        # 数据行：含"修改"操作按钮的行，天然排除表头行
        self.data_rows = page.get_by_role("row").filter(
            has=page.get_by_role("button", name="修改")
        )

    def assert_list_loaded(self):
        """断言分类列表已查询出数据（等待列表渲染完成，避免读到路由切换前的旧页面）"""
        expect(self.data_rows.first).to_be_visible()
        expect(self.data_rows.first.get_by_role("cell").first).not_to_be_empty()

    def search(self, name: str):
        """按物料类型名称搜索

        点击搜索后等待查询接口响应再返回，保证后续断言读到的是刷新后的列表
        """
        self.name_input.fill(name)
        with self.page.expect_response(lambda r: "itemType" in r.url):
            self.search_button.click()

    def get_first_row_name(self) -> str:
        """取列表第一行的物料类型名称"""
        return self.data_rows.first.get_by_role("cell").first.inner_text()
