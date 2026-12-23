"""Portfolio page checks (static, rule-based). No model and no score.

The checks read the HTML of the submitted page. They do not render it, run scripts or fetch
external stylesheets, scripts or images, so each result says what the check could see. The
contact check records which channels exist (email link, form, and so on), never the address.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urljoin, urlsplit, urlunsplit

PROJECT_WORDS = re.compile(r"project|case stud|portfolio|work", re.IGNORECASE)
CONTACT_WORDS = re.compile(r"contact|hire|get in touch|email", re.IGNORECASE)
SOCIAL_HOSTS = ("linkedin.com", "github.com", "gitlab.com", "x.com", "twitter.com", "behance.net")
PROJECT_MARK = re.compile(r"project", re.IGNORECASE)
SKIP_WORDS = re.compile(r"skip", re.IGNORECASE)
MAX_INTERNAL_LINKS = 15
MIN_PROJECT_WORDS = 25
PROJECT_BLOCK_TAGS = frozenset({"section", "article", "div", "li"})
VOID_TAGS = frozenset(
    {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "source",
        "track",
        "wbr",
    }
)
NON_LABELLED_INPUTS = frozenset({"hidden", "submit", "button", "image", "reset"})

RECOMMENDATIONS: dict[str, tuple[str, str]] = {
    "landmarks": ("medium", "Wrap the main content in a <main> element and the menu in a <nav>."),
    "headings": (
        "high",
        "Use one h1 for the page title, then h2 and h3 in order. Do not skip levels.",
    ),
    "navigation": (
        "medium",
        "Add links in the menu to your main sections, such as Projects and Contact.",
    ),
    "nav_sections": (
        "medium",
        "Name a menu link for your projects and one for contact so visitors can find them.",
    ),
    "project_presentation": (
        "high",
        "Show at least two projects. Give each one a heading and a short description.",
    ),
    "project_descriptions": (
        "medium",
        "For each project, write 2 to 4 sentences: what it does, your role, the stack, and one "
        "result you can verify. Replace any placeholder with a real result.",
    ),
    "project_links": (
        "medium",
        "Link each project to a live demo or its source repository, so a reviewer can check it.",
    ),
    "contact": (
        "high",
        "Add a visible contact route: an email link, a contact form or a profile link.",
    ),
    "image_alt": (
        "high",
        'Add alt text to every meaningful image. Use alt="" only for decorative images.',
    ),
    "html_lang": ("high", 'Set the page language on the html element, for example lang="en".'),
    "link_text": (
        "medium",
        "Give every link words that say where it goes. Avoid bare icons without a label.",
    ),
    "form_labels": ("medium", "Give each form field a visible label linked by its id."),
    "viewport": (
        "high",
        'Add <meta name="viewport" content="width=device-width, initial-scale=1"> to the head.',
    ),
    "title": ("medium", "Write a page title of 10 to 60 characters that names you and your role."),
    "meta_description": (
        "medium",
        "Write a meta description of 50 to 160 characters that says what the portfolio shows.",
    ),
    "canonical": (
        "low",
        "Add a canonical link so search engines know the main address of the page.",
    ),
    "open_graph": (
        "low",
        "Add og:title, og:description and og:image so shared links show a clear preview.",
    ),
    "charset": ("low", 'Declare the character set with <meta charset="utf-8">.'),
    "indexing": (
        "high",
        "Remove the noindex directive if the portfolio should appear in search results.",
    ),
    "https": ("high", "Serve the portfolio over https."),
    "sitemap": ("low", "Publish a sitemap.xml so search engines can find every project page."),
    "internal_links": (
        "high",
        "Fix or remove the links that return an error. Check the list in the report.",
    ),
    "responsive_css": (
        "medium",
        "Check the layout at phone width. Keep media queries in the CSS that the page loads.",
    ),
}


@dataclass
class _Anchor:
    href: str
    text: str = ""
    has_image_alt: bool = False
    aria: bool = False
    in_nav: bool = False


@dataclass
class _Project:
    words: int = 0
    headings: int = 0
    links: list[str] = field(default_factory=list)
    wrapper: bool = False  # True when it holds other project sections, such as a "projects" list


class _PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.meta: dict[str, str] = {}
        self.viewport = ""
        self.charset_declared = False
        self.noindex = False
        self.html_lang = ""
        self.canonical = ""
        self.headings: list[int] = []
        self.anchors: list[_Anchor] = []
        self.images_without_alt = 0
        self.images = 0
        self.inputs: list[tuple[str, str, str]] = []
        self.label_for: set[str] = set()
        self.forms = 0
        self.has_main = False
        self.has_nav = False
        self.inline_media = False
        self.projects: list[_Project] = []
        self._open: list[tuple[str, int | None]] = []
        self._nav_depth = 0
        self._anchor: _Anchor | None = None
        self._in_title = False
        self._heading_level: int | None = None
        self._in_style = False
        self._in_script = False
        self._label_depth = 0

    def _project_block(self) -> _Project | None:
        for _, index in reversed(self._open):
            if index is not None:
                return self.projects[index]
        return None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {name: (value or "") for name, value in attrs}
        if tag == "html":
            self.html_lang = values.get("lang", "").strip()
        elif tag == "title":
            self._in_title = True
        elif tag == "meta":
            self._meta(values)
        elif tag == "link" and "canonical" in values.get("rel", "").lower():
            self.canonical = values.get("href", "")
        elif tag == "main":
            self.has_main = True
        elif tag == "nav":
            self.has_nav = True
            self._nav_depth += 1
        elif tag == "form":
            self.forms += 1
        elif tag == "style":
            self._in_style = True
        elif tag == "script":
            self._in_script = True
        elif tag == "label":
            self._label_depth += 1
            if values.get("for"):
                self.label_for.add(values["for"])
        elif tag == "img":
            self.images += 1
            if "alt" not in values:
                self.images_without_alt += 1
            if self._anchor is not None and values.get("alt", "").strip():
                self._anchor.has_image_alt = True
        elif tag == "input":
            wrapped = self._label_depth > 0
            hint = "wrapped" if wrapped else _label_hint(values)
            self.inputs.append((values.get("type", "text").lower(), values.get("id", ""), hint))
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._heading_level = int(tag[1])
            self.headings.append(self._heading_level)
        elif tag == "a":
            href = values.get("href", "")
            anchor = _Anchor(href=href, aria=bool(values.get("aria-label") or values.get("title")))
            anchor.in_nav = self._nav_depth > 0
            self._anchor = anchor
            self.anchors.append(anchor)
            block = self._project_block()
            if block is not None and href:
                block.links.append(href)

        if tag in VOID_TAGS:
            return
        classes = f"{values.get('id', '')} {values.get('class', '')}"
        if tag in PROJECT_BLOCK_TAGS and PROJECT_MARK.search(classes):
            outer = self._project_block()
            if outer is not None:
                outer.wrapper = True
            self._open.append((tag, len(self.projects)))
            self.projects.append(_Project())
        else:
            self._open.append((tag, None))

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False
        elif tag == "style":
            self._in_style = False
        elif tag == "script":
            self._in_script = False
        elif tag == "label" and self._label_depth > 0:
            self._label_depth -= 1
        elif tag == "nav" and self._nav_depth > 0:
            self._nav_depth -= 1
        elif tag == "a":
            self._anchor = None
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._heading_level = None
        if tag in VOID_TAGS:
            return
        for position in range(len(self._open) - 1, -1, -1):
            if self._open[position][0] == tag:
                del self._open[position:]
                break

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag not in VOID_TAGS:
            self.handle_endtag(tag)

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title += data
        if self._in_style:
            if "@media" in data:
                self.inline_media = True
            return
        if self._in_script:
            return
        if self._anchor is not None:
            self._anchor.text += data
        block = self._project_block()
        if block is not None:
            block.words += len(data.split())
            if self._heading_level is not None:
                block.headings += 1

    def _meta(self, values: dict[str, str]) -> None:
        if "charset" in values:
            self.charset_declared = True
        name = (values.get("name") or values.get("property") or "").lower()
        content = values.get("content", "")
        if name == "viewport":
            self.viewport = content
        if name == "robots" and "noindex" in content.lower():
            self.noindex = True
        if name:
            self.meta[name] = content


def _label_hint(values: dict[str, str]) -> str:
    if values.get("aria-label") or values.get("aria-labelledby"):
        return "aria"
    return ""


def parse_page(html: str) -> _PageParser:
    parser = _PageParser()
    parser.feed(html)
    parser.close()
    return parser


def internal_links(parser: _PageParser, page_url: str) -> tuple[list[str], int]:
    """Same-host links, without fragments. Returns (links to check, number of external links)."""
    base = urlsplit(page_url)
    seen: list[str] = []
    external = 0
    for anchor in parser.anchors:
        href = anchor.href.strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        absolute = urljoin(page_url, href)
        parts = urlsplit(absolute)
        if parts.scheme not in ("http", "https"):
            continue
        if parts.netloc.lower() != base.netloc.lower():
            external += 1
            continue
        clean = urlunsplit((parts.scheme, parts.netloc, parts.path or "/", parts.query, ""))
        if clean not in seen:
            seen.append(clean)
    return seen[:MAX_INTERNAL_LINKS], external


def _contact_channels(parser: _PageParser) -> list[str]:
    channels: list[str] = []
    for anchor in parser.anchors:
        href = anchor.href.lower()
        if href.startswith("mailto:") and "email link" not in channels:
            channels.append("email link")
        elif href.startswith("tel:") and "phone link" not in channels:
            channels.append("phone link")
        elif any(host in href for host in SOCIAL_HOSTS) and "profile link" not in channels:
            channels.append("profile link")
        elif CONTACT_WORDS.search(anchor.text) and "contact link" not in channels:
            channels.append("contact link")
    if parser.forms and "contact form" not in channels:
        channels.append("contact form")
    return channels


def _check(check_id: str, category: str, status: str, title: str, detail: str) -> dict[str, str]:
    return {
        "id": check_id,
        "category": category,
        "status": status,
        "title": title,
        "detail": detail,
    }


def analyse_page(
    html: str,
    *,
    final_url: str,
    charset_in_header: bool,
    robots_found: bool,
    sitemap_found: bool,
    link_statuses: dict[str, int | str],
    links_not_checked: int,
    external_links: int,
) -> dict[str, Any]:
    parser = parse_page(html)
    checks: list[dict[str, str]] = []
    add = checks.append

    missing = [name for name, ok in (("main", parser.has_main), ("nav", parser.has_nav)) if not ok]
    add(
        _check(
            "landmarks",
            "structure",
            "pass" if not missing else "warn",
            "Page landmarks",
            "Main and navigation landmarks found."
            if not missing
            else "Missing: " + ", ".join(missing) + ".",
        )
    )

    h1_count = parser.headings.count(1)
    skips = [
        later
        for earlier, later in zip(parser.headings, parser.headings[1:], strict=False)
        if later > earlier + 1
    ]
    if h1_count == 0:
        heading_status, heading_detail = "fail", "No h1 heading found."
    elif h1_count > 1:
        heading_status, heading_detail = "warn", f"{h1_count} h1 headings found; use one."
    else:
        heading_status, heading_detail = "pass", "One h1 heading."
    if skips and heading_status == "pass":
        heading_status, heading_detail = "warn", "A heading level is skipped."
    add(_check("headings", "structure", heading_status, "Heading structure", heading_detail))

    nav_links = [a for a in parser.anchors if a.in_nav and a.href]
    nav_count = len(nav_links)
    nav_status = "pass" if nav_count >= 3 else "warn" if nav_count else "fail"
    add(
        _check(
            "navigation",
            "structure",
            nav_status,
            "Navigation links",
            f"{nav_count} links in the menu.",
        )
    )
    nav_text = " ".join(a.text for a in nav_links)
    sections_ok = bool(PROJECT_WORDS.search(nav_text)) and bool(CONTACT_WORDS.search(nav_text))
    add(
        _check(
            "nav_sections",
            "structure",
            "pass" if sections_ok else "warn",
            "Menu covers projects and contact",
            "The menu names both projects and contact."
            if sections_ok
            else "The menu does not name both projects and contact.",
        )
    )

    sections = [p for p in parser.projects if not p.wrapper]
    parser.projects = sections
    project_count = len(sections)
    if project_count >= 2:
        project_status = "pass"
    elif project_count == 1:
        project_status = "warn"
    else:
        project_status = "fail"
    add(
        _check(
            "project_presentation",
            "projects",
            project_status,
            "Project sections",
            f"{project_count} project section(s) found. Sections are detected by a class or id "
            "that contains the word project.",
        )
    )
    if project_count:
        short = [p for p in parser.projects if p.words < MIN_PROJECT_WORDS]
        described = project_count - len(short)
        add(
            _check(
                "project_descriptions",
                "projects",
                "pass" if not short else "warn",
                "Project descriptions",
                f"{described} of {project_count} project sections have at least "
                f"{MIN_PROJECT_WORDS} words.",
            )
        )
        linked = sum(1 for p in parser.projects if p.links)
        add(
            _check(
                "project_links",
                "projects",
                "pass" if linked * 2 >= project_count else "warn",
                "Project links",
                f"{linked} of {project_count} project sections link to a demo or source.",
            )
        )

    channels = _contact_channels(parser)
    add(
        _check(
            "contact",
            "contact",
            "pass" if channels else "fail",
            "Contact information",
            ("Found: " + ", ".join(channels) + ".") if channels else "No contact route found.",
        )
    )

    unlabelled_images = parser.images_without_alt
    add(
        _check(
            "image_alt",
            "accessibility",
            "pass" if unlabelled_images == 0 else "fail",
            "Image alt text",
            f"{unlabelled_images} of {parser.images} images have no alt attribute."
            if parser.images
            else "No images found.",
        )
    )
    add(
        _check(
            "html_lang",
            "accessibility",
            "pass" if parser.html_lang else "fail",
            "Page language",
            f"Language set to {parser.html_lang}." if parser.html_lang else "No lang attribute.",
        )
    )
    empty_links = sum(
        1 for a in parser.anchors if not a.text.strip() and not a.has_image_alt and not a.aria
    )
    add(
        _check(
            "link_text",
            "accessibility",
            "pass" if empty_links == 0 else "warn",
            "Link text",
            f"{empty_links} link(s) have no text or label."
            if empty_links
            else "All links have text.",
        )
    )
    unlabelled_fields = 0
    for input_type, field_id, hint in parser.inputs:
        if input_type in NON_LABELLED_INPUTS:
            continue
        if hint in ("aria", "wrapped") or (field_id and field_id in parser.label_for):
            continue
        unlabelled_fields += 1
    add(
        _check(
            "form_labels",
            "accessibility",
            "pass" if unlabelled_fields == 0 else "warn",
            "Form field labels",
            f"{unlabelled_fields} form field(s) have no label."
            if unlabelled_fields
            else "Form fields have labels, or there are none.",
        )
    )
    has_skip = any(a.href.startswith("#") and SKIP_WORDS.search(a.text) for a in parser.anchors)
    add(
        _check(
            "skip_link",
            "accessibility",
            "pass" if has_skip else "info",
            "Skip link",
            "A skip link was found." if has_skip else "No skip-to-content link was found.",
        )
    )

    viewport = parser.viewport.lower()
    if "width=device-width" in viewport:
        viewport_status, viewport_detail = "pass", "Viewport set to the device width."
    elif viewport:
        viewport_status, viewport_detail = "warn", "Viewport is set but not to the device width."
    else:
        viewport_status, viewport_detail = "fail", "No viewport meta tag."
    add(_check("viewport", "mobile", viewport_status, "Mobile viewport", viewport_detail))
    add(
        _check(
            "responsive_css",
            "mobile",
            "pass" if parser.inline_media else "info",
            "Responsive layout rules",
            "Media queries found in inline CSS."
            if parser.inline_media
            else "External stylesheets are not read, so media queries cannot be confirmed here.",
        )
    )

    title_len = len(parser.title.strip())
    if title_len == 0:
        title_status, title_detail = "fail", "No page title."
    elif 10 <= title_len <= 60:
        title_status, title_detail = "pass", f"{title_len} characters."
    else:
        title_status, title_detail = "warn", f"{title_len} characters; aim for 10 to 60."
    add(_check("title", "metadata", title_status, "Page title", title_detail))

    description = parser.meta.get("description", "").strip()
    desc_len = len(description)
    if desc_len == 0:
        desc_status, desc_detail = "fail", "No meta description."
    elif 50 <= desc_len <= 160:
        desc_status, desc_detail = "pass", f"{desc_len} characters."
    else:
        desc_status, desc_detail = "warn", f"{desc_len} characters; aim for 50 to 160."
    add(_check("meta_description", "metadata", desc_status, "Meta description", desc_detail))
    add(
        _check(
            "canonical",
            "metadata",
            "pass" if parser.canonical else "warn",
            "Canonical link",
            "Canonical link set." if parser.canonical else "No canonical link.",
        )
    )
    og_found = sum(1 for key in ("og:title", "og:description", "og:image") if parser.meta.get(key))
    add(
        _check(
            "open_graph",
            "metadata",
            "pass" if og_found == 3 else "warn",
            "Social preview tags",
            f"{og_found} of 3 Open Graph tags (title, description, image).",
        )
    )
    add(
        _check(
            "charset",
            "metadata",
            "pass" if (parser.charset_declared or charset_in_header) else "warn",
            "Character set",
            "Character set declared."
            if (parser.charset_declared or charset_in_header)
            else "No character set declared.",
        )
    )
    add(
        _check(
            "indexing",
            "technical_seo",
            "fail" if parser.noindex else "pass",
            "Search indexing",
            "The page asks search engines not to index it."
            if parser.noindex
            else "Indexing is allowed.",
        )
    )

    is_https = urlsplit(final_url).scheme == "https"
    add(
        _check(
            "https",
            "technical_seo",
            "pass" if is_https else "fail",
            "HTTPS",
            "Served over https." if is_https else "Served over plain http.",
        )
    )
    add(
        _check(
            "robots_txt",
            "technical_seo",
            "pass" if robots_found else "info",
            "robots.txt",
            "robots.txt read." if robots_found else "robots.txt was not available to read.",
        )
    )
    add(
        _check(
            "sitemap",
            "technical_seo",
            "pass" if sitemap_found else "warn",
            "Sitemap",
            "sitemap.xml found." if sitemap_found else "No sitemap.xml found.",
        )
    )

    broken = {
        url: code for url, code in link_statuses.items() if not isinstance(code, int) or code >= 400
    }
    checked = len(link_statuses)
    if checked == 0:
        links_status = "info"
        links_detail = (
            f"{links_not_checked} same-site link(s) were found but not checked (time or robots)."
            if links_not_checked
            else "No same-site links were found to check."
        )
    elif broken:
        links_status = "fail"
        links_detail = f"{len(broken)} of {checked} same-site links did not load."
    else:
        links_status, links_detail = "pass", f"All {checked} same-site links loaded."
    if links_not_checked:
        links_detail += f" {links_not_checked} more were not checked (limit or time)."
    add(_check("internal_links", "links", links_status, "Same-site links", links_detail))
    add(
        _check(
            "external_links",
            "links",
            "info",
            "External links",
            f"{external_links} external link(s) were listed but not checked.",
        )
    )

    recommendations = [
        {
            "check": item["id"],
            "priority": RECOMMENDATIONS[item["id"]][0],
            "action": RECOMMENDATIONS[item["id"]][1],
        }
        for item in checks
        if item["status"] in ("fail", "warn") and item["id"] in RECOMMENDATIONS
    ]
    order = {"high": 0, "medium": 1, "low": 2}
    recommendations.sort(key=lambda item: order[item["priority"]])

    summary = {
        status: sum(1 for item in checks if item["status"] == status)
        for status in ("pass", "warn", "fail", "info")
    }
    return {
        "checks": checks,
        "summary": summary,
        "recommendations": recommendations,
        "contact_channels": channels,
        "broken_links": sorted(broken),
        "project_sections": project_count,
    }
