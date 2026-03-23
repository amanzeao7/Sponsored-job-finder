"""Scraper module for downloading and parsing UK sponsor data."""

import httpx
from bs4 import BeautifulSoup
from openpyxl import load_workbook
from typing import List, Dict, Any, Optional
import io
import csv
import re


GOV_UK_BASE_URL = "https://www.gov.uk"
SPONSOR_LIST_URL = "https://www.gov.uk/government/publications/register-of-licensed-sponsors-workers"


def fetch_download_url(timeout: int = 30) -> str:
    """
    Fetch the actual download URL for the sponsor list from the gov.uk page.
    Returns the URL to the CSV or Excel file.
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; uk-sponsor-scraper/1.0)"
    }

    with httpx.Client(timeout=timeout, follow_redirects=True) as client:
        response = client.get(SPONSOR_LIST_URL, headers=headers)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "lxml")

        # Look for CSV or Excel download links
        for link in soup.find_all("a", href=True):
            href = link["href"]
            # Look for the workers sponsor list file
            if any(ext in href.lower() for ext in [".csv", ".xlsx", ".xls", ".ods"]):
                if "worker" in href.lower() or "sponsor" in href.lower():
                    if href.startswith("/"):
                        return GOV_UK_BASE_URL + href
                    return href

        # Fallback: look for any attachment links
        attachments = soup.select(".gem-c-attachment__link, .attachment-link, a[href*='assets.publishing.service.gov.uk']")
        for attachment in attachments:
            href = attachment.get("href", "")
            if any(ext in href.lower() for ext in [".csv", ".xlsx", ".xls", ".ods"]):
                if href.startswith("/"):
                    return GOV_UK_BASE_URL + href
                return href

        raise ValueError("Could not find sponsor list download URL on the page")


def download_file(url: str, timeout: int = 60) -> bytes:
    """Download a file from the given URL."""
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; uk-sponsor-scraper/1.0)"
    }

    with httpx.Client(timeout=timeout, follow_redirects=True) as client:
        response = client.get(url, headers=headers)
        response.raise_for_status()
        return response.content


def parse_csv(content: bytes) -> List[Dict[str, Any]]:
    """Parse CSV content into a list of dictionaries."""
    # Try different encodings
    for encoding in ["utf-8", "latin-1", "cp1252"]:
        try:
            text = content.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        text = content.decode("utf-8", errors="replace")

    reader = csv.DictReader(io.StringIO(text))
    return list(reader)


def parse_excel(content: bytes) -> List[Dict[str, Any]]:
    """Parse Excel content into a list of dictionaries."""
    workbook = load_workbook(filename=io.BytesIO(content), read_only=True, data_only=True)
    sheet = workbook.active

    rows = list(sheet.iter_rows(values_only=True))
    if not rows:
        return []

    # First row is headers
    headers = [str(h).strip() if h else f"column_{i}" for i, h in enumerate(rows[0])]

    data = []
    for row in rows[1:]:
        if all(cell is None or str(cell).strip() == "" for cell in row):
            continue
        record = {headers[i]: str(cell).strip() if cell else "" for i, cell in enumerate(row) if i < len(headers)}
        data.append(record)

    return data


def parse_sponsor_data(content: bytes, file_url: str) -> List[Dict[str, Any]]:
    """Parse sponsor data from CSV or Excel content."""
    if file_url.lower().endswith(".csv"):
        return parse_csv(content)
    elif file_url.lower().endswith((".xlsx", ".xls")):
        return parse_excel(content)
    else:
        # Try Excel first, then CSV
        try:
            return parse_excel(content)
        except Exception:
            return parse_csv(content)


def normalize_sponsor_record(record: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalize a sponsor record to a standard format.
    The gov.uk data has varying column names.
    """
    # Common column name variations
    name_keys = ["Organisation Name", "organisation_name", "Name", "Sponsor Name", "Company Name"]
    town_keys = ["Town/City", "Town / City", "town_city", "Town", "City"]
    county_keys = ["County", "county", "Region"]
    type_keys = ["Type & Rating", "Type and Rating", "type_rating", "Rating", "Type"]
    route_keys = ["Route", "route", "Visa Route", "Tier"]

    def find_value(keys: List[str]) -> str:
        for key in keys:
            if key in record and record[key]:
                return str(record[key]).strip()
            # Case-insensitive search
            for k, v in record.items():
                if k.lower() == key.lower() and v:
                    return str(v).strip()
        return ""

    return {
        "organisation_name": find_value(name_keys),
        "town_city": find_value(town_keys),
        "county": find_value(county_keys),
        "type_rating": find_value(type_keys),
        "route": find_value(route_keys)
    }


def scrape_sponsors(timeout: int = 60, file_url: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Main scraping function. Downloads and parses the sponsor list.
    Returns normalized sponsor records.
    """
    if not file_url:
        file_url = fetch_download_url(timeout)

    content = download_file(file_url, timeout)
    raw_data = parse_sponsor_data(content, file_url)

    return [normalize_sponsor_record(record) for record in raw_data]
