"""全局 fixture 与钩子：base_url、浏览器上下文、统一超时、失败截图附加 Allure"""
import allure
import pytest
from playwright.sync_api import Page

from config.settings import settings


@pytest.fixture(scope="session")
def base_url(request):
    """base_url 优先级：--base-url 命令行参数 > 环境变量 BASE_URL > settings 默认值"""
    return request.config.getoption("base_url") or settings.BASE_URL


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    """统一浏览器上下文配置"""
    return {
        **browser_context_args,
        "viewport": {"width": 1920, "height": 1080},
        "locale": "zh-CN",
    }


@pytest.fixture
def page(page: Page):
    """包装 pytest-playwright 的 page fixture，应用统一默认超时"""
    page.set_default_timeout(settings.DEFAULT_TIMEOUT)
    return page


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    """用例失败时自动截图，附加到 Allure 报告"""
    report = yield
    if report.when == "call" and report.failed:
        page = item.funcargs.get("page")
        if page is not None and not page.is_closed():
            allure.attach(
                page.screenshot(),
                name="失败截图",
                attachment_type=allure.attachment_type.PNG,
            )
    return report
