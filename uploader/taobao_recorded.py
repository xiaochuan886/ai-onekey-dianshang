import re
from playwright.sync_api import Playwright, sync_playwright, expect


def run(playwright: Playwright) -> None:
    browser = playwright.chromium.launch(headless=False)
    context = browser.new_context(storage_state="/tmp/taobao_auth.json")
    page = context.new_page()
    page.goto("https://myseller.taobao.com/home.htm/content-center")
    page.locator(".pub-icon--CW3vVMNu").first.click()
    page.locator("iframe[title=\"发布器\"]").content_frame.get_by_text("上传视频", exact=True).click()
    page.locator("iframe[title=\"发布器\"]").content_frame.get_by_role("application").set_input_files("final-campaign-9x16.mp4")
    page.locator("iframe[title=\"发布器\"]").content_frame.get_by_role("textbox", name="加个标题让内容更吸引人").click()
    page.locator("iframe[title=\"发布器\"]").content_frame.get_by_role("textbox", name="加个标题让内容更吸引人").fill("远方的梦想 有机无添加刺梨汁 高维C鲜榨便携装")
    page.locator("iframe[title=\"发布器\"]").content_frame.get_by_role("radio", name="含AI生成内容").check()
    page.locator("iframe[title=\"发布器\"]").content_frame.get_by_role("button", name="发布内容").click()
    page.close()

    # ---------------------
    context.close()
    browser.close()


with sync_playwright() as playwright:
    run(playwright)
