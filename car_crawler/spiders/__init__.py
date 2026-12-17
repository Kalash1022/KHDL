from car_crawler.spiders.oto import OtoSpider

SPIDERS = {spider.name: spider for spider in (OtoSpider,)}
CRAWL_SOURCES = tuple(name for name in SPIDERS if name != "jsonld")
