#!/usr/bin/env python3
"""Fetch SchemaStore catalog schemas with an on-disk cache.

Usage: fetch.py pilot   (stratified n=200, seed 9901)
       fetch.py census  (every catalog entry; reuses pilot cache)
Records land in data/records.jsonl (one JSON object per catalog entry
attempted); raw bodies in data/schemas/<index>.bin.
"""
import concurrent.futures
import hashlib
import json
import random
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
UA = "schema-dialect-audit/0.1 (research census; polite, cached)"
LOCAL_HOST = "www.schemastore.org"


def fetch_one(entry):
    idx, schema = entry
    url = schema["url"]
    cache = ROOT / "data" / "schemas" / f"{idx}.bin"
    meta_path = ROOT / "data" / "schemas" / f"{idx}.meta.json"
    if cache.exists() and meta_path.exists():
        return json.loads(meta_path.read_text())
    record = {
        "index": idx, "name": schema["name"], "url": url,
        "host": urlparse(url).netloc,
        "local": urlparse(url).netloc == LOCAL_HOST,
        "versions": sorted((schema.get("versions") or {}).keys()),
    }
    last_error = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read()
                record["status"] = resp.status
                record["final_url"] = resp.geturl()
                record["content_type"] = resp.headers.get("Content-Type")
            record["bytes"] = len(raw)
            record["sha256"] = hashlib.sha256(raw).hexdigest()
            cache.write_bytes(raw)
            break
        except urllib.error.HTTPError as exc:
            record["status"] = exc.code
            last_error = f"HTTP {exc.code}"
            if exc.code == 429 and attempt < 2:
                time.sleep(30)
                continue
            break
        except Exception as exc:  # DNS, TLS, timeout, redirect loop...
            last_error = f"{type(exc).__name__}: {exc}"[:200]
            if attempt < 2:
                time.sleep(5)
                continue
    if "sha256" not in record:
        record["fetch_error"] = last_error or "unknown"
    meta_path.write_text(json.dumps(record))
    return record


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "pilot"
    catalog = json.loads((ROOT / "data" / "catalog.json").read_text())
    schemas = catalog["schemas"]
    (ROOT / "data" / "schemas").mkdir(parents=True, exist_ok=True)
    if mode == "pilot":
        rng = random.Random(9901)
        local = [i for i, s in enumerate(schemas)
                 if urlparse(s["url"]).netloc == LOCAL_HOST]
        external = [i for i, s in enumerate(schemas)
                    if urlparse(s["url"]).netloc != LOCAL_HOST]
        chosen = sorted(rng.sample(local, 100) + rng.sample(external, 100))
        (ROOT / "data" / "pilot_indices.json").write_text(
            json.dumps({"seed": 9901, "indices": chosen}))
    else:
        chosen = list(range(len(schemas)))
    entries = [(i, schemas[i]) for i in chosen]
    records = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        for record in pool.map(fetch_one, entries):
            records.append(record)
    records.sort(key=lambda r: r["index"])
    out = ROOT / "data" / f"records_{mode}.jsonl"
    out.write_text("".join(json.dumps(r) + "\n" for r in records))
    errors = sum(1 for r in records if "fetch_error" in r)
    print(f"{mode}: {len(records)} entries, {errors} fetch errors -> {out}")


if __name__ == "__main__":
    main()
