"""页面探索脚本：打开 WMS 系统，输出页面结构与关键元素信息（等价于 MCP 的 snapshot 探索）"""
import sys

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")

TARGET_URL = "http://60.204.225.104/item/itemType"


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1920, "height": 1080})
        page.goto(TARGET_URL)
        page.wait_for_load_state("networkidle")

        print(f"最终 URL: {page.url}")
        print(f"页面标题: {page.title()}")
        print("=" * 60)

        # 1. aria 快照（等价 MCP snapshot）
        print("【ARIA Snapshot】")
        print(page.locator("body").aria_snapshot())
        print("=" * 60)

        # 2. 关键表单元素明细
        print("【input 元素】")
        for el in page.locator("input").all():
            print(f"  type={el.get_attribute('type')!r} name={el.get_attribute('name')!r} "
                  f"placeholder={el.get_attribute('placeholder')!r} id={el.get_attribute('id')!r} "
                  f"class={el.get_attribute('class')!r}")

        print("【button 元素】")
        for el in page.locator("button").all():
            print(f"  text={el.inner_text()!r} type={el.get_attribute('type')!r} "
                  f"class={el.get_attribute('class')!r}")

        print("【验证码相关元素（img/canvas）】")
        for el in page.locator("img, canvas").all():
            print(f"  tag={el.evaluate('e => e.tagName')} src={str(el.get_attribute('src'))[:80]!r} "
                  f"class={el.get_attribute('class')!r} alt={el.get_attribute('alt')!r}")

        browser.close()


if __name__ == "__main__":
    main()
