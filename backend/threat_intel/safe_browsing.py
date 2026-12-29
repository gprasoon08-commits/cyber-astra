"""Optional non-commercial Google Safe Browsing v5 URL search."""
import re

import httpx

from .schemas import Finding, Status

NAME = "Google Safe Browsing"
CATEGORIES = {"MALWARE", "SOCIAL_ENGINEERING", "UNWANTED_SOFTWARE",
              "POTENTIALLY_HARMFUL_APPLICATION", "TRICK_TO_BILL"}


def request(url, key):
    return httpx.Request("GET", "https://safebrowsing.googleapis.com/v5/urls:search",
                         params={"urls": url}, headers={"X-Goog-Api-Key": key})


def parse(data):
    duration = data["cacheDuration"]
    if not re.fullmatch(r"\d{1,10}(?:\.\d{1,9})?s", duration):
        raise ValueError()
    matches = data.get("threats", [])
    if not isinstance(matches, list):
        raise ValueError()
    categories = set()
    for match in matches:
        threats = match["threatTypes"]
        if not isinstance(threats, list) or not threats:
            raise ValueError()
        for name in threats:
            categories.add(name if name in CATEGORIES else "OTHER")
    return Finding(provider=NAME, categories=sorted(categories),
                   status=Status.MALICIOUS if categories else Status.NONE), float(duration[:-1])
