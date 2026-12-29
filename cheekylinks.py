"""Lanyon plugin: open links to other sites in a new tab.

Works on the finished HTML of each page, after layouts and includes, so it
doesn't matter whether a link came from Markdown, a layout, or plain HTML.
See README.md for the settings.
"""
import re
from html import unescape
from urllib.parse import urlsplit

# Files that can hold HTML links. Anything else (.js, .txt, .json, ...) is left
# alone: adding attributes to HTML inside a JavaScript string could break it.
SUFFIXES = {".html", ".htm", ".xhtml", ".php", ".md", ".markdown", ".svg"}

DEFAULT_PORTS = {"http": 80, "https": 443}

# PHP blocks can contain quotes and `>`, so they are matched as a unit.
_PHP = r"<\?(?:(?!\?>).)*\?>"
_QUOTED = rf""""(?:{_PHP}|[^"<]|<(?!\?))*"|'(?:{_PHP}|[^'<]|<(?!\?))*'"""

# The first alternatives match text that only looks like it contains links.
_TOKEN = re.compile(
    rf"""
      <!--.*?-->
    | <!\[CDATA\[.*?\]\]>
    | <\?.*?(?:\?>|\Z)
    | <(?P<raw>script|style|textarea|title)\b.*?</(?P=raw)\s*>
    | <(?P<tag>a|area)(?=[\s/>])(?P<attrs>(?:{_PHP}|{_QUOTED}|[^"'<>]|<(?!\?))*)>
    """,
    re.IGNORECASE | re.DOTALL | re.VERBOSE,
)

_ATTR = re.compile(
    rf"""\s*(?:{_PHP}|(?P<name>[^\s"'<>/=]+)(?:\s*=\s*(?P<value>{_QUOTED}|(?:{_PHP}|[^\s"'<>])+))?)""",
    re.DOTALL | re.VERBOSE,
)


def before_build(site):
    if not site.get("url"):
        print("WARNING: cheekylinks: no `url` in _config.yml, so full links to this site will open in a new tab")
    for url in _same_tab_urls(site):
        if _parse(url) is None:
            print(f"WARNING: cheekylinks: ignoring {url!r}, which is not a web address")


def after_render(site, page, rendered, path):
    if path.suffix.lower() not in SUFFIXES:
        return None
    same_tab = [parsed for url in _same_tab_urls(site) if (parsed := _parse(url))]
    return _TOKEN.sub(lambda match: _rewrite(match, same_tab), rendered)


def _same_tab_urls(site):
    """The site's own URL followed by the configured exceptions."""
    settings = site.get("cheekylinks")
    exceptions = settings.get("exceptions") if isinstance(settings, dict) else None
    if not isinstance(exceptions, list):
        exceptions = [exceptions]
    return [str(url) for url in [site.get("url"), *exceptions] if url]


def _parse(url):
    """Split a URL into (host, path, query), or None if it isn't a web address.

    http and https count as the same place. A bare `example.com/docs` is
    accepted, for use in _config.yml.
    """
    url = url.strip()
    if "://" not in url and not url.startswith("//"):
        url = "//" + url
    try:
        parts = urlsplit(url)
        host, port = parts.hostname, parts.port
    except ValueError:
        return None
    if not host or parts.scheme not in ("", "http", "https"):
        return None
    if port and port != DEFAULT_PORTS.get(parts.scheme):
        host = f"{host}:{port}"
    return host, parts.path.rstrip("/"), parts.query


def _opens_new_tab(href, same_tab):
    href = unescape(href).strip()
    # Relative links, #anchors, mailto:, tel: and so on keep their behaviour.
    if not re.match(r"(?:https?:)?//", href, re.IGNORECASE):
        return False
    link = _parse(href)
    if link is None or "<" in link[0]:  # malformed, or the host is filled in by PHP
        return False
    return not any(_is_under(link, base) for base in same_tab)


def _is_under(link, base):
    """True if link is base itself or a page below it."""
    host, path, query = link
    base_host, base_path, base_query = base
    if host != base_host:
        return False
    if base_query:
        return (path, query) == (base_path, base_query)
    return path == base_path or path.startswith(base_path + "/")


def _rewrite(match, same_tab):
    if not match["tag"]:
        return match[0]

    attrs = match["attrs"]
    values = {}
    kept = []
    position = 0
    for attr in _ATTR.finditer(attrs):
        name = (attr["name"] or "").lower()
        if name:
            values.setdefault(name, _unquote(attr["value"] or ""))
        if name in ("target", "rel"):
            kept.append(attrs[position:attr.start()])
            position = attr.end()
    kept.append(attrs[position:])

    href = values.get("href", values.get("xlink:href"))
    if href is None or not _opens_new_tab(href, same_tab):
        return match[0]

    # noopener stops the opened page from controlling this one.
    rel = values.get("rel", "").split()
    if not {"noopener", "opener"} & {token.lower() for token in rel}:
        rel.append("noopener")
    rel = " ".join(rel).replace('"', "&quot;")
    return f'<{match["tag"]} target="_blank" rel="{rel}"{"".join(kept)}>'


def _unquote(value):
    return value[1:-1] if value[:1] in ("'", '"') else value
