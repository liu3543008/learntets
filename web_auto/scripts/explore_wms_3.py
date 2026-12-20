"""页面探索脚本 3：登录 → 物料 → 分类管理，输出列表页结构"""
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
        page.wait_for_url("**/index")
        page.wait_for_load_state("networkidle")

        # ---- 物料 → 分类管理 ----
        page.get_by_role("menuitem", name="物料").click()
        page.wait_for_timeout(500)  # 等待子菜单展开动画（仅探索脚本使用）
        page.get_by_role("menuitem", name="分类管理").click()
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1500)  # 等待列表数据加载（仅探索脚本使用）

        print(f"当前 URL: {page.url}")
        print("=" * 60)
        print("【分类管理页 ARIA Snapshot】")
        print(page.locator("body").aria_snapshot())
        print("=" * 60)

        print("【查询表单 input】")
        for el in page.locator(".el-form input").all():
            print(f"  placeholder={el.get_attribute('placeholder')!r} class={el.get_attribute('class')!r}")

        print("【操作按钮】")
        for el in page.locator(".el-form button, .el-table").all():
            tag = el.evaluate("e => e.tagName")
            if tag == "BUTTON":
                print(f"  button text={el.inner_text().strip()!r}")

        browser.close()


if __name__ == "__main__":
    main()
