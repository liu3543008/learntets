"""WMS 登录后主框架页面对象：封装顶部菜单导航"""
from playwright.sync_api import Page

from pages.base_page import BasePage


class HomePage(BasePage):
    def __init__(self, page: Page):
        super().__init__(page)
        self.menubar = page.get_by_role("menubar")

    def navigate_to(self, parent_menu: str, sub_menu: str):
        """通过顶部菜单导航：先展开父菜单，再点击子菜单项

        父菜单（el-submenu）的可访问名混入了 svg 图标字符，不能精确匹配，
        用包含匹配并限定在 menubar 内保证唯一；
        子菜单是叶子节点 router-link，可精确匹配，且父菜单是 menuitem
        不是 link，天然避免"出入库"父菜单干扰"入库"子菜单这类问题
        """
        self.menubar.get_by_role("menuitem", name=parent_menu).click()
        self.page.get_by_role("link", name=sub_menu, exact=True).click()
