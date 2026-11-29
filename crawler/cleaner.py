from bs4 import BeautifulSoup

# Keep article content, tables and code blocks. Remove page chrome and non-content.
REMOVE_SELECTORS = [
    "script",
    "style",
    "noscript",
    "iframe",
    "svg",
    "nav",
    "footer",
    "header",
    "aside",
    ".sidebar",
    ".navbar",
    ".pagination",
    ".theme-doc-toc-mobile",
    ".theme-doc-breadcrumbs",
    ".feedback",
]


def clean_soup(soup: BeautifulSoup) -> BeautifulSoup:
    for selector in REMOVE_SELECTORS:
        for element in soup.select(selector):
            element.decompose()
    return soup


def normalize_text(text: str) -> str:
    lines = [line.strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line)
