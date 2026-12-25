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
