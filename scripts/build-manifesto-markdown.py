#!/usr/bin/env python3
"""Write the manifesto as one Markdown file to attach to an AI assistant.

Reads site-src/pages/manifesto/index.main.html, so the page stays the only place
the words are edited. Run with --check to confirm the file is current. An element
marked data-page-only stays on the page and out of the file. A tag this script does
not know stops the build, so new markup can't come out garbled.
"""
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "site-src/pages/manifesto/index.main.html"
OUT = ROOT / "assets/downloads/overkill-hill-manifesto.md"
SITE = "https://overkillhill.com"
URL = f"{SITE}/manifesto/"
VOID = {"img", "br", "hr"}
BLOCKS = {"h1", "h2", "h3", "h4", "p", "div", "section", "header", "article", "ul",
          "li", "table", "pre", "aside"}
KNOWN = BLOCKS | VOID | {"a", "span", "strong", "em", "thead", "tbody", "tr", "th", "td"}
# Page furniture that means nothing outside the browser.
SKIP_CLASSES = {"hero-eyebrow", "hero-actions", "section-anchor-badge", "callout-icon",
                "btn", "manifesto-divider-actions", "manifesto-sidebar"}
HEAD = f"""# Manifesto of OverKill Hill P³™

- Source: {URL}
- Author: Jamie Hill, OverKill Hill P³™
- Terms: {SITE}/legal/

This is the full text of the published manifesto, made from the page itself.
If this copy and the page disagree, the page is right.
"""


class Node:
    def __init__(self, tag: str, attrs: dict, parent=None) -> None:
        self.tag, self.attrs, self.parent, self.children = tag, attrs, parent, []
        self.classes = set((attrs.get("class") or "").split())


class Tree(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = self.here = Node("root", {})

    def handle_starttag(self, tag, attrs) -> None:
        if tag not in KNOWN:
            raise ValueError(f"<{tag}> on line {self.getpos()[0]} has no Markdown rule yet")
        if tag == "ul" and self.here.tag == "li":
            raise ValueError(f"Nested list on line {self.getpos()[0]} has no Markdown rule yet")
        node = Node(tag, dict(attrs), self.here)
        self.here.children.append(node)
        if tag not in VOID:
            self.here = node

    def handle_startendtag(self, tag, attrs) -> None:
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag) -> None:
        if tag in VOID:
            return
        if self.here.tag != tag:
            raise ValueError(f"Unexpected </{tag}> inside <{self.here.tag}>, line {self.getpos()[0]}")
        self.here = self.here.parent

    def handle_data(self, data) -> None:
        self.here.children.append(data)


def skipped(node) -> bool:
    return (bool(node.classes & SKIP_CLASSES) or node.attrs.get("aria-hidden") == "true"
            or "data-page-only" in node.attrs)


def raw(node) -> str:
    return node if isinstance(node, str) else "".join(raw(c) for c in node.children)


def link(href: str) -> str:
    if href.startswith("#"):
        return URL + href
    return SITE + href if href.startswith("/") else href


def inline(node) -> str:
    """Return a node's text on one line, with emphasis and links kept."""
    if isinstance(node, str):
        return re.sub(r"([\\`*_\[\]<>])", r"\\\1", node)
    if skipped(node):
        return ""
    if node.tag == "br":
        return " "
    text = "".join(inline(child) for child in node.children)
    mark = {"strong": "**", "em": "*"}.get(node.tag)
    if node.classes & {"iter-badge", "reading-anchor-quote"}:
        mark = "**"
    if node.tag != "a" and not mark:
        return text
    body = re.sub(r"\s+", " ", text).strip()
    if not body:
        return ""
    shown = f"[{body}]({link(node.attrs['href'])})" if node.tag == "a" else f"{mark}{body}{mark}"
    lead = " " if text[:1].isspace() else ""
    return f"{lead}{shown}{' ' if text[-1:].isspace() else ''}"


def line(node) -> str:
    return re.sub(r"\s+", " ", inline(node)).strip()


def find(node, test) -> list:
    found = []
    for child in node.children:
        if not isinstance(child, str):
            found += ([child] if test(child) else []) + find(child, test)
    return found


def table(node) -> str:
    rows = [[line(c).replace("|", "\\|") for c in row.children if not isinstance(c, str)]
            for row in find(node, lambda n: n.tag == "tr")]
    rows.insert(1, ["---"] * len(rows[0]))
    return "\n".join(f"| {' | '.join(row)} |" for row in rows)


def callout(node) -> str:
    label, title, desc = (line(find(node, lambda n, c=c: c in n.classes)[0])
                          for c in ("callout-label", "callout-title", "callout-desc"))
    return f"{label}. [{title}]({link(node.attrs['href'])}). {desc}"


def blocks(node) -> list:
    """Turn a container into Markdown blocks, in page order."""
    out, run = [], []

    def flush() -> None:
        text = re.sub(r"\s+", " ", "".join(run)).strip()
        run.clear()
        if text:
            out.append(text)

    number = ""
    for child in node.children:
        if not isinstance(child, str) and skipped(child):
            continue
        if isinstance(child, str) or (child.tag not in BLOCKS and child.tag != "img"
                                      and not child.classes & {
                                          "cross-link-callout", "principle-number",
                                          "manifesto-og-label", "manifesto-divider-label"}):
            run.append(inline(child))
            continue
        flush()
        if "cross-link-callout" in child.classes:
            out.append(callout(child))
        elif "principle-number" in child.classes:
            number = f"{int(line(child).split()[-1])}. "
        elif child.classes & {"manifesto-og-label", "manifesto-divider-label"}:
            out.append(f"**{line(child)}**")
        elif child.tag == "h4":
            out.append(f"**{line(child)}**")
        elif child.tag in {"h1", "h2", "h3"}:
            if child.tag != "h1":
                out.append(f"{'#' * int(child.tag[1])} {number}{line(child)}")
            number = ""
        elif child.tag == "p":
            # A paragraph that opens like a heading or list item must stay a paragraph.
            text = re.sub(r"^(\d+)([.)] )", r"\1\\\2", re.sub(r"^([#+-])", r"\\\1", line(child)))
            if text:
                out.append(text)
        elif child.tag == "pre":
            out.append(f"```text\n{raw(child).strip(chr(10))}\n```")
        elif child.tag == "table":
            out.append(table(child))
        elif child.tag == "ul":
            out.append("\n".join(f"- {' '.join(blocks(item))}" for item in child.children
                                 if not isinstance(item, str)))
        elif child.tag == "img":
            out.append(f"Image: {line(child.attrs['alt'])}")
        elif "pull-quote-okh" in child.classes:
            out.append("\n>\n".join(f"> {part}" for part in blocks(child)))
        else:
            out += blocks(child)
    flush()
    return out


def render(markup: str) -> str:
    tree = Tree()
    tree.feed(re.sub(r"<!--.*?-->", "", markup, flags=re.S))
    if tree.here is not tree.root:
        raise ValueError(f"<{tree.here.tag}> is never closed")
    return HEAD + "\n" + "\n\n".join(blocks(tree.root)) + "\n"


def main() -> int:
    text = render(PAGE.read_text(encoding="utf-8"))
    if "--check" in sys.argv[1:]:
        if OUT.is_file() and OUT.read_text(encoding="utf-8") == text:
            print("Manifesto Markdown is current.")
            return 0
        print("Manifesto Markdown is out of date. Run scripts/build-manifesto-markdown.py")
        return 1
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(f"Wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
