"""Retrieve missing original annual reports and record byte-level provenance."""
import json
import time
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from .config import DATA
from .fetch import user_agent,sha,utc_now

def main():
    identity=user_agent()
    if '@' not in identity:
        raise SystemExit('Configure SEC_USER_AGENT first.')
    (DATA/'raw/reports').mkdir(parents=True,exist_ok=True)
    manifest=DATA/'evidence/report-files.json'
    entries=json.loads(manifest.read_text())
    for entry in entries:
        path=DATA.parent/entry['path']
        if path.exists() and sha(path)==entry.get('sha256'):
            continue
        path=(DATA/'raw/reports')/(entry['ticker']+'-'+entry['report_end'][:4]+'.htm')
        time.sleep(1)
        start=time.perf_counter()
        try:
            with urlopen(Request(entry['source_url'],headers={'User-Agent':identity}),timeout=20) as response:
                body=response.read()
            if b'<html' not in body.lower() or len(body)<100000:
                raise ValueError('Unexpected report format')
            path.write_bytes(body)
            entry.update(path=str(path.relative_to(DATA.parent)),status='archived',url=entry['source_url'],sha256=sha(path),downloaded_utc=utc_now(),network_seconds=round(time.perf_counter()-start,4))
            entry.pop('error',None)
        except (OSError,ValueError) as exc:
            entry['sec_error']=str(exc)
            if isinstance(exc,HTTPError) and exc.code in (403,429):
                manifest.write_text(json.dumps(entries,indent=2));break
        manifest.write_text(json.dumps(entries,indent=2))
        print(entry['ticker'],entry['report_end'],entry['status'],flush=True)

if __name__=='__main__':
    main()
