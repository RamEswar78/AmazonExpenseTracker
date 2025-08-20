import scrapy
from ..items import ProductItem
from datetime import datetime
import re
from urllib.parse import urlparse, parse_qs

class AmazonSpider(scrapy.Spider):
    name = "amazon_spider"
    allowed_domains = [
    'amazon.com',
    'amazon.in',
    'amazon.co.uk',
    'amazon.de',
    'amazon.ca'
]

    def start_requests(self):
        url = getattr(self, 'url', None)
        asin = getattr(self, 'asin', None)

        if asin and not url:
            url = f"https://www.amazon.com/dp/{asin}"
        if not url:
            raise ValueError("pass url or asin: scrapy crawl amazon_spider -a url=...")

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko)"
        }
        yield scrapy.Request(url, headers=headers, callback=self.parse, meta={'selenium': True})

    def parse(self, response):
        item = ProductItem()
        item['url'] = response.url
        # attempt to extract ASIN
        m = re.search(r"/dp/([A-Z0-9]{10})", response.url)
        item['asin'] = m.group(1) if m else None

        title = response.xpath('//span[@id="productTitle"]/text()').get()
        if title:
            item['title'] = title.strip()
        # price: try multiple selectors because Amazon varies
        price = response.xpath('//span[@id="priceblock_ourprice"]/text()').get() \
            or response.xpath('//span[@id="priceblock_dealprice"]/text()').get()
        if price:
            # clean price like "$1,234.56"
            p = price.strip().replace(',', '')
            currency = p[0]
            item['price'] = float(re.sub(r'[^0-9.]', '', p))
            item['currency'] = currency
        else:
            # fallback: look for meta tags
            price_meta = response.xpath('//span[contains(@class,"a-price-whole")]/text()').get()
            frac = response.xpath('//span[contains(@class,"a-price-fraction")]/text()').get()
            if price_meta:
                raw = price_meta + ('.' + frac if frac else '')
                item['price'] = float(raw.replace(',', ''))
                item['currency'] = '$'

        item['timestamp'] = datetime.utcnow().isoformat()
        yield item
