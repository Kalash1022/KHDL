from car_crawler.core.response import ParseResult
from car_crawler.parsers.common import ParseError, html, jsonld_item, pagination, structured_data


class JsonLdParser:
    """Example adapter for a source that publishes complete Car JSON-LD."""

    def parse(self, response, scope):
        soup = html(response)
        items = [item for node in structured_data(soup) if (item := jsonld_item(node, response, "jsonld"))]
        urls = []
        for node in soup.select('a[data-listing][href]'):
            from car_crawler.utils.url import normalize_url
            url = normalize_url(node["href"], response.url)
            if url and scope(url):
                urls.append(url)
        urls.extend(pagination(soup, response.url, scope))
        if not items and not urls:
            raise ParseError("No Car/Product JSON-LD or data-listing links found")
        return ParseResult(items, list(dict.fromkeys(urls)))
