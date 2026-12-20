"""页面探索脚本 2：登录 WMS → 进入 物料-分类管理，输出列表页结构"""
import sys

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")

BASE_URL = "http://60.204.225.104"


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1920, "height": 1080})
        page.goto(BASE_URL)
        page.wait_for_load_state("networkidle")

        # ---- 登录 ----
        page.get_by_placeholder("账号").fill("admin")
        page.get_by_placeholder("密码").fill("123456")
        page.get_by_placeholder("验证码").fill("2")
        page.get_by_role("button", name="登 录").click()
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(2000)  # 等待前端路由与菜单渲染（仅探索脚本使用）

        print(f"登录后 URL: {page.url}")
        print(f"页面标题: {page.title()}")
        print("=" * 60)
        print("【登录后页面 ARIA Snapshot（菜单部分）】")
        snapshot = page.locator("body").aria_snapshot()
        # 菜单通常在 aside/nav 中，先打印整体结构
        print(snapshot[:4000])
        print("=" * 60)

        # ---- 菜单元素明细 ----
        print("【菜单项】")
        for el in page.locator(".el-menu .el-submenu__title, .el-menu .el-menu-item, "
                               "[class*=menu] li, aside a, nav a").all():
            try:
                text = el.inner_text().strip()
                if text:
                    print(f"  tag={el.evaluate('e => e.tagName')} class={str(el.get_attribute('class'))[:60]!r} text={text!r}")
            except Exception:
                pass

        browser.close()


if __name__ == "__main__":
    main()
