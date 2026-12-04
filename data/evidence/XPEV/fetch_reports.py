"""Download the two original XPeng IR PDFs to the ignored local raw cache."""
import hashlib
import json
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).parent


def main():
    cache = BASE / "raw-cache"
    cache.mkdir(exist_ok=True)
    manifest = cache / "manifest.json"
    records = json.loads(manifest.read_text()) if manifest.exists() else {}
    failures = []
    for excerpt in sorted(BASE.glob("FY*-statement-extract.json")):
        metadata = json.loads(excerpt.read_text())
        target = cache / f"FY{metadata['filing_year']}.pdf"
        previous = records.get(target.name, {})
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() == previous.get("sha256"):
            print(f"{target.name}: verified cached PDF")
            continue
        url = metadata["source_url"]
        started = time.perf_counter()
        try:
            with urllib.request.urlopen(url, timeout=18) as response:
                blob = response.read()
            if not blob.startswith(b"%PDF-"):
                raise ValueError(f"Expected an official PDF from {url}")
        except (urllib.error.URLError, OSError, ValueError) as exc:
            failures.append(dict(source_url=url, attempted_utc=datetime.now(timezone.utc).isoformat(),
                                 error=str(exc), seconds=round(time.perf_counter()-started, 3)))
            print(f"{target.name}: {exc}")
            continue
        temp = target.with_suffix(".partial")
        temp.write_bytes(blob)
        temp.replace(target)
        records[target.name] = dict(
            source_url=url, retrieved_utc=datetime.now(timezone.utc).isoformat(),
            bytes=len(blob), sha256=hashlib.sha256(blob).hexdigest(),
            download_seconds=round(time.perf_counter()-started, 3),
        )
        pending = manifest.with_suffix(".partial")
        pending.write_text(json.dumps(records, indent=2) + "\n")
        pending.replace(manifest)
        print(target.name, records[target.name])
        time.sleep(1)
    if failures:
        with (cache / "errors.jsonl").open("a") as log:
            for item in failures:
                log.write(json.dumps(item) + "\n")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
