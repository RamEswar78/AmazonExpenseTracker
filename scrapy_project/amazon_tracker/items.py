import scrapy

class ProductItem(scrapy.Item):
    url = scrapy.Field()
    asin = scrapy.Field()
    title = scrapy.Field()
    price = scrapy.Field()
    currency = scrapy.Field()
    timestamp = scrapy.Field()  # UTC isoformat
