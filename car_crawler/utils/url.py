from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit


def normalize_url(url, base=None):
    try:
        parts = urlsplit(urljoin(base, url) if base else url)
        if parts.scheme.lower() not in ("http", "https") or not parts.hostname:
            return None
        if parts.username or parts.password:
            return None
        port = parts.port
        host = parts.hostname.lower().encode("idna").decode("ascii")
        if ":" in host:
            host = f"[{host}]"
        if port and not ((parts.scheme == "http" and port == 80) or (parts.scheme == "https" and port == 443)):
            host += f":{port}"
        # Keep application query parameters: ordering can have meaning.
        query = urlencode([(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
                           if not k.lower().startswith("utm_") and k.lower() not in ("fbclid", "gclid")])
        return urlunsplit((parts.scheme.lower(), host, parts.path or "/", query, ""))
    except (ValueError, UnicodeError, TypeError):
        return None


def origin(url):
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}"
