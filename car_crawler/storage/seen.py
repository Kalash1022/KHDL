"""Snapshot-local listing identity; identical IDs in different sources differ."""


def listing_key(item):
    return (str(item.get("source", "")), str(item.get("listing_id", "")))
