"""Read an existing report. Never submit or rescan an indicator."""
from base64 import urlsafe_b64encode
from datetime import datetime, timezone

import httpx

from .schemas import Counts, Finding, Status

NAME = "VirusTotal"


def request(url, key):
    identifier = urlsafe_b64encode(url.encode()).decode().rstrip("=")
    return httpx.Request("GET", "https://www.virustotal.com/api/v3/urls/" + identifier,
                         headers={"x-apikey": key})


def parse(data):
    item = data["data"]
    if item["type"] != "url":
        raise ValueError()
    attrs = item["attributes"]
    stats = attrs.get("last_analysis_stats")
    counts = Counts.model_validate(stats) if stats is not None else None
    timestamp = attrs.get("last_analysis_date")
    date = None
    if timestamp is not None:
        if type(timestamp) is not int or timestamp < 0:
            raise ValueError()
        date = datetime.fromtimestamp(timestamp, timezone.utc)
    status = Status.UNKNOWN
    if counts:
        if counts.malicious:
            status = Status.MALICIOUS
        elif counts.suspicious:
            status = Status.SUSPICIOUS
        elif counts.harmless or counts.undetected:
            status = Status.NONE
    return Finding(provider=NAME, status=status, counts=counts,
                   report_available=True, analysis_at=date), 180
