"""HTML to sections: strips boilerplate and tracks the nearest heading."""
from dataclasses import dataclass
from html.parser import HTMLParser

from app.ingestion.clean import clean_text

_SKIP = {"script", "style", "nav", "footer", "header", "noscript"}
_HEADINGS = {"h1", "h2", "h3", "h4"}
_BLOCK = {"p", "li", "pre", "div", "br", "tr", "section", "article"}


@dataclass
class Section:
    title: str
    text: str


class _Collector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.sections: list[Section] = []
        self._title = ""
        self._buf: list[str] = []
        self._skip_depth = 0
        self._in_heading = False
        self._heading_buf: list[str] = []

    def _flush(self) -> None:
        text = clean_text("".join(self._buf))
        if text:
            self.sections.append(Section(self._title, text))
        self._buf = []

    def handle_starttag(self, tag, attrs):
        if tag in _SKIP:
            self._skip_depth += 1
        elif tag in _HEADINGS and not self._skip_depth:
            self._flush()
            self._in_heading, self._heading_buf = True, []
        elif tag in _BLOCK and not self._skip_depth:
            self._buf.append("\n")

    def handle_endtag(self, tag):
        if tag in _SKIP and self._skip_depth:
            self._skip_depth -= 1
        elif tag in _HEADINGS and self._in_heading:
            self._title = " ".join("".join(self._heading_buf).split())
            self._in_heading = False
        elif tag in _BLOCK and not self._skip_depth:
            self._buf.append("\n")

    def handle_data(self, data):
        if self._skip_depth:
            return
        (self._heading_buf if self._in_heading else self._buf).append(data)


def parse_html(html: str) -> list[Section]:
    """Return one Section per heading, each with its body text."""
    collector = _Collector()
    collector.feed(html)
    collector.close()
    collector._flush()
    return collector.sections
