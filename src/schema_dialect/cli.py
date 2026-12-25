"""schema-dialect CLI: audit one JSON Schema file or URL.

Exit codes: 1 = strict dialect contradiction, 0 = clean or no declared
standard dialect, 2 = fetch/parse error (including a non-object root
and an unresolvable URL fragment).

A URL fragment that is a JSON Pointer (``.../ansible.json#/$defs/x``)
selects that subschema; the container document's declared dialect is
inherited when the target carries no ``$schema`` of its own.
"""
import argparse
import json
import sys
import urllib.error
import urllib.request
from urllib.parse import urldefrag

from .core import classify_schema, normalize_dialect, resolve_fragment

UA = "schema-dialect/0.1 (JSON Schema dialect audit)"
WITNESS_LIMIT = 20


def load(source):
    """Return (document, fragment).  Fragment is '' for plain files."""
    if source.startswith(("http://", "https://")):
        url, fragment = urldefrag(source)
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read()
        return json.loads(raw.decode("utf-8-sig")), ("#" + fragment
                                                    if fragment else "")
    with open(source, "rb") as fh:
        raw = fh.read()
    return json.loads(raw.decode("utf-8-sig")), ""


def main(argv=None):
    ap = argparse.ArgumentParser(prog="schema-dialect")
    ap.add_argument("source", help="local JSON Schema path or http(s) URL")
    ap.add_argument("--json", action="store_true", help="emit JSON")
    args = ap.parse_args(argv)
    try:
        doc, fragment = load(args.source)
    except (OSError, ValueError, urllib.error.URLError) as exc:
        print(f"error: cannot load {args.source}: {exc}", file=sys.stderr)
        return 2
    inherited = None
    if fragment:
        if isinstance(doc, dict):
            inherited = normalize_dialect(doc.get("$schema"))
        try:
            doc = resolve_fragment(doc, fragment)
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            print(f"error: cannot resolve fragment {fragment} in "
                  f"{args.source}: {exc}", file=sys.stderr)
            return 2
    if not isinstance(doc, dict):
        print(f"error: {args.source} root is not a JSON object",
              file=sys.stderr)
        return 2
    result = classify_schema(doc, inherited_dialect=inherited)
    if args.json:
        print(json.dumps(result, indent=1, ensure_ascii=False))
    else:
        print(f"declared $schema: {result['declared_schema']}")
        print(f"dialect: {result['dialect'] or 'none/unknown'}")
        if result["dialect"] is None:
            print("no declared standard dialect; nothing to audit")
        elif result["is_strict"]:
            for category, witnesses in result["strict"].items():
                for w in witnesses[:WITNESS_LIMIT]:
                    extra = ""
                    if "siblings" in w:
                        extra = " siblings=" + ",".join(w["siblings"])
                    print(f"STRICT {category} at {w['pointer']} "
                          f"keyword={w['keyword']}{extra}")
                omitted = len(witnesses) - WITNESS_LIMIT
                if omitted > 0:
                    print(f"STRICT {category}: ... and {omitted} more "
                          f"site(s) omitted (use --json for all)")
        else:
            print("clean: no dialect contradiction")
        for category, witnesses in result["diagnostics"].items():
            print(f"diagnostic {category}: {len(witnesses)} site(s)")
    return 1 if result.get("is_strict") else 0


if __name__ == "__main__":
    raise SystemExit(main())
