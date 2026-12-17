"""Real concurrent engine/SQLite integration with offline responses only."""

import logging
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from car_crawler.batch import crawl_parallel
from car_crawler.config.settings import Settings
from car_crawler.core.response import ParseResult, Response
from car_crawler.core.downloader import AccessBlocked
from car_crawler.core.scheduler import Scheduler
from car_crawler.parsers.oto_parser import OtoParser
from car_crawler.parsers.chotot_parser import ChoTotParser
from car_crawler.spiders.base_spider import BaseSpider
from car_crawler.spiders.bonbanh import BonBanhSpider
from car_crawler.spiders.chotot import ChoTotSpider
from car_crawler.spiders.oto import OtoSpider
from car_crawler.storage.checkpoint import Checkpoint


BASES = {'bonbanh':'https://bonbanh.com/oto', 'chotot':'https://xe.chotot.com/mua-ban-oto', 'oto':'https://oto.com.vn/mua-ban-xe'}
DETAILS = {'bonbanh':'https://bonbanh.com/xe-toyota-vios-42/', 'chotot':'https://xe.chotot.com/mua-ban-oto/42.htm',
           'oto':'https://oto.com.vn/mua-ban-xe-toyota-vios/xe-dep-aidxc42'}


def fake_spider(source):
    class Spider(BaseSpider):
        name = source
        start_urls = (BASES[source],)
        allowed_hosts = (BASES[source].split('/')[2],)

        def parse(self, response):
            if self.listing_id(response.url):
                return ParseResult(items=[{'source':source, 'listing_id':'42', 'title':'Toyota Vios 2020', 'brand':'Toyota',
                    'model':'Vios', 'year':2020, 'price':700000000, 'url':response.url, 'crawl_time':response.fetched_at}])
            page2 = self.start_urls[0]+'?page=2'
            page3 = self.start_urls[0]+'?page=3'
            alias = DETAILS[source]+'?tracking=other'
            return ParseResult(urls=[DETAILS[source], alias, page3 if response.url==page2 else page2])
    return Spider


class ParallelTests(unittest.TestCase):
    def test_stop_saves_all_workers_and_resume_keeps_the_same_runs(self):
        with tempfile.TemporaryDirectory() as folder:
            stop=threading.Event()
            barrier=threading.Barrier(3)
            class Downloader:
                def __init__(self,*args,**kwargs): self.limiter=type('Limiter',(),{})()
                def get(self,url,**kwargs):
                    if url in BASES.values():
                        barrier.wait(timeout=3)
                        stop.set()
                    return Response(url,200,{},b'html',fetched_at='2026-12-10T01:00:00+07:00')
                def close(self): pass
            with patch('car_crawler.batch.SPIDERS',{source:fake_spider(source) for source in BASES}), patch('car_crawler.batch.Downloader',Downloader):
                result=crawl_parallel(Path(folder),stop_event=stop)
                self.assertEqual(result['status'],'interrupted')
                self.assertTrue(all(row['status']=='interrupted' and row['pending']>0 for row in result['sources']))
                old_runs={row['source']:row['run_id'] for row in result['sources']}
                stop.clear()
                result=crawl_parallel(Path(folder),resume_latest=True,stop_event=stop)
                self.assertEqual(result['status'],'complete')
                self.assertEqual({row['source']:row['run_id'] for row in result['sources']},old_runs)
                self.assertTrue(all(row['items']==1 for row in result['sources']))
                self.assertTrue(all((Path(folder)/'raw'/f'{source}_{run}.csv').exists() for source,run in old_runs.items()))

    def test_one_blocked_source_does_not_stop_other_sources_or_report_success(self):
        with tempfile.TemporaryDirectory() as folder:
            class Downloader:
                def __init__(self,*args,**kwargs): self.limiter=type('Limiter',(),{})()
                def get(self,url,**kwargs):
                    if url==BASES['bonbanh']: raise AccessBlocked('fixture blocked')
                    return Response(url,200,{},b'html',fetched_at='2026-12-10T01:00:00+07:00')
                def close(self): pass
            with patch('car_crawler.batch.SPIDERS',{source:fake_spider(source) for source in BASES}), patch('car_crawler.batch.Downloader',Downloader):
                result=crawl_parallel(Path(folder))
            self.assertEqual(result['status'],'completed_with_errors')
            results={row['source']:row for row in result['sources']}
            self.assertEqual(results['bonbanh']['status'],'blocked')
            self.assertTrue(all(results[source]['status']=='complete' and results[source]['items']==1 for source in ('oto','chotot')))

    def test_three_workers_overlap_and_deduplicate_ids_and_repeated_pages(self):
        with tempfile.TemporaryDirectory() as folder:
            barrier = threading.Barrier(3)
            seen = []
            lock = threading.Lock()
            class Downloader:
                def __init__(self, settings, hosts, sleep=None):
                    self.limiter = type('Limiter', (), {})()
                    self.settings = settings
                def get(self, url, **kwargs):
                    with lock: seen.append(url)
                    logging.getLogger('car_crawler').info('FETCH %s', url)
                    if url in BASES.values(): barrier.wait(timeout=3)
                    return Response(url,200,{'Content-Type':'text/html'},b'<html></html>',fetched_at='2026-12-10T01:00:00+07:00')
                def close(self): pass
            logger=logging.getLogger('car_crawler')
            old_level=logger.level
            logger.setLevel(logging.INFO)
            progress=[]
            try:
                with patch('car_crawler.batch.SPIDERS',{source:fake_spider(source) for source in BASES}), patch('car_crawler.batch.Downloader',Downloader):
                    result=crawl_parallel(Path(folder),delay=0.5,on_progress=lambda rows:progress.append(rows))
                self.assertEqual(result['status'],'complete')
                self.assertEqual(len(seen),9)
                self.assertEqual(len(set(seen)),9)
                self.assertTrue(all(row['items']==1 and row['done']==3 for row in result['sources']))
                self.assertEqual(len(progress[-1]),3)
                db=Checkpoint(Path(folder)/'checkpoints/crawler.sqlite3')
                try:
                    self.assertEqual(db.connection.execute('SELECT count(*) FROM listing_pages WHERE duplicate_of IS NOT NULL').fetchone()[0],3)
                    self.assertEqual(db.connection.execute('SELECT count(*) FROM items').fetchone()[0],3)
                    for run in db.list_runs():
                        text=(Path(folder)/'logs'/f"{run['source']}_{run['run_id']}.log").read_text(encoding='utf-8')
                        self.assertIn(BASES[run['source']],text)
                        for other in BASES:
                            if other!=run['source']: self.assertNotIn(BASES[other],text)
                finally: db.close()
            finally: logger.setLevel(old_level)

    def test_old_completed_bonbanh_and_chotot_restore_listings_without_detail_refetch(self):
        with tempfile.TemporaryDirectory() as folder:
            db=Checkpoint(Path(folder)/'crawl.sqlite3')
            try:
                for spider in (BonBanhSpider(),ChoTotSpider()):
                    source=spider.name
                    db.create_run(source,source,Settings().to_dict(),list(spider.start_urls))
                    scheduler=Scheduler(db,source,spider,Settings())
                    scheduler.add([BASES[source],DETAILS[source]])
                    db.finish_page(source,BASES[source]);db.finish_page(source,DETAILS[source])
                    settings=Settings.for_source(source)
                    self.assertEqual(spider.prepare_resume(db,source,Settings().to_dict(),settings),1)
                    scheduler=Scheduler(db,source,spider,settings)
                    self.assertEqual(scheduler.add([DETAILS[source]+'?other=1']),0)
                    self.assertEqual(db.stats(source).get('pending'),1)
            finally: db.close()

    def test_oto_uses_published_brand_and_model_links_without_filter_explosion(self):
        spider=OtoSpider()
        html='''<div class="item-car"><h3><a href="/mua-ban-xe-toyota-vios/xe-dep-aidxc42">Car</a></h3></div>
        <input id="hddPageIndex" value="1"><input id="hddMaxPageIndex" value="5">
        <ul class="listMake"><li makeid="1"><a href="/mua-ban-xe-toyota">Toyota</a><ul><li modelid="2"><a href="/mua-ban-xe-toyota-vios">Vios</a></li></ul></li></ul>'''
        for path,expected,excluded in [('/mua-ban-xe','/mua-ban-xe-toyota','/mua-ban-xe-toyota-vios'),
                                        ('/mua-ban-xe-toyota','/mua-ban-xe-toyota-vios','/mua-ban-xe-honda')]:
            response=Response('https://oto.com.vn'+path,200,{},html.encode())
            result=OtoParser().parse(response,spider.allowed)
            self.assertIn('https://oto.com.vn'+expected,result.urls)
            self.assertNotIn('https://oto.com.vn'+excluded,result.urls)

    def test_hidden_oto_brands_and_their_models_are_discovered(self):
        html='''<div class="item-car"><h3><a href="/mua-ban-xe-toyota-vios/xe-dep-aidxc42">Car</a></h3></div>
        <div class="moreMakes"><ul><li makeid="1"><a href="/mua-ban-xe-acura">Acura</a>
        <ul><li modelid="2"><a href="/mua-ban-xe-acura-mdx">MDX</a></li></ul></li></ul></div>'''
        spider=OtoSpider()
        for base,expected in [('https://oto.com.vn/mua-ban-xe','https://oto.com.vn/mua-ban-xe-acura'),
                              ('https://oto.com.vn/mua-ban-xe-acura','https://oto.com.vn/mua-ban-xe-acura-mdx')]:
            result=OtoParser().parse(Response(base,200,{},html.encode()),spider.allowed)
            self.assertIn(expected,result.urls)

    def test_chotot_price_partitions_are_published_scoped_and_only_added_at_root(self):
        from bs4 import BeautifulSoup
        html='''<a href="/mua-ban-oto-gia-duoi-200-trieu-sdpr1">Under 200</a>
        <a href="/mua-ban-oto-gia-tren-2-ty-sdpr10">Over 2 billion</a>
        <a href="/mua-ban-oto-gia-duoi-200-trieu-sdpr1">Duplicate</a>
        <a href="https://other.test/mua-ban-oto-gia-tren-2-ty-sdpr10">Other host</a>
        <a href="/mua-ban-oto-toyota-sdcb2">Brand</a>'''
        soup=BeautifulSoup(html,'html.parser');spider=ChoTotSpider()
        urls=ChoTotParser.public_price_partitions(soup,BASES['chotot'],spider.allowed)
        self.assertEqual(len(urls),2)
        for base in (BASES['chotot']+'?page=2',urls[0]):
            self.assertEqual(ChoTotParser.public_price_partitions(soup,base,spider.allowed),[])


if __name__=='__main__': unittest.main()
