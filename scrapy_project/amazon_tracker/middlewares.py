from scrapy import signals
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
import scrapy


class SeleniumMiddleware:
    def __init__(self, remote_url):
        chrome_options = Options()
        chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_argument("--window-size=1920,1080")

        # ✅ Selenium 4+ uses `options` instead of `desired_capabilities`
        self.driver = webdriver.Remote(
            command_executor=remote_url,
            options=chrome_options
        )

    @classmethod
    def from_crawler(cls, crawler):
        remote_url = crawler.settings.get('SELENIUM_REMOTE_URL', 'http://localhost:4444/wd/hub')
        return cls(remote_url)

    def process_request(self, request, spider):
        self.driver.get(request.url)
        body = self.driver.page_source
        return scrapy.http.HtmlResponse(
            self.driver.current_url,
            body=body,
            encoding='utf-8',
            request=request
        )

    def __del__(self):
        try:
            self.driver.quit()
        except:
            pass
