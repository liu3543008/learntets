"""物料模块-分类管理测试用例"""
import re

import allure
import pytest
from playwright.sync_api import Page, expect

from config.settings import settings
from pages.home_page import HomePage
from pages.item_type_page import ItemTypePage
from pages.login_page import LoginPage


@allure.feature("物料模块")
class TestItemType:

    @pytest.fixture(autouse=True)
    def goto_item_type_page(self, page: Page):
        """前置条件：登录 WMS 并进入 物料-分类管理 列表页"""
        login_page = LoginPage(page)
        login_page.goto()
        login_page.login(settings.USERNAME, settings.PASSWORD, settings.CAPTCHA)
        HomePage(page).navigate_to("物料", "分类管理")
        expect(page).to_have_url(re.compile("item/itemType"))

    @allure.title("登录后查询物料分类列表成功")
    @allure.story("查询分类列表成功")
    @pytest.mark.smoke
    def test_query_item_type_list_success(self, page: Page):
        # Arrange：前置 fixture 已完成登录并进入列表页
        item_type_page = ItemTypePage(page)

        # Assert：搜索区与列表数据加载成功
        item_type_page.assert_visible(item_type_page.name_input)
        item_type_page.assert_list_loaded()

    @allure.story("按物料类型名称搜索")
    @pytest.mark.regression
    @pytest.mark.xfail(
        reason="疑似系统缺陷：分类管理搜索未按名称过滤——请求 GET /wms/itemType/noPageList "
               "未携带名称参数，列表始终返回全量数据（已用逐键输入验证排除脚本问题）",
        strict=False,  # strict=False：缺陷修复后测试转 XPASS，可感知修复
    )
    def test_search_item_type_by_name(self, page: Page):
        # Arrange：取列表中已有的第一行名称作为搜索关键词（不依赖固定数据）
        item_type_page = ItemTypePage(page)
        expect(item_type_page.data_rows.first).to_be_visible()
        keyword = item_type_page.get_first_row_name()

        # Act：按名称搜索
        item_type_page.search(keyword)

        # Assert：结果至少一条，且每行名称都包含关键词
        expect(item_type_page.data_rows.first).to_contain_text(keyword)
        for row in item_type_page.data_rows.all():
            assert keyword in row.inner_text()
