from car_crawler.spiders.bonbanh import BonBanhSpider
from car_crawler.spiders.chotot import ChoTotSpider
from car_crawler.spiders.oto import OtoSpider
from car_crawler.spiders.other_site import JsonLdSpider

SPIDERS = {spider.name: spider for spider in (BonBanhSpider, ChoTotSpider, OtoSpider, JsonLdSpider)}
CRAWL_SOURCES = tuple(name for name in SPIDERS if name != "jsonld")
