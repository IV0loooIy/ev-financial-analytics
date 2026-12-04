"""Cache original SEC responses and independently verified SHA-256 metadata."""
import argparse
import hashlib
import json
import os
import re
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .config import COMPANIES, DATA, ROOT


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sec_url(ticker):
    return f"https://data.sec.gov/api/xbrl/companyfacts/CIK{COMPANIES[ticker][2]}.json"


def validate_payload(path, ticker):
    with path.open() as stream:
        raw = json.load(stream)
    if int(raw["cik"]) != int(COMPANIES[ticker][2]) or not raw["facts"].get("us-gaap"):
        raise ValueError(f"{ticker}: CIK or US GAAP taxonomy mismatch")
    return raw


def read_cache(ticker, raw_dir):
    path = raw_dir / f"{ticker}.json"
    meta = json.loads(path.with_suffix(".meta.json").read_text())
    if meta["sha256"] != sha(path) or meta["url"] != sec_url(ticker):
        raise ValueError(f"{ticker}: cache hash or URL mismatch")
    return validate_payload(path, ticker)


def user_agent():
    if "SEC_USER_AGENT" in os.environ:
        return os.environ["SEC_USER_AGENT"]
    env = ROOT / ".env"
    for line in env.read_text().splitlines() if env.exists() else []:
        if line.startswith("SEC_USER_AGENT="):
            return line.partition("=")[2].strip().strip('"').strip("'")
    return ""


def acquire(ticker, raw_dir, refresh=False, import_dir=None):
    path = raw_dir / f"{ticker}.json"
    if path.exists() and not refresh and not import_dir:
        read_cache(ticker, raw_dir)
        return "cached"
    tmp = path.with_suffix(".part")
    url = sec_url(ticker)
    try:
        if import_dir:
            shutil.copyfile(import_dir / f"CIK{COMPANIES[ticker][2]}.json", tmp)
        else:
            identity = user_agent()
            if not re.search(r"[^\s@]+@[^\s@]+\.[^\s@]+", identity):
                raise ValueError("SEC_USER_AGENT missing a configured contact email; network request skipped")
            for attempt in range(3):
                time.sleep(1 + attempt * 2)
                try:
                    with urlopen(Request(url, headers={"User-Agent": identity}), timeout=35) as response:
                        with tmp.open("wb") as stream:
                            shutil.copyfileobj(response, stream)
                    break
                except HTTPError as exc:
                    if exc.code in (403, 429) or exc.code < 500 or attempt == 2:
                        raise
                except (TimeoutError, URLError):
                    if attempt == 2:
                        raise
        validate_payload(tmp, ticker)
        metadata = dict(url=url, captured_utc=utc_now(), sha256=sha(tmp),
                        acquisition="local import" if import_dir else "SEC download")
        meta_tmp = path.with_suffix(".meta.tmp")
        meta_tmp.write_text(json.dumps(metadata, indent=2))
        tmp.replace(path)
        meta_tmp.replace(path.with_suffix(".meta.json"))
        return metadata["acquisition"]
    finally:
        tmp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ticker", choices=COMPANIES)
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--import-dir", type=Path)
    args = parser.parse_args()
    raw_dir = DATA / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    failed = False
    for ticker in ([args.ticker] if args.ticker else COMPANIES):
        started = time.perf_counter()
        try:
            status = acquire(ticker, raw_dir, args.refresh, args.import_dir)
        except (ValueError, KeyError, OSError, RuntimeError) as exc:
            status = str(exc)
            failed = True
        entry = dict(time=utc_now(), ticker=ticker, url=sec_url(ticker), status=status,
                     seconds=round(time.perf_counter() - started, 4))
        with (raw_dir / "fetch-log.jsonl").open("a") as log:
            log.write(json.dumps(entry) + "\n")
        print(ticker, status)
        if "HTTP Error 403" in status or "HTTP Error 429" in status:
            break
    raise SystemExit(int(failed))


if __name__ == "__main__":
    main()
