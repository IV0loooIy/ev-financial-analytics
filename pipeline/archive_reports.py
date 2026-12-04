"""Archive issuer-hosted copies of the annual filings used by the input CSVs.

Run from the project root: python -m pipeline.archive_reports
The public manifest fingerprints local files without distributing full reports.
"""

import argparse
import csv
import hashlib
import json
import os
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener

from .config import DATA

LI = "https://ir.lixiang.com/system/files-encrypted/nasdaq_kms/assets/"
NIO = "https://ir.nio.com/static-files/"
XPENG = "https://ir.xiaopeng.com/static-files/"
TESLA = "https://ir.tesla.com/_flysystem/s3/sec/"
HKEX = "https://www1.hkexnews.hk/listedco/listconews/sehk/"
COPIES = {
    ("LI", 2022): LI + "2023/04/21/6-18-44/Li%20Auto%20%2020-F.pdf",
    ("LI", 2025): LI + "2026/04/10/6-28-41/2025%20Annual%20Report.pdf",
    ("NIO", 2022): NIO + "a5408c40-1840-488c-9658-dcf5e21c9665",
    ("NIO", 2023): NIO + "9c90e26e-6c7f-42d0-9ffd-027935cdbc08",
    ("NIO", 2024): NIO + "8b5ddbbe-c59b-4955-b18e-86c5bf8444fa",
    ("NIO", 2025): NIO + "b034c744-1ff2-4aa0-8a6f-46c28cc3d3e5",
    ("TSLA", 2022): TESLA + "000095017023001409/tsla-20221231-gen.pdf",
    ("TSLA", 2025): TESLA + "000162828026003952/tsla-20251231-gen.pdf",
    ("XPEV", 2022): XPENG + "7a939e90-fa41-4dff-9746-56798e8338d4",
    ("XPEV", 2025): XPENG + "36bd2ef0-5b8e-4588-bfec-4ffafa1acf29",
}
# These exchange-published documents include the issuer's announcement and the
# English 20-F attached behind it. The cover, issuer and year were inspected.
EXCHANGE_COPIES = {
    ("LI", 2022): HKEX + "2023/0421/2023042101315.pdf",
    ("LI", 2025): HKEX + "2026/0410/2026041001223.pdf",
    ("NIO", 2022): HKEX + "2023/0428/2023042803969.pdf",
    ("NIO", 2023): HKEX + "2024/0409/2024040900711.pdf",
    ("NIO", 2024): HKEX + "2025/0409/2025040900007.pdf",
    ("NIO", 2025): HKEX + "2026/0410/2026041001269.pdf",
    ("XPEV", 2025): HKEX + "2026/0416/2026041601468.pdf",
}
RAW = DATA / "raw" / "reports"
MANIFEST = DATA / "evidence" / "report-files.json"
LOG = DATA / "evidence" / "archive-log.json"


class IssuerRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        destination = urlsplit(newurl)
        if destination.scheme != "https" or destination.hostname != urlsplit(req.full_url).hostname:
            raise ValueError("Redirect outside the selected issuer HTTPS host")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def replace_json(path, payload):
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as temp:
        json.dump(payload, temp, indent=2)
        temp.write("\n")
    os.replace(temp.name, path)


def inputs():
    reports = {}
    for source in sorted((DATA / "inputs").glob("*.csv")):
        with source.open() as stream:
            for row in csv.DictReader(stream):
                key = row["source_url"]
                reports[key] = {field: row[field] for field in ("ticker", "report_end", "filed", "source_url")}
    return list(reports.values())


def sha256(content):
    return hashlib.sha256(content).hexdigest()


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def download(url, target):
    started = time.perf_counter()
    with build_opener(IssuerRedirects()).open(url, timeout=45) as response:
        content = response.read()
        final_url = response.geturl()
    network_seconds = round(time.perf_counter() - started, 4)
    if not content.startswith(b"%PDF-") or b"%%EOF" not in content[-4096:]:
        raise ValueError("Issuer returned a non-PDF or incomplete PDF")
    with tempfile.NamedTemporaryFile("wb", dir=RAW, delete=False) as temp:
        temp.write(content)
    os.replace(temp.name, target)
    return dict(final_url=final_url, downloaded_utc=utc(), bytes=len(content),
                sha256=sha256(content), network_seconds=network_seconds)


def existing_xpeng_pdf(year, target, url):
    """Reuse the checked source-review cache, including its original timestamp."""
    cache = DATA / "evidence" / "XPEV" / "raw-cache"
    path = cache / f"FY{year}.pdf"
    manifest = cache / "manifest.json"
    if not (path.exists() and manifest.exists()):
        return None
    receipt = json.loads(manifest.read_text()).get(path.name, {})
    content = path.read_bytes()
    if receipt.get("sha256") != sha256(content) or receipt.get("source_url") != url:
        return None
    with tempfile.NamedTemporaryFile("wb", dir=RAW, delete=False) as temp:
        temp.write(content)
    os.replace(temp.name, target)
    return dict(final_url=url, downloaded_utc=receipt["retrieved_utc"],
                bytes=len(content), sha256=receipt["sha256"], cached_copy=True,
                source_download_elapsed_seconds=receipt["download_seconds"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ticker", choices=["LI", "NIO", "TSLA", "XPEV"])
    parser.add_argument("--exchange", action="store_true",
                        help="Use verified HKEX-hosted copies for outstanding reports where available")
    args = parser.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)
    records = {row["source_url"]: row for row in
               (json.loads(MANIFEST.read_text()) if MANIFEST.exists() else [])}
    entries = json.loads(LOG.read_text()) if LOG.exists() else []
    blocked_hosts = set()
    failed = False
    for filing in inputs():
        ticker = filing["ticker"]
        if args.ticker and ticker != args.ticker:
            continue
        year = int(filing["report_end"][:4])
        ir_url = COPIES.get((ticker, year))
        url = EXCHANGE_COPIES.get((ticker, year)) if args.exchange else ir_url
        if args.exchange and url is None:
            continue
        target = RAW / f"{ticker}-{year}.pdf"
        previous = records.get(filing["source_url"], {})
        if target.exists() and previous.get("sha256") == sha256(target.read_bytes()):
            print(target.name, "valid cached PDF")
            continue
        entry = dict(**filing, issuer_url=ir_url, exchange_url=EXCHANGE_COPIES.get((ticker, year)),
                     path=str(target.relative_to(DATA.parent)))
        attempt = dict(at=utc(), ticker=ticker, report_end=filing["report_end"], url=url)
        started = time.perf_counter()
        try:
            if not url:
                raise ValueError("Missing reviewed issuer URL")
            receipt = existing_xpeng_pdf(year, target, ir_url) if ticker == "XPEV" else None
            if receipt is None:
                if urlsplit(url).netloc in blocked_hosts:
                    raise ValueError("Skipped after host returned an access restriction")
                receipt = download(url, target)
            entry.update(receipt)
            entry["status"] = "archived"
            attempt["network_seconds"] = entry.get("network_seconds", 0)
        except (OSError, URLError, ValueError) as exc:
            if isinstance(exc, HTTPError) and exc.code in (403, 429):
                blocked_hosts.add(urlsplit(url).netloc)
            failed = True
            entry.update(status="unavailable", error=str(exc))
            attempt["error"] = str(exc)
        attempt.update(status=entry["status"], elapsed_seconds=round(time.perf_counter()-started, 4))
        entries.append(attempt)
        records[filing["source_url"]] = entry
        replace_json(LOG, entries)
        replace_json(MANIFEST, list(records.values()))
        print(ticker, year, entry["status"], entry.get("error", ""), flush=True)
        time.sleep(1)
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
