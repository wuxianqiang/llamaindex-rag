import re
from typing import Any

from bs4 import BeautifulSoup, Tag

from crawler.cleaner import clean_soup, normalize_text

CONTENT_SELECTORS = [
    "main article",
    "article",
    "main",
    ".theme-doc-markdown",
    ".markdown",
    ".doc-content",
    ".content",
]


def choose_content_root(soup: BeautifulSoup) -> Tag:
    for selector in CONTENT_SELECTORS:
        node = soup.select_one(selector)
        if node and len(node.get_text(" ", strip=True)) > 80:
            return node

    candidates = soup.find_all(["main", "article", "div"])
    if candidates:
        return max(candidates, key=lambda node: len(node.get_text(" ", strip=True)))

    return soup.body or soup


def table_to_dict(table: Tag) -> dict[str, Any]:
    rows: list[list[str]] = []
    for tr in table.find_all("tr"):
        cells = [
            cell.get_text(" ", strip=True)
            for cell in tr.find_all(["th", "td"], recursive=False)
        ]
        if any(cells):
            rows.append(cells)

    if not rows:
        return {"headers": [], "rows": []}

    has_header = bool(table.find("th"))
    headers = rows[0] if has_header else []
    body_rows = rows[1:] if has_header else rows
    return {"headers": headers, "rows": body_rows}


def extract_sections(root: Tag) -> list[dict[str, Any]]:
    sections: list[dict[str, Any]] = []
    current: dict[str, Any] = {
        "heading": "",
        "level": 0,
        "paragraphs": [],
        "tables": [],
        "code_blocks": [],
    }

    def flush() -> None:
        if any(
            [
                current["heading"],
                current["paragraphs"],
                current["tables"],
                current["code_blocks"],
            ]
        ):
            sections.append(
                {
                    "heading": current["heading"],
                    "level": current["level"],
                    "text": "\n".join(current["paragraphs"]).strip(),
                    "tables": current["tables"],
                    "code_blocks": current["code_blocks"],
                }
            )

    # Process elements in document order so code and tables remain near their headings.
    for element in root.find_all(
        ["h1", "h2", "h3", "h4", "p", "pre", "table", "ul", "ol"],
        recursive=True,
    ):
        if element.name in {"h1", "h2", "h3", "h4"}:
            heading_level = int(element.name[1])
            heading_text = element.get_text(" ", strip=True)

            # A deeper heading belongs to the current section's body.
            # A same-level or higher-level heading starts a new section.
            if current["level"] == 0 or heading_level <= current["level"]:
                flush()
                current = {
                    "heading": heading_text,
                    "level": heading_level,
                    "paragraphs": [],
                    "tables": [],
                    "code_blocks": [],
                }
            else:
                current["paragraphs"].append(
                    f"{'#' * heading_level} {heading_text}"
                )
        elif element.name == "p":
            text = element.get_text(" ", strip=True)
            if text:
                current["paragraphs"].append(text)
        elif element.name == "pre":
            code = element.get_text("\n", strip=False).strip()
            if code:
                current["code_blocks"].append(code)
        elif element.name == "table":
            data = table_to_dict(element)
            if data["headers"] or data["rows"]:
                current["tables"].append(data)
        elif element.name in {"ul", "ol"}:
            items = [
                li.get_text(" ", strip=True)
                for li in element.find_all("li", recursive=False)
            ]
            items = [item for item in items if item]
            if items:
                current["paragraphs"].append("\n".join(f"- {item}" for item in items))

    flush()
    return sections


def parse_html(html: str, url: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "lxml")
    soup = clean_soup(soup)
    root = choose_content_root(soup)

    h1 = root.find("h1")
    title = h1.get_text(" ", strip=True) if h1 else (
        soup.title.get_text(" ", strip=True) if soup.title else ""
    )

    sections = extract_sections(root)
    content_parts: list[str] = []

    for section in sections:
        if section["heading"]:
            content_parts.append(
                f"{'#' * max(1, section['level'])} {section['heading']}"
            )
        if section["text"]:
            content_parts.append(section["text"])
        for table in section["tables"]:
            if table["headers"]:
                content_parts.append(" | ".join(table["headers"]))
            content_parts.extend(" | ".join(row) for row in table["rows"])
        for code in section["code_blocks"]:
            content_parts.append(code)

    content = normalize_text("\n\n".join(content_parts))
    full_text = root.get_text("\n", strip=True)

    updated_match = re.search(r"更新时间[：:]\s*([^\n]+)", full_text)
    base_match = re.search(
        r"基础库\s*([0-9]+(?:\.[0-9]+)+)\s*开始支持", full_text
    )
    devtools_match = re.search(
        r"开发者工具\s*([0-9]+(?:\.[0-9]+)+)\s*开始支持", full_text
    )
    signature_match = re.search(r"(canIUse\s*\([^\n]+)", full_text)

    return {
        "title": title.strip(),
        "url": url,
        "updated_at": updated_match.group(1).strip() if updated_match else None,
        "min_base_library_version": base_match.group(1) if base_match else None,
        "min_devtools_version": devtools_match.group(1) if devtools_match else None,
        "api_signature": signature_match.group(1).strip() if signature_match else None,
        "content": content,
        "sections": sections,
    }
