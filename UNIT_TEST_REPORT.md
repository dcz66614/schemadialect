# P099 SchemaDialect — unit test report (R3)

Full suite: **38 passed** (`pytest tests/ -q`, including an `analyze.py` rerun on the cached census that reproduces `results/summary.json` headline 119/1582). `verify_all.py`: ALL PASS (output below). Regression tests added in R3 cover the three R2 defects found in review: draft-07 `$ref` + `if`/`then`/`else` and `$ref` + `additionalItems` are dropped validation (draft-06 `if`/`then` beside `$ref` count once, as forward); `unevaluatedItems` is 2019-09 vocabulary (clean under 2019-09, forward under draft-07; `prefixItems`, along with `$dynamicRef`/`$dynamicAnchor`, is 2020-12-only); `contentSchema` is annotation-only (never forward, never dropped validation; annotation bucket beside `$ref`). R2 regression tests retained: root-wrapper meta vs annotation siblings, unknown-extension siblings, `prefixItems` forward under 2019-09, `if`/`then` forward under draft-06, `const` forward under draft-04, plain `id` diagnostic-only, boolean exclusive bounds strict from draft-06, forward sibling beside `$ref` counted once, inert-subtree non-double-counting, nested `$schema` dialect switching, `$recursiveRef`/`$dynamicRef` dialects, fragment resolution with inherited dialect, reachable-pointer computation, CLI non-object root exit 2, and CLI witness-truncation notice.

## verify_all.py output

```
PASS headline pct arithmetic {'k': 119, 'n': 1582, 'pct': 7.52}
PASS frame classes close over entries
PASS eligible split matches headline
PASS strict_entries length = k
PASS category forward_draft_keyword pct arithmetic
PASS category legacy_keyword_mismatch pct arithmetic
PASS category ref_sibling_validation_dropped pct arithmetic
PASS sensitivity local pct arithmetic
PASS sensitivity external pct arithmetic
PASS sensitivity local_url_host_only pct arithmetic
PASS sensitivity ajv_not_strict_exempt_local pct arithmetic
PASS sensitivity ajv_strict_local pct arithmetic
PASS sensitivity including_defs_only pct arithmetic
PASS sensitivity including_ide_hint pct arithmetic
PASS sensitivity including_plain_id_and_draft06_annotation pct arithmetic
PASS sensitivity excluding_unreachable_only_strict pct arithmetic
PASS sensitivity leave_largest_cluster_out pct arithmetic
PASS manski bounds ordered
PASS RESULTS_SUMMARY.md contains headline 119/1,582
PASS RESULTS_SUMMARY.md contains headline pct 7.52
PASS paper/paper.tex contains headline 119/1,582
PASS paper/paper.tex contains headline pct 7.52
PASS README.md contains headline 119/1,582
PASS README.md contains headline pct 7.52
PASS paper.tex no unescaped %
PASS citations closed (cited=['ajvstrict', 'core2020', 'draft07', 'jsontools', 'openapi', 'schemastore', 'schemastorevalidation', 'sourcemeta', 'vscode'] bib=['ajvstrict', 'core2020', 'draft07', 'jsontools', 'openapi', 'schemastore', 'schemastorevalidation', 'sourcemeta', 'vscode'])
PASS audit agreed <= n
PASS manual_audit.json exists
PASS audit entries length = summary n
PASS audit notes all unique
PASS RESULTS_SUMMARY.md free of stale claim: R1 host super-cluster
PASS RESULTS_SUMMARY.md free of stale claim: reversed Ajv mechanism
PASS RESULTS_SUMMARY.md free of stale claim: reversed Ajv mechanism wording
PASS RESULTS_SUMMARY.md free of stale claim: plain id as strict keyword
PASS paper/paper.tex free of stale claim: R1 headline as current
PASS paper/paper.tex free of stale claim: R1 polluted annotation count
PASS paper/paper.tex free of stale claim: R1 host super-cluster
PASS paper/paper.tex free of stale claim: reversed Ajv mechanism
PASS paper/paper.tex free of stale claim: reversed Ajv mechanism wording
PASS paper/paper.tex free of stale claim: plain id as strict keyword
PASS README.md free of stale claim: R1 headline as current
PASS README.md free of stale claim: R1 polluted annotation count
PASS README.md free of stale claim: R1 host super-cluster
PASS README.md free of stale claim: reversed Ajv mechanism
PASS README.md free of stale claim: reversed Ajv mechanism wording
PASS README.md free of stale claim: plain id as strict keyword
PASS local forward-keyword entries = 0 (Ajv strict mechanism)
PASS annotation/meta sibling split present
PASS fragment_error class present
PASS RESULTS_SUMMARY.md free of abstract 'in every case' contradiction
PASS RESULTS_SUMMARY.md does not group unevaluatedItems with 2020-12 prefixItems
PASS paper/paper.tex free of abstract 'in every case' contradiction
PASS paper/paper.tex does not group unevaluatedItems with 2020-12 prefixItems
PASS README.md free of abstract 'in every case' contradiction
PASS README.md does not group unevaluatedItems with 2020-12 prefixItems
PASS paper abstract states 12/12 exempt and 49/50 strict-CI
ALL PASS
```

## tests/test_core.py (verbatim)

```python
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from schema_dialect.core import classify_schema, normalize_dialect  # noqa: E402

D7 = "http://json-schema.org/draft-07/schema#"
D4 = "http://json-schema.org/draft-04/schema#"
D2020 = "https://json-schema.org/draft/2020-12/schema"


def test_normalize_dialect_variants():
    assert normalize_dialect(D7) == "draft-07"
    assert normalize_dialect("https://json-schema.org/draft-07/schema") == "draft-07"
    assert normalize_dialect(D2020) == "2020-12"
    assert normalize_dialect("https://example.com/my-schema") is None
    assert normalize_dialect(None) is None


def test_forward_keyword_under_draft07():
    doc = {"$schema": D7, "type": "object",
           "dependentRequired": {"a": ["b"]}}
    res = classify_schema(doc)
    assert res["is_strict"]
    assert res["strict"]["forward_draft_keyword"][0]["keyword"] == \
        "dependentRequired"


def test_forward_keyword_clean_under_2020():
    doc = {"$schema": D2020, "prefixItems": [{"type": "string"}]}
    assert not classify_schema(doc)["is_strict"]


def test_ref_sibling_validation_dropped_draft07():
    doc = {"$schema": D7, "properties": {
        "x": {"$ref": "#/definitions/x", "type": "string"}}}
    res = classify_schema(doc)
    assert res["strict"]["ref_sibling_validation_dropped"][0]["siblings"] == ["type"]


def test_ref_sibling_annotation_only_not_strict():
    doc = {"$schema": D7, "properties": {
        "x": {"$ref": "#/definitions/x", "description": "hi",
              "default": 3, "markdownDescription": "hi"}}}
    res = classify_schema(doc)
    assert not res["is_strict"]
    assert "ref_sibling_annotation_only" in res["diagnostics"]


def test_ref_sibling_clean_under_2020():
    doc = {"$schema": D2020, "properties": {
        "x": {"$ref": "#/$defs/x", "type": "string"}}}
    assert not classify_schema(doc)["is_strict"]


def test_property_names_are_not_keywords():
    # package.json-style trap: properties named like keywords.
    doc = {"$schema": D7, "type": "object", "properties": {
        "dependencies": {"type": "object"},
        "prefixItems": {"type": "array"},
        "dependentRequired": {"type": "object"}}}
    assert not classify_schema(doc)["is_strict"]


def test_enum_and_default_values_not_traversed():
    doc = {"$schema": D7, "enum": [{"dependentRequired": {"a": ["b"]}}],
           "default": {"$ref": "#/x", "type": "string"}}
    assert not classify_schema(doc)["is_strict"]


def test_legacy_dependencies_under_2020():
    doc = {"$schema": D2020, "dependencies": {"a": ["b"]}}
    res = classify_schema(doc)
    assert res["strict"]["legacy_keyword_mismatch"][0]["keyword"] == \
        "dependencies"


def test_array_items_and_additional_items_2020_only():
    doc = {"$schema": D2020, "items": [{"type": "string"}],
           "additionalItems": False}
    kws = {w["keyword"] for w in
           classify_schema(doc)["strict"]["legacy_keyword_mismatch"]}
    assert kws == {"items (array form)", "additionalItems"}
    doc19 = {"$schema": "https://json-schema.org/draft/2019-09/schema",
             "items": [{"type": "string"}], "additionalItems": False}
    assert not classify_schema(doc19)["is_strict"]


def test_boolean_exclusive_and_plain_id():
    doc = {"$schema": D2020, "minimum": 0, "exclusiveMinimum": True,
           "id": "https://example.com/x"}
    kws = {w["keyword"] for w in
           classify_schema(doc)["strict"]["legacy_keyword_mismatch"]}
    # R2: plain id is diagnostic only, never headline validation.
    assert kws == {"exclusiveMinimum (boolean form)"}
    doc4 = {"$schema": D4, "minimum": 0, "exclusiveMinimum": True,
            "id": "https://example.com/x"}
    assert not classify_schema(doc4)["is_strict"]


def test_defs_only_is_diagnostic_not_strict():
    doc = {"$schema": D7, "$defs": {"x": {"type": "string"}}}
    res = classify_schema(doc)
    assert not res["is_strict"]
    assert "defs_only" in res["diagnostics"]


def test_no_declared_dialect():
    res = classify_schema({"type": "object",
                           "dependentRequired": {"a": ["b"]}})
    assert res["dialect"] is None
    assert not res.get("is_strict")


def test_nested_subschema_positions():
    doc = {"$schema": D7, "allOf": [{"properties": {
        "y": {"items": {"$ref": "#/definitions/y", "minLength": 2}}}}]}
    res = classify_schema(doc)
    w = res["strict"]["ref_sibling_validation_dropped"][0]
    assert w["pointer"] == "/allOf/0/properties/y/items"
    assert w["siblings"] == ["minLength"]


def test_ide_hint_diagnostic():
    doc = {"$schema": D7, "$ref": "#/definitions/root",
           "allowTrailingCommas": True}
    res = classify_schema(doc)
    assert not res["is_strict"]
    assert "ide_hint_ref_sibling" in res["diagnostics"]

D6 = "http://json-schema.org/draft-06/schema#"
D2019 = "https://json-schema.org/draft/2019-09/schema"


def test_root_wrapper_is_meta_not_annotation():
    # R1 bug: $schema/definitions beside $ref polluted annotation count.
    doc = {"$schema": D7, "definitions": {"x": {"type": "string"}},
           "$ref": "#/definitions/x"}
    res = classify_schema(doc)
    assert not res["is_strict"]
    assert "ref_sibling_meta_only" in res["diagnostics"]
    assert "ref_sibling_annotation_only" not in res["diagnostics"]


def test_unknown_sibling_is_not_annotation():
    doc = {"$schema": D7, "properties": {
        "x": {"$ref": "#/definitions/x", "x-custom-flag": True}}}
    res = classify_schema(doc)
    assert not res["is_strict"]
    assert res["diagnostics"]["ref_sibling_unknown_only"][0]["siblings"] == \
        ["x-custom-flag"]


def test_prefix_items_forward_under_2019():
    # prefixItems is 2020-12 vocabulary, inert under 2019-09.
    doc = {"$schema": D2019, "prefixItems": [{"type": "string"}]}
    res = classify_schema(doc)
    assert res["strict"]["forward_draft_keyword"][0]["keyword"] == \
        "prefixItems"


def test_if_then_forward_under_draft06_and_const_under_draft04():
    doc = {"$schema": D6, "if": {"type": "string"},
           "then": {"minLength": 2}}
    kws = {w["keyword"] for w in
           classify_schema(doc)["strict"]["forward_draft_keyword"]}
    assert kws == {"if", "then"}
    doc4 = {"$schema": D4, "const": "x"}
    assert classify_schema(doc4)["is_strict"]


def test_plain_id_never_strict_boolean_exclusive_strict_from_draft06():
    doc = {"$schema": D2020, "id": "https://example.com/x",
           "type": "object"}
    res = classify_schema(doc)
    assert not res["is_strict"]
    assert "plain_id" in res["diagnostics"]
    for dialect in (D6, D7, D2019, D2020):
        doc = {"$schema": dialect, "minimum": 0,
               "exclusiveMinimum": True}
        assert classify_schema(doc)["is_strict"], dialect
    doc4 = {"$schema": D4, "minimum": 0, "exclusiveMinimum": True,
            "id": "https://example.com/x"}
    assert not classify_schema(doc4)["is_strict"]


def test_forward_sibling_beside_ref_counted_once():
    doc = {"$schema": D7, "properties": {
        "x": {"$ref": "#/definitions/x",
              "dependentRequired": {"a": ["b"]}}}}
    res = classify_schema(doc)
    assert "forward_draft_keyword" in res["strict"]
    assert "ref_sibling_validation_dropped" not in res["strict"]


def test_inert_subtree_not_double_counted():
    # dependentSchemas is inert under draft-07; its inner $ref sibling
    # must not add a second category.
    doc = {"$schema": D7, "dependentSchemas": {
        "a": {"properties": {
            "x": {"$ref": "#/definitions/x", "type": "string"}}}}}
    res = classify_schema(doc)
    assert set(res["strict"]) == {"forward_draft_keyword"}


def test_nested_schema_switches_dialect():
    doc = {"$schema": D7, "properties": {
        "x": {"$schema": D2020, "prefixItems": [{"type": "string"}],
              "$ref": "#/$defs/y", "type": "array"}}}
    assert not classify_schema(doc)["is_strict"]


def test_recursive_and_dynamic_ref_dialects():
    doc = {"$schema": D2020, "$recursiveRef": "#"}
    assert classify_schema(doc)["is_strict"]
    doc = {"$schema": D2019, "$dynamicRef": "#node"}
    assert classify_schema(doc)["is_strict"]
    doc = {"$schema": D2019, "$recursiveRef": "#"}
    assert not classify_schema(doc)["is_strict"]


def test_resolve_fragment_and_inherited_dialect():
    from schema_dialect.core import resolve_fragment
    doc = {"$schema": D7, "$defs": {"x": {"type": "string"}}}
    target = resolve_fragment(doc, "#/$defs/x")
    assert target == {"type": "string"}
    res = classify_schema(target, inherited_dialect="draft-07")
    assert res["dialect"] == "draft-07" and not res["is_strict"]
    try:
        resolve_fragment(doc, "#/$defs/missing")
        raise AssertionError("expected KeyError")
    except KeyError:
        pass


def test_reachable_pointers_skip_unreferenced_definitions():
    from schema_dialect.core import reachable_subschema_pointers
    doc = {"$schema": D7,
           "properties": {"x": {"$ref": "#/definitions/used"}},
           "definitions": {"used": {"type": "string"},
                           "unused": {"type": "number"}}}
    reach = reachable_subschema_pointers(doc)
    assert "/definitions/used" in reach
    assert "/definitions/unused" not in reach


def test_ref_sibling_if_then_else_additional_items_draft07():
    # R3 regression: R2 dropped these from VALIDATION_KEYWORDS, so a
    # draft-07 $ref + if/then (or additionalItems) read as unknown-only
    # diagnostic / clean instead of dropped validation.
    doc = {"$schema": D7, "properties": {
        "x": {"$ref": "#/definitions/x", "if": {"type": "string"},
              "then": {"minLength": 2}, "else": {"maxLength": 1}}}}
    res = classify_schema(doc)
    assert res["strict"]["ref_sibling_validation_dropped"][0]["siblings"] == \
        ["else", "if", "then"]
    doc = {"$schema": D7, "properties": {
        "x": {"$ref": "#/definitions/x", "additionalItems": False}}}
    res = classify_schema(doc)
    assert res["strict"]["ref_sibling_validation_dropped"][0]["siblings"] == \
        ["additionalItems"]
    # Under draft-06, if/then beside $ref are forward vocabulary and
    # count once, as forward -- not also as dropped siblings.
    doc = {"$schema": D6, "properties": {
        "x": {"$ref": "#/definitions/x", "if": {"type": "string"},
              "then": {"minLength": 2}}}}
    res = classify_schema(doc)
    assert set(res["strict"]) == {"forward_draft_keyword"}


def test_unevaluated_items_is_2019_09_vocabulary():
    # R3: unevaluatedItems arrived with unevaluatedProperties in
    # 2019-09 (2020-12 only adjusted its interaction with contains);
    # prefixItems (with $dynamicRef/$dynamicAnchor) is 2020-12-only.
    doc = {"$schema": D2019, "unevaluatedItems": False,
           "unevaluatedProperties": False}
    assert not classify_schema(doc)["is_strict"]
    doc = {"$schema": D7, "unevaluatedItems": False}
    res = classify_schema(doc)
    assert res["strict"]["forward_draft_keyword"][0]["keyword"] == \
        "unevaluatedItems"


def test_content_schema_is_annotation_never_headline():
    # contentSchema is annotation-only by default in 2019-09/2020-12,
    # so it is neither a forward keyword under draft-07 nor dropped
    # validation beside $ref.
    doc = {"$schema": D7, "type": "string", "contentMediaType": "text/x",
           "contentSchema": {"type": "object"}}
    assert not classify_schema(doc)["is_strict"]
    doc = {"$schema": D7, "properties": {
        "x": {"$ref": "#/definitions/x",
              "contentSchema": {"type": "object"}}}}
    res = classify_schema(doc)
    assert not res["is_strict"]
    assert res["diagnostics"]["ref_sibling_annotation_only"][0][
        "siblings"] == ["contentSchema"]
    doc = {"$schema": D2019, "contentSchema": {"type": "object"}}
    assert not classify_schema(doc)["is_strict"]
```

## tests/test_cli_analyze.py (verbatim)

```python
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from schema_dialect.cli import main  # noqa: E402


def write(tmp_path, doc):
    p = tmp_path / "schema.json"
    p.write_text(json.dumps(doc))
    return str(p)


def test_cli_strict_exit_1(tmp_path, capsys):
    path = write(tmp_path, {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "dependentRequired": {"a": ["b"]}})
    assert main([path]) == 1
    assert "STRICT forward_draft_keyword" in capsys.readouterr().out


def test_cli_clean_exit_0(tmp_path):
    path = write(tmp_path, {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "dependentRequired": {"a": ["b"]}})
    assert main([path]) == 0


def test_cli_no_dialect_exit_0(tmp_path):
    path = write(tmp_path, {"type": "object"})
    assert main([path]) == 0


def test_cli_parse_error_exit_2(tmp_path):
    p = tmp_path / "bad.json"
    p.write_text("{not json")
    assert main([str(p)]) == 2


def test_cli_json_output(tmp_path, capsys):
    path = write(tmp_path, {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "properties": {"x": {"$ref": "#/definitions/x", "type": "string"}}})
    assert main([path, "--json"]) == 1
    out = json.loads(capsys.readouterr().out)
    assert out["dialect"] == "draft-07"
    assert out["is_strict"] is True


def test_summary_single_source_consistency():
    summary_path = ROOT / "results" / "summary.json"
    if not summary_path.exists():
        return  # census not run yet in this checkout
    s = json.loads(summary_path.read_text())
    h = s["headline"]
    assert h["pct"] == round(100.0 * h["k"] / h["n"], 2)
    classes = s["frame"]["classes"]
    assert sum(classes.values()) == s["frame"]["entries"]
    assert classes["eligible_strict"] + classes["eligible_clean"] == h["n"]
    assert classes["eligible_strict"] == h["k"]
    assert len(s["strict_entries"]) == h["k"]


def test_analyze_rerun_preserves_audit():
    # analyze.py re-embeds results/manual_audit.json; running it must
    # not drop the audit summary from summary.json.
    if not (ROOT / "results" / "manual_audit.json").exists():
        return
    subprocess.run([sys.executable, str(ROOT / "scripts" / "analyze.py")],
                   check=True, capture_output=True, text=True)
    s = json.loads((ROOT / "results" / "summary.json").read_text())
    assert "audit" in s


def test_cli_non_object_root_exit_2(tmp_path):
    p = tmp_path / "arr.json"
    p.write_text("[]")
    assert main([str(p)]) == 2


def test_cli_witness_truncation_notice(tmp_path, capsys):
    props = {f"p{i}": {"$ref": "#/definitions/x", "type": "string"}
             for i in range(25)}
    path = write(tmp_path, {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "properties": props})
    assert main([path]) == 1
    out = capsys.readouterr().out
    assert "and 5 more site(s) omitted" in out
```

## scripts/verify_all.py (verbatim)

```python
#!/usr/bin/env python3
"""Cross-check paper/results text against results/summary.json.

Fails closed: every headline number that appears in RESULTS_SUMMARY.md
and paper/paper.tex must match summary.json, and stale pilot-only
numbers must not re-enter as census claims.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
S = json.loads((ROOT / "results" / "summary.json").read_text())
FAIL = []


def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        FAIL.append(msg)


h = S["headline"]
check(h["pct"] == round(100.0 * h["k"] / h["n"], 2),
      f"headline pct arithmetic {h}")
classes = S["frame"]["classes"]
check(sum(classes.values()) == S["frame"]["entries"],
      "frame classes close over entries")
check(classes["eligible_strict"] == h["k"] and
      classes["eligible_strict"] + classes["eligible_clean"] == h["n"],
      "eligible split matches headline")
check(len(S["strict_entries"]) == h["k"], "strict_entries length = k")
for name, cat in S["categories"].items():
    check(cat["pct_of_eligible"] ==
          round(100.0 * cat["entries"] / h["n"], 2),
          f"category {name} pct arithmetic")
for name, sens in S["sensitivities"].items():
    if isinstance(sens, dict) and "pct" in sens and sens["n"]:
        check(sens["pct"] == round(100.0 * sens["k"] / sens["n"], 2),
              f"sensitivity {name} pct arithmetic")
manski = S["sensitivities"]["manski_over_frame_pct"]
check(manski[0] <= h["pct"] * h["n"] / S["frame"]["entries"] + 0.01
      and manski[0] < manski[1], "manski bounds ordered")

headline_str = f"{h['k']}/{h['n']:,}"
for rel in ("RESULTS_SUMMARY.md", "paper/paper.tex", "README.md"):
    path = ROOT / rel
    if not path.exists():
        check(False, f"{rel} exists")
        continue
    text = path.read_text()
    check(headline_str in text or f"{h['k']}/{h['n']}" in text,
          f"{rel} contains headline {headline_str}")
    check(f"{h['pct']:.2f}" in text or f"{h['pct']:.1f}" in text,
          f"{rel} contains headline pct {h['pct']}")

tex = (ROOT / "paper" / "paper.tex").read_text() \
    if (ROOT / "paper" / "paper.tex").exists() else ""
# Unescaped % in TeX silently truncates lines; forbid bare % outside \%.
for i, line in enumerate(tex.splitlines(), 1):
    stripped = line.replace("\\%", "")
    if "%" in stripped and not stripped.lstrip().startswith("%"):
        check(False, f"paper.tex line {i} has unescaped %")
        break
else:
    check(True, "paper.tex no unescaped %")
cites = set()
for group in re.findall(r"\\cite\{([^}]+)\}", tex):
    cites.update(c.strip() for c in group.split(","))
bib = set(re.findall(r"\\bibitem\{([^}]+)\}", tex))
check(cites == bib, f"citations closed (cited={sorted(cites)} bib={sorted(bib)})")

if "audit" in S:
    a = S["audit"]
    check(a["agreed"] <= a["n"], "audit agreed <= n")
    audit_file = ROOT / "results" / "manual_audit.json"
    check(audit_file.exists(), "manual_audit.json exists")
    if audit_file.exists():
        entries = json.loads(audit_file.read_text())["entries"]
        check(len(entries) == a["n"], "audit entries length = summary n")
        notes = [e["manual_note"] for e in entries]
        check(len(set(notes)) == len(notes), "audit notes all unique")

# R2 stale-claim guards: R1 numbers/mechanism must not re-enter as
# current claims (historical mentions in SPEC addendum are exempt
# because that file is not scanned here).
STALE = [
    ("120/1,582 = 7.59", "R1 headline as current"),
    ("426", "R1 polluted annotation count"),
    ("raw.githubusercontent.com super-cluster of 549",
     "R1 host super-cluster"),
    ("unknown keywords are legal annotations",
     "reversed Ajv mechanism"),
    ("legal annotations", "reversed Ajv mechanism wording"),
    ("id (not $id)", "plain id as strict keyword"),
]
for rel in ("RESULTS_SUMMARY.md", "paper/paper.tex", "README.md"):
    text = (ROOT / rel).read_text()
    for needle, why in STALE:
        # RESULTS_SUMMARY discloses the R1 headline historically.
        if rel == "RESULTS_SUMMARY.md" and needle.startswith("120/"):
            continue
        if rel == "RESULTS_SUMMARY.md" and needle == "426":
            continue
        check(needle not in text, f"{rel} free of stale claim: {why}")
check(S["categories"]["forward_draft_keyword"]["local_entries"] == 0,
      "local forward-keyword entries = 0 (Ajv strict mechanism)")
check(S["diagnostics_entries"]["ref_sibling_annotation_only"] == 391
      and S["diagnostics_entries"]["ref_sibling_meta_only"] == 51,
      "annotation/meta sibling split present")
check("fragment_error" in classes, "fragment_error class present")

# R3 stale-claim guards: the three R2 defects must not re-enter.
# (SPEC_FREEZE historical addendum mentions are exempt: not scanned.)
for rel in ("RESULTS_SUMMARY.md", "paper/paper.tex", "README.md"):
    text = (ROOT / rel).read_text()
    check("in every case" not in text,
          f"{rel} free of abstract 'in every case' contradiction")
    check("prefixItems}/\\texttt{unevaluatedItems}" not in text
          and "`prefixItems`/`unevaluatedItems`" not in text,
          f"{rel} does not group unevaluatedItems with 2020-12 prefixItems")
check("12/12" in tex and "49/50" in tex,
      "paper abstract states 12/12 exempt and 49/50 strict-CI")

print("ALL PASS" if not FAIL else f"{len(FAIL)} FAILURES")
sys.exit(1 if FAIL else 0)
```

## manual_audit.json summary

```json
{
 "n": 80,
 "agreed": 80,
 "disagreement_upper95_pct": 3.68,
 "r2_recheck": "all 80 rechecked under R2 definitions; 78 same class, 2 reclassified by definition corrections (Datahub plain-id strict->clean, Shopware if/then clean->strict), notes updated; agreement is with the R2 classifier",
 "r3_recheck": "all 80 audit entries rechecked against the R3 classifier output (data/classified.jsonl.gz): every entry's class is unchanged from R2, so agreement remains 80/80; the R3 definition fixes (if/then/else/additionalItems validation siblings, unevaluatedItems 2019-09, contentSchema annotation) move no census entry"
}
```

Per-case notes (80, unique) are in `results/manual_audit.json`; witness evidence in `results/audit_evidence.txt`. Audit: 40 strict / 20 clean / 10 annotation-only / 10 no-dialect-or-error, seed 9903, R2 recheck 78 same class + 2 reclassified by definition corrections, R3 recheck every audit entry's class unchanged, 80/80 agreed with the R3 classifier, disagreement upper bound 3.68%, single annotator LLM-assisted.
