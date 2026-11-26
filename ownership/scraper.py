"""Pull every Bellhaven location from the website."""
import re
from pathlib import Path

import requests
from bs4 import BeautifulSoup

import config


def _get(path: str, save_as: str) -> str:
    html = requests.get(config.SITE_BASE + path, timeout=30).text
    target = Path(config.RAW_SITE_DIR) / save_as
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html)
    return html


def _community_slugs(html: str) -> list[str]:
    return re.findall(r'href="/communities/([^"?#]+)"', html)


def find_all_slugs() -> tuple[list[str], dict]:
    """Slugs from every directory page, plus any community linked from the home page."""
    slugs, page = [], 1
    while True:
        html = _get(f"/communities?page={page}", f"communities_page{page}.html")
        slugs += _community_slugs(html)
        if f"/communities?page={page + 1}" not in html:
            break
        page += 1
    directory_count = len(set(slugs))
    home_slugs = _community_slugs(_get("/", "index.html"))
    home_only = [s for s in home_slugs if s not in slugs]
    all_slugs = list(dict.fromkeys(slugs + home_slugs))
    stats = {"directory_pages": page, "in_directory": directory_count, "home_page_only": home_only}
    return all_slugs, stats


def parse_location(slug: str, html: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    fields = {dt.get_text(strip=True): dt.find_next_sibling("dd") for dt in soup.select("dl.detail dt")}
    address_lines = list(fields["Address"].stripped_strings)
    city, state, zip_code = re.match(r"(.+), ([A-Z]{2}) (\d{5})$", address_lines[-1]).groups()
    return {
        "slug": slug,
        "url": f"{config.SITE_BASE}/communities/{slug}",
        "name": soup.select_one("div.wrap h1").get_text(strip=True),
        "street": " ".join(address_lines[:-1]),
        "city": city,
        "state": state,
        "zip": zip_code,
        "care_offerings": [b.get_text(strip=True) for b in fields["Care Offerings"].select(".badge")],
        "administrator": fields["Administrator"].get_text(strip=True) if "Administrator" in fields else "",
        "phone": fields["Phone"].get_text(strip=True) if "Phone" in fields else "",
    }


def scrape() -> tuple[list[dict], dict]:
    slugs, stats = find_all_slugs()
    locations = [parse_location(s, _get(f"/communities/{s}", f"communities/{s}.html")) for s in slugs]
    return locations, stats


def load_saved() -> tuple[list[dict], dict]:
    """Parse the pages saved by the last scrape (used by tests and offline runs)."""
    folder = Path(config.RAW_SITE_DIR) / "communities"
    locations = [parse_location(f.stem, f.read_text()) for f in sorted(folder.glob("*.html"))]
    return locations, {"offline": True}
