"""Fetching documentation pages, honouring robots.txt."""
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

USER_AGENT = "version-aware-docs-assistant/0.1 (research; author: Dhanush)"


def is_allowed(robots_txt: str, url: str, agent: str = USER_AGENT) -> bool:
    """Check a URL against the text of a robots.txt file."""
    parser = RobotFileParser()
    parser.parse(robots_txt.splitlines())
    return parser.can_fetch(agent, url)


async def fetch_text(url: str, *, respect_robots: bool = True) -> str:
    """Fetch one page. Raises PermissionError if robots.txt disallows it.

    Crawl only sources whose licence and terms permit it
    (see docs/data-licensing.md).
    """
    import httpx

    async with httpx.AsyncClient(
        timeout=20, follow_redirects=True, headers={"User-Agent": USER_AGENT}
    ) as client:
        if respect_robots:
            parts = urlparse(url)
            robots = await client.get(f"{parts.scheme}://{parts.netloc}/robots.txt")
            if robots.status_code == 200 and not is_allowed(robots.text, url):
                raise PermissionError(f"robots.txt disallows fetching {url}")
        response = await client.get(url)
        response.raise_for_status()
        return response.text
