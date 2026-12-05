"""Shared XML parsing for locale and site-wide sitemap validation.

Unqualified sitemap tags remain accepted for legacy fixtures. Tags in the
official sitemap namespace are accepted whether that namespace is default or
prefixed. Matching local names in every other namespace are ignored.
"""

from __future__ import annotations

from dataclasses import dataclass
from xml.etree import ElementTree

SITEMAP_NAMESPACE = "http://www.sitemaps.org/schemas/sitemap/0.9"
ACCEPTED_NAMESPACES = frozenset(("", SITEMAP_NAMESPACE))


@dataclass(frozen=True)
class SitemapUrlEntry:
    """One URL record, retaining source position and any location defect."""

    position: int
    location: str | None
    lastmod: str | None
    issue: str | None


@dataclass(frozen=True)
class SitemapDocument:
    """Parsed sitemap locations and URL records without collapsing duplicates."""

    locations: tuple[str, ...]
    entries: tuple[SitemapUrlEntry, ...]
    has_urlset_root: bool
    locations_outside_entries: tuple[str, ...]
    lastmods_outside_entries: tuple[str, ...]


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _namespace(tag: str) -> str:
    if tag.startswith("{"):
        return tag[1:].split("}", 1)[0]
    return ""


def _is_sitemap_tag(tag: str, name: str) -> bool:
    return _local_name(tag) == name and _namespace(tag) in ACCEPTED_NAMESPACES


def parse_sitemap_xml(text: str) -> SitemapDocument:
    """Parse a well-formed sitemap, preserving duplicate order and first lastmod."""
    root = ElementTree.fromstring(text)
    url_nodes = [
        element for element in root.iter()
        if _is_sitemap_tag(element.tag, "url")
    ]
    entry_location_ids = {
        id(element)
        for url_node in url_nodes
        for element in url_node.iter()
        if element is not url_node and _is_sitemap_tag(element.tag, "loc")
    }
    entry_lastmod_ids = {
        id(element)
        for url_node in url_nodes
        for element in url_node.iter()
        if element is not url_node and _is_sitemap_tag(element.tag, "lastmod")
    }
    locations = tuple(
        element.text.strip()
        for element in root.iter()
        if _is_sitemap_tag(element.tag, "loc")
        and element.text
        and element.text.strip()
    )
    locations_outside_entries = tuple(
        (element.text or "").strip()
        for element in root.iter()
        if _is_sitemap_tag(element.tag, "loc")
        and id(element) not in entry_location_ids
    )
    lastmods_outside_entries = tuple(
        (element.text or "").strip()
        for element in root.iter()
        if _is_sitemap_tag(element.tag, "lastmod")
        and id(element) not in entry_lastmod_ids
    )

    entries: list[SitemapUrlEntry] = []
    for position, url_node in enumerate(url_nodes, start=1):
        loc_nodes = [
            element for element in url_node.iter()
            if element is not url_node and _is_sitemap_tag(element.tag, "loc")
        ]
        if len(loc_nodes) != 1:
            entries.append(SitemapUrlEntry(
                position,
                None,
                None,
                f"must contain exactly one <loc> element; found {len(loc_nodes)}",
            ))
            continue

        loc_node = loc_nodes[0]
        if list(loc_node):
            entries.append(SitemapUrlEntry(
                position, None, None, "has malformed markup inside <loc>"
            ))
            continue
        location = (loc_node.text or "").strip()
        if not location:
            entries.append(SitemapUrlEntry(position, None, None, "has an empty <loc> value"))
            continue

        lastmod_nodes = [
            element for element in url_node.iter()
            if element is not url_node and _is_sitemap_tag(element.tag, "lastmod")
        ]
        lastmod_node = lastmod_nodes[0] if lastmod_nodes else None
        lastmod = (
            lastmod_node.text.strip()
            if lastmod_node is not None
            and not list(lastmod_node)
            and lastmod_node.text
            else None
        )
        entries.append(SitemapUrlEntry(position, location, lastmod, None))

    return SitemapDocument(
        locations,
        tuple(entries),
        _is_sitemap_tag(root.tag, "urlset"),
        locations_outside_entries,
        lastmods_outside_entries,
    )
