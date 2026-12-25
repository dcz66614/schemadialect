#!/usr/bin/env python3
"""Classify census records and write results/summary.json (single source).

Reuses schema_dialect.core.classify_schema — the same code the CLI runs.
Audit results, if present in results/manual_audit.json, are re-embedded
so re-running analyze never drops them.  Pilot statistics are computed
from data/records_pilot.jsonl with the same classifier, never hardcoded.

R2 corrections: external GitHub entries cluster by owner/repo (not one
raw.githubusercontent.com super-cluster); catalog URLs with a JSON
Pointer fragment classify the fragment target (inheriting the container
dialect), with unresolvable fragments as their own class; entries whose
URL points into the SchemaStore repository itself count as local for
governance (SchemaStore CI applies), with URL-host hosting also reported.
"""
import hashlib
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urldefrag, urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from schema_dialect.core import (  # noqa: E402
    classify_schema, normalize_dialect,
    reachable_subschema_pointers, resolve_fragment)


def pct(k, n):
    return round(100.0 * k / n, 2) if n else None


def rate(k, n):
    return {"k": k, "n": n, "pct": pct(k, n)}


def parse_jsonc(text):
    # String-aware // comment stripping (URLs inside strings contain //).
    out, i, in_str, esc = [], 0, False, False
    while i < len(text):
        ch = text[i]
        if in_str:
            out.append(ch)
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            i += 1
        elif ch == '"':
            in_str = True
            out.append(ch)
            i += 1
        elif ch == "/" and text[i + 1:i + 2] == "/":
            while i < len(text) and text[i] != "\n":
                i += 1
        else:
            out.append(ch)
            i += 1
    return json.loads(re.sub(r",(\s*[}\]])", r"\1", "".join(out)))


def governance_local(record):
    """True when SchemaStore's own CI governs the schema file: hosted on
    schemastore.org, or served from the SchemaStore repository itself."""
    if record["local"]:
        return True
    path = urlparse(record["url"]).path
    return (record["host"] == "raw.githubusercontent.com"
            and path.startswith("/SchemaStore/schemastore/"))


def cluster_of(record):
    if governance_local(record):
        return "local:" + re.split(r"[\s\-]", record["name"])[0].lower()
    if record["host"] in ("raw.githubusercontent.com", "github.com"):
        parts = [p for p in urlparse(record["url"]).path.split("/") if p]
        if len(parts) >= 2:
            return f"github:{parts[0].lower()}/{parts[1].lower()}"
    return record["host"]


def cluster_bootstrap(rows, seed=9904, reps=2000):
    """Descriptive CI resampling clusters (owner/repo / project family)."""
    clusters = defaultdict(list)
    for r in rows:
        clusters[r["cluster"]].append(1 if r["strict"] else 0)
    keys = sorted(clusters)
    if not keys:
        return None
    rng = random.Random(seed)
    sums = [(sum(clusters[key]), len(clusters[key])) for key in keys]
    estimates = []
    for _ in range(reps):
        drawn = rng.choices(sums, k=len(sums))
        k = sum(d[0] for d in drawn)
        n = sum(d[1] for d in drawn)
        estimates.append(100.0 * k / n)
    estimates.sort()
    return {"clusters": len(keys), "reps": reps,
            "ci95_pct": [round(estimates[int(0.025 * reps)], 2),
                         round(estimates[int(0.975 * reps) - 1], 2)]}


_DOC_CACHE = {}


def classify_record(r, not_strict):
    row = dict(r)
    row["filename"] = urlparse(r["url"]).path.rsplit("/", 1)[-1]
    row["local_governance"] = governance_local(r)
    row["ajv_not_strict"] = bool(row["local_governance"]
                                 and row["filename"] in not_strict)
    row["cluster"] = cluster_of(r)
    if "fetch_error" in r:
        row["class"] = "fetch_error"
        return row
    if r["index"] in _DOC_CACHE:
        doc = _DOC_CACHE[r["index"]]
        if isinstance(doc, Exception):
            row["class"] = "parse_error"
            row["parse_error"] = str(doc)[:160]
            return row
    else:
        raw = (ROOT / "data" / "schemas" / f"{r['index']}.bin").read_bytes()
        try:
            doc = json.loads(raw.decode("utf-8-sig"))
        except (ValueError, UnicodeDecodeError) as exc:
            _DOC_CACHE[r["index"]] = exc
            row["class"] = "parse_error"
            row["parse_error"] = str(exc)[:160]
            return row
        _DOC_CACHE[r["index"]] = doc
    _url, fragment = urldefrag(r["url"])
    inherited = None
    if fragment:
        if isinstance(doc, dict):
            inherited = normalize_dialect(doc.get("$schema"))
        try:
            doc = resolve_fragment(doc, "#" + fragment)
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            row["class"] = "fragment_error"
            row["parse_error"] = f"fragment #{fragment}: {exc}"[:160]
            return row
        row["fragment"] = "#" + fragment
    if not isinstance(doc, dict):
        row["class"] = "parse_error"
        row["parse_error"] = "root is not a JSON object"
        return row
    res = classify_schema(doc, inherited_dialect=inherited)
    row["dialect"] = res["dialect"]
    row["declared_schema"] = res["declared_schema"]
    row["strict_categories"] = {k: len(v) for k, v in res["strict"].items()}
    row["strict_witnesses"] = {k: v[:5] for k, v in res["strict"].items()}
    row["diagnostics"] = {k: len(v) for k, v in res["diagnostics"].items()}
    row["strict"] = bool(res["is_strict"])
    row["strict_keywords"] = sorted(
        {w["keyword"] for ws in res["strict"].values() for w in ws})
    row["class"] = ("eligible_strict" if res["is_strict"]
                    else "eligible_clean") if res["dialect"] \
        else "no_declared_dialect"
    return row


def main():
    catalog_bytes = (ROOT / "data" / "catalog.json").read_bytes()
    catalog = json.loads(catalog_bytes)
    validation_bytes = (ROOT / "data" / "schema-validation.jsonc").read_bytes()
    validation = parse_jsonc(validation_bytes.decode("utf-8-sig"))
    not_strict = set(validation.get("ajvNotStrictMode", []))
    records = [json.loads(line) for line in
               (ROOT / "data" / "records_census.jsonl").read_text().splitlines()
               if line.strip()]
    pilot_records = [json.loads(line) for line in
                     (ROOT / "data" / "records_pilot.jsonl")
                     .read_text().splitlines() if line.strip()]

    rows = [classify_record(r, not_strict) for r in records]
    pilot_rows = [classify_record(r, not_strict) for r in pilot_records]
    pilot_eligible = [r for r in pilot_rows
                      if r["class"].startswith("eligible")]
    pilot_strict = [r for r in pilot_eligible if r["strict"]]
    pilot_external = [r for r in pilot_rows if not r["local"]]

    eligible = [r for r in rows if r["class"].startswith("eligible")]
    strict_rows = [r for r in eligible if r["strict"]]
    classes = Counter(r["class"] for r in rows)
    dialects = Counter(r["dialect"] for r in eligible)

    def sub_rate(subset):
        return rate(sum(1 for r in subset if r["strict"]), len(subset))

    def with_diag(subset, diag_keys):
        k = sum(1 for r in subset if r["strict"] or
                any(r["diagnostics"].get(d) for d in diag_keys))
        return rate(k, len(subset))

    categories = {}
    for cat in ("forward_draft_keyword", "legacy_keyword_mismatch",
                "ref_sibling_validation_dropped"):
        subset = [r for r in eligible if r["strict_categories"].get(cat)]
        categories[cat] = {
            "entries": len(subset),
            "pct_of_eligible": pct(len(subset), len(eligible)),
            "sites": sum(r["strict_categories"][cat] for r in subset),
            "local_entries": sum(1 for r in subset if r["local_governance"]),
            "external_entries": sum(1 for r in subset
                                    if not r["local_governance"]),
        }
    diag_counts = Counter()
    for r in eligible:
        for d in r["diagnostics"]:
            diag_counts[d] += 1

    # Any-$ref-sibling entries (validation, annotation, meta or unknown),
    # the quantity the jsontools local audit reported; split by hosting
    # so the comparison is on the same local frame.
    def any_sibling(r):
        return bool(r["strict_categories"].get(
            "ref_sibling_validation_dropped")
            or r["diagnostics"].get("ref_sibling_annotation_only")
            or r["diagnostics"].get("ref_sibling_meta_only")
            or r["diagnostics"].get("ref_sibling_unknown_only")
            or r["diagnostics"].get("ide_hint_ref_sibling"))

    local = [r for r in eligible if r["local_governance"]]
    external = [r for r in eligible if not r["local_governance"]]
    url_local = [r for r in eligible if r["local"]]
    exempt = [r for r in local if r["ajv_not_strict"]]
    not_exempt = [r for r in local if not r["ajv_not_strict"]]
    exempt_strict = [r for r in exempt if r["strict"]]
    minecraft_exempt = [r for r in exempt
                        if r["filename"].startswith("minecraft-")]
    exempt_no_minecraft = [r for r in exempt
                           if not r["filename"].startswith("minecraft-")]

    # Keyword-level site counts for strict categories (full witnesses).
    keyword_sites = Counter()
    definition_only_strict = 0
    for r in strict_rows:
        doc = _DOC_CACHE[r["index"]]
        _url, fragment = urldefrag(r["url"])
        inherited = None
        if fragment:
            inherited = normalize_dialect(doc.get("$schema")) \
                if isinstance(doc, dict) else None
            doc = resolve_fragment(doc, "#" + fragment)
        res = classify_schema(doc, inherited_dialect=inherited)
        witnesses = [w for ws in res["strict"].values() for w in ws]
        reachable = reachable_subschema_pointers(doc) \
            if isinstance(doc, dict) else set()
        if witnesses and all(w["pointer"] not in reachable
                             for w in witnesses):
            definition_only_strict += 1
        for w in witnesses:
            keyword_sites[w["keyword"]] += 1
            for sib in w.get("siblings", []):
                keyword_sites["sibling:" + sib] += 1

    # Leave-largest-cluster-out (domain estimate over remaining rows,
    # reported alongside the full estimate; no variance by deletion).
    cluster_sizes = Counter(r["cluster"] for r in eligible)
    largest_cluster, largest_n = cluster_sizes.most_common(1)[0]
    loo_rows = [r for r in eligible if r["cluster"] != largest_cluster]

    unknown = (classes["fetch_error"] + classes["parse_error"]
               + classes["fragment_error"]
               + classes["no_declared_dialect"])
    summary = {
        "project": "P099 SchemaDialect",
        "snapshot_date": "2026-12-25",
        "revision": "R3 (Gemini R2 REVISE corrections; see SPEC_FREEZE "
                    "R3 addendum; headline unchanged from R2)",
        "sources": {
            "catalog_url": "https://www.schemastore.org/api/json/catalog.json",
            "catalog_sha256": hashlib.sha256(catalog_bytes).hexdigest(),
            "catalog_entries": len(catalog["schemas"]),
            "schema_validation_sha256":
                hashlib.sha256(validation_bytes).hexdigest(),
            "ajv_not_strict_mode_files": len(not_strict),
            "entries_with_versions":
                sum(1 for s in catalog["schemas"] if s.get("versions")),
            "version_urls_total": sum(len(s.get("versions") or {})
                                      for s in catalog["schemas"]),
        },
        "pilot": {
            "seed": 9901, "n": len(pilot_rows),
            "eligible": len(pilot_eligible),
            "strict": len(pilot_strict),
            "strict_pct": pct(len(pilot_strict), len(pilot_eligible)),
            "external_fetch_error": sum(
                1 for r in pilot_external if r["class"] == "fetch_error"),
            "external_n": len(pilot_external),
            "gate": "GO (eligible>=140, external fetch_error<=20%, "
                    "strict>=5% across >=10 projects; no relaxation)",
            "note": "pilot entries are a subset of the census frame; "
                    "statistics recomputed by analyze.py from "
                    "records_pilot.jsonl under R3 definitions (R1 "
                    "and R2 definitions also gave 18/188 = 9.57%)",
        },
        "frame": {
            "entries": len(rows),
            "local_governance": sum(1 for r in rows if r["local_governance"]),
            "external_governance": sum(1 for r in rows
                                       if not r["local_governance"]),
            "local_url_host": sum(1 for r in rows if r["local"]),
            "external_url_host": sum(1 for r in rows if not r["local"]),
            "classes": dict(classes),
        },
        "headline": rate(len(strict_rows), len(eligible)),
        "headline_cluster_bootstrap": cluster_bootstrap(eligible),
        "categories": categories,
        "keyword_sites": dict(keyword_sites.most_common()),
        "diagnostics_entries": dict(diag_counts),
        "ref_sibling_any": {
            "all_eligible": rate(
                sum(1 for r in eligible if any_sibling(r)), len(eligible)),
            "local_governance": rate(
                sum(1 for r in local if any_sibling(r)), len(local)),
            "note": "any keyword beside $ref under <=draft-07 "
                    "(validation/annotation/meta/unknown/IDE hint); "
                    "comparable in kind to jsontools 133/646 local "
                    "any-sibling, different frame snapshot",
        },
        "by_dialect": {
            d: sub_rate([r for r in eligible if r["dialect"] == d])
            for d in sorted(dialects)},
        "dialect_counts": dict(dialects),
        "governance_detail": {
            "ajv_strict_local_by_category": {
                cat: sum(1 for r in not_exempt
                         if r["strict_categories"].get(cat))
                for cat in categories},
            "ajv_exempt_local_by_category": {
                cat: sum(1 for r in exempt
                         if r["strict_categories"].get(cat))
                for cat in categories},
            "ajv_exempt_strict_entries": [
                {"name": r["name"], "filename": r["filename"],
                 "categories": r["strict_categories"]}
                for r in sorted(exempt_strict,
                                key=lambda x: x["filename"])],
            "ajv_exempt_minecraft_family": rate(
                sum(1 for r in minecraft_exempt if r["strict"]),
                len(minecraft_exempt)),
            "ajv_exempt_excluding_minecraft": sub_rate(exempt_no_minecraft),
        },
        "sensitivities": {
            "local": sub_rate(local),
            "external": sub_rate(external),
            "local_url_host_only": sub_rate(url_local),
            "ajv_not_strict_exempt_local": sub_rate(exempt),
            "ajv_strict_local": sub_rate(not_exempt),
            "including_defs_only": with_diag(eligible, ["defs_only"]),
            "including_ide_hint": with_diag(eligible,
                                            ["ide_hint_ref_sibling"]),
            "including_plain_id_and_draft06_annotation": with_diag(
                eligible, ["plain_id", "draft06_keyword_in_draft04"]),
            "excluding_unreachable_only_strict": rate(
                len(strict_rows) - definition_only_strict, len(eligible)),
            "manski_over_frame_pct": [
                pct(len(strict_rows), len(rows)),
                pct(len(strict_rows) + unknown, len(rows))],
            "leave_largest_cluster_out": {
                "cluster": largest_cluster, "cluster_n": largest_n,
                **sub_rate(loo_rows)},
        },
        "families": {
            "eligible_families": len({re.split(r"[\s\-]", r["name"])[0].lower()
                                      for r in eligible}),
            "strict_families": len({re.split(r"[\s\-]", r["name"])[0].lower()
                                    for r in strict_rows}),
            "note": "family = first name token; crude near-duplicate proxy",
        },
        "strict_entries": [
            {"name": r["name"], "url": r["url"],
             "local_governance": r["local_governance"],
             "dialect": r["dialect"],
             "categories": r["strict_categories"],
             "ajv_not_strict": r["ajv_not_strict"]}
            for r in sorted(strict_rows, key=lambda x: x["name"].lower())],
    }
    audit_path = ROOT / "results" / "manual_audit.json"
    if audit_path.exists():
        summary["audit"] = json.loads(audit_path.read_text())["summary"]
    out = ROOT / "results" / "summary.json"
    out.write_text(json.dumps(summary, indent=1, ensure_ascii=False))
    # Per-entry classification dump for audit selection / reproducibility.
    dump = ROOT / "data" / "classified.jsonl.gz"
    import gzip
    with gzip.open(dump, "wt") as fh:
        for r in rows:
            fh.write(json.dumps({k: r.get(k) for k in (
                "index", "name", "url", "host", "local", "local_governance",
                "cluster", "class", "dialect", "strict_categories",
                "diagnostics", "ajv_not_strict", "fetch_error",
                "parse_error")}) + "\n")
    print(json.dumps({k: summary[k] for k in
                      ("frame", "headline", "categories", "pilot")},
                     indent=1))


if __name__ == "__main__":
    main()
