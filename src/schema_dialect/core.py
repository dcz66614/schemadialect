"""Core dialect-conflict classification for JSON Schema documents.

Traverses only subschema positions (never enum/const/default/examples
values, never property *names*), so a config property literally called
``dependencies`` or ``prefixItems`` cannot be mistaken for a keyword.

R2 corrections (Gemini R1 REVISE): keyword introduction dialects are
per-keyword (``prefixItems`` is 2020-12, not 2019-09;
``unevaluatedItems``/``unevaluatedProperties`` are both 2019-09
(R3 correction); ``contentSchema`` is annotation-only, never
headline validation (R3); ``if``/``then``/``else`` are draft-07
validation siblings beside ``$ref`` (R3 restored them, plus
``additionalItems``, to VALIDATION_KEYWORDS); ``$recursiveRef`` is
2019-09 only, ``$dynamicRef`` 2020-12 only); plain ``id`` is an inert
identifier, never headline validation; boolean exclusive bounds are
legacy in every dialect from draft-06 on; ``$ref`` siblings are split
into validation / annotation / meta-structural / unknown-extension
instead of one polluted annotation bucket; a forward keyword beside
``$ref`` is counted once (forward), not also as a dropped sibling;
subschemas under a keyword the declared dialect does not recognise
(or under validation siblings dropped beside ``$ref``) are inert and
not double-counted; a nested ``$schema`` switches dialect for its
subtree.
"""
import re
from urllib.parse import unquote

DRAFTS = ["draft-04", "draft-06", "draft-07", "2019-09", "2020-12"]
_DRAFT_RE = re.compile(
    r"json-schema\.org/(?:draft-0([467])|draft/(2019-09|2020-12))/schema")


def normalize_dialect(uri):
    """Map a $schema URI to a canonical draft label, or None."""
    if not isinstance(uri, str):
        return None
    m = _DRAFT_RE.search(uri.strip())
    if not m:
        return None
    if m.group(2):
        return m.group(2)
    return "draft-0" + m.group(1)


def draft_index(dialect):
    return DRAFTS.index(dialect)


# First dialect index that defines each keyword.  A keyword used under
# an earlier declared dialect is a forward-draft keyword: a conforming
# validator treats it as an unknown annotation and drops the constraint.
KEYWORD_INTRODUCED = {
    # draft-06
    "const": 1, "contains": 1, "propertyNames": 1,
    # draft-07
    "if": 2, "then": 2, "else": 2,
    # 2019-09
    "dependentRequired": 3, "dependentSchemas": 3,
    "unevaluatedProperties": 3, "unevaluatedItems": 3,
    "minContains": 3, "maxContains": 3,
    "$recursiveRef": 3, "$recursiveAnchor": 3,
    # contentSchema (2019-09) is annotation-only by default, like
    # contentEncoding/contentMediaType: never headline validation,
    # so it is in ANNOTATION_KEYWORDS, not here.
    # 2020-12 (prefixItems is NOT 2019-09 vocabulary)
    "prefixItems": 4,
    "$dynamicRef": 4, "$dynamicAnchor": 4,
}
FORWARD_KEYWORDS = set(KEYWORD_INTRODUCED)
# Annotation keywords introduced in draft-06 (diagnostic only in draft-04;
# examples carries no validation, so it is never headline).
DRAFT06_ANNOTATION = {"examples"}

# Sibling keywords that change validation outcomes and are silently
# dropped next to $ref under draft-07 and earlier.  Forward keywords
# are excluded here: beside $ref they are counted once, as forward.
VALIDATION_KEYWORDS = {
    "type", "enum", "const", "allOf", "anyOf", "oneOf", "not",
    "properties", "patternProperties", "additionalProperties",
    "required", "minProperties", "maxProperties",
    "items", "contains", "minItems", "maxItems",
    "uniqueItems", "minLength", "maxLength", "pattern",
    "minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum",
    "multipleOf", "propertyNames", "dependencies",
    # draft-07 validation (forward under draft-04/06, where the
    # forward-sibling exclusion counts them once, as forward) and
    # additionalItems (validation through 2019-09; beside $ref it is
    # only checked under <= draft-07).  R3: R2 dropped these.
    "if", "then", "else", "additionalItems",
}
# Genuine annotation siblings: harmless beside $ref in every dialect.
ANNOTATION_KEYWORDS = {
    "title", "description", "default", "examples", "example",
    "deprecated", "readOnly", "writeOnly", "$comment",
    "markdownDescription", "deprecationMessage", "format",
    "contentEncoding", "contentMediaType", "contentSchema",
}
# Meta / structural siblings: identity, dialect and definition
# containers.  Neither validation nor annotation; a root wrapper
# {"$schema": ..., "definitions": ..., "$ref": ...} lands here.
META_KEYWORDS = {
    "$schema", "$id", "id", "definitions", "$defs", "$anchor",
    "$vocabulary", "$recursiveAnchor", "$dynamicAnchor",
}

_SINGLE_SCHEMA_KEYS = {
    "additionalProperties", "contains", "propertyNames", "if", "then",
    "else", "not", "unevaluatedProperties", "unevaluatedItems",
    "additionalItems", "contentSchema",
}
_LIST_SCHEMA_KEYS = {"allOf", "anyOf", "oneOf", "prefixItems"}
_MAP_SCHEMA_KEYS = {
    "properties", "patternProperties", "dependentSchemas",
    "definitions", "$defs",
}


def _escape(token):
    return token.replace("~", "~0").replace("/", "~1")


def resolve_fragment(doc, fragment):
    """Resolve a URL fragment JSON Pointer (``#/a/b``) inside doc.

    Returns the target, or raises KeyError/IndexError/TypeError.
    A bare ``#`` or empty fragment returns the whole document.
    Non-pointer fragments (plain names) raise ValueError.
    """
    if fragment in ("", "#"):
        return doc
    if not fragment.startswith("#/"):
        raise ValueError(f"unsupported fragment {fragment!r}")
    cur = doc
    for raw in fragment[2:].split("/"):
        token = unquote(raw).replace("~1", "/").replace("~0", "~")
        if isinstance(cur, dict):
            cur = cur[token]
        elif isinstance(cur, list):
            cur = cur[int(token)]
        else:
            raise TypeError(f"fragment descends into {type(cur).__name__}")
    return cur


def _child_inert(key, di, node):
    """True when subschemas under ``key`` cannot apply in dialect ``di``."""
    if key in KEYWORD_INTRODUCED and di < KEYWORD_INTRODUCED[key]:
        return True
    if key == "dependencies" and di >= 3:
        return True
    if key == "additionalItems" and di >= 4:
        return True
    if key == "contentSchema" and di < 3:
        # Unknown annotation before 2019-09; its value is not an
        # applied subschema there.
        return True
    # Validation siblings beside $ref are dropped under <= draft-07;
    # their subschemas are inert too (definitions/$defs stay
    # addressable, so they are not inert).
    if di <= 2 and "$ref" in node and key in VALIDATION_KEYWORDS:
        return True
    return False


def _walk(node, pointer, di, inert=False):
    """Yield (pointer, schema_dict, dialect_index, inert)."""
    if isinstance(node, bool) or not isinstance(node, dict):
        return
    nested = normalize_dialect(node.get("$schema"))
    if nested is not None:
        di = draft_index(nested)
    yield pointer or "/", node, di, inert
    for key, value in node.items():
        child = pointer + "/" + _escape(key)
        child_inert = inert or _child_inert(key, di, node)
        if key in _MAP_SCHEMA_KEYS and isinstance(value, dict):
            for name, sub in value.items():
                yield from _walk(sub, child + "/" + _escape(name),
                                 di, child_inert)
        elif key in _LIST_SCHEMA_KEYS and isinstance(value, list):
            for i, sub in enumerate(value):
                yield from _walk(sub, child + "/" + str(i), di, child_inert)
        elif key == "items":
            if isinstance(value, list):
                # Array-form items is inert under 2020-12.
                list_inert = child_inert or di >= 4
                for i, sub in enumerate(value):
                    yield from _walk(sub, child + "/" + str(i),
                                     di, list_inert)
            else:
                yield from _walk(value, child, di, child_inert)
        elif key == "dependencies" and isinstance(value, dict):
            for name, sub in value.items():
                if isinstance(sub, dict):
                    yield from _walk(sub, child + "/" + _escape(name),
                                     di, child_inert)
        elif key in _SINGLE_SCHEMA_KEYS:
            yield from _walk(value, child, di, child_inert)


def walk_subschemas(node, pointer=""):
    """Yield (pointer, schema_dict) for root and every subschema."""
    for ptr, sub, _di, _inert in _walk(node, pointer, 2):
        yield ptr, sub


def classify_schema(doc, inherited_dialect=None):
    """Classify one parsed schema document.

    ``inherited_dialect`` supplies the dialect for a fragment target
    that carries no ``$schema`` of its own (the container document's
    declared dialect).  Returns dict with dialect, strict categories
    (each a list of {pointer, keyword, detail} witnesses), and
    diagnostics.
    """
    result = {
        "dialect": None, "declared_schema": None,
        "strict": {}, "diagnostics": {}, "is_strict": False,
    }
    if not isinstance(doc, dict):
        result["diagnostics"]["not_an_object"] = True
        return result
    declared = doc.get("$schema")
    result["declared_schema"] = declared if isinstance(declared, str) else None
    dialect = normalize_dialect(declared) or inherited_dialect
    result["dialect"] = dialect
    if dialect is None:
        return result
    strict = {k: [] for k in (
        "forward_draft_keyword", "legacy_keyword_mismatch",
        "ref_sibling_validation_dropped")}
    diag = {k: [] for k in (
        "defs_only", "draft06_keyword_in_draft04",
        "ref_sibling_annotation_only", "ref_sibling_meta_only",
        "ref_sibling_unknown_only", "ide_hint_ref_sibling",
        "plain_id")}
    for pointer, sub, di, inert in _walk(doc, "", draft_index(dialect)):
        if inert:
            continue
        keys = set(sub.keys())
        # Forward-draft keywords: defined only in a later dialect.
        for kw in sorted(keys & FORWARD_KEYWORDS):
            if di < KEYWORD_INTRODUCED[kw]:
                strict["forward_draft_keyword"].append(
                    {"pointer": pointer, "keyword": kw})
        if di <= 2 and "$defs" in keys:
            diag["defs_only"].append(
                {"pointer": pointer, "keyword": "$defs"})
        if di == 0:
            for kw in sorted(keys & DRAFT06_ANNOTATION):
                diag["draft06_keyword_in_draft04"].append(
                    {"pointer": pointer, "keyword": kw})
        if di <= 2 and "$ref" in keys:
            siblings = keys - {"$ref"}
            # Forward siblings already counted above; do not recount
            # the same site as a dropped validation sibling.
            forward_sibs = {k for k in siblings & FORWARD_KEYWORDS
                            if di < KEYWORD_INTRODUCED[k]}
            validation = sorted((siblings & VALIDATION_KEYWORDS)
                                - forward_sibs)
            rest = siblings - set(validation) - forward_sibs
            if validation:
                strict["ref_sibling_validation_dropped"].append(
                    {"pointer": pointer, "keyword": "$ref",
                     "siblings": validation})
            elif rest:
                annotation = sorted(rest & ANNOTATION_KEYWORDS)
                meta = sorted(rest & META_KEYWORDS)
                unknown = sorted(rest - set(annotation) - set(meta))
                # One bucket per site, by what the sibling actually is.
                if unknown:
                    bucket = "ref_sibling_unknown_only"
                    shown = unknown
                elif meta and not annotation:
                    bucket = "ref_sibling_meta_only"
                    shown = meta
                elif annotation:
                    bucket = "ref_sibling_annotation_only"
                    shown = annotation
                else:  # pragma: no cover - rest non-empty guarantees one
                    bucket, shown = "ref_sibling_unknown_only", sorted(rest)
                diag[bucket].append(
                    {"pointer": pointer, "keyword": "$ref",
                     "siblings": shown})
            if "allowTrailingCommas" in siblings:
                diag["ide_hint_ref_sibling"].append(
                    {"pointer": pointer,
                     "keyword": "allowTrailingCommas"})
        # Legacy forms: removed or renamed in the declared dialect.
        if di >= 3 and "dependencies" in keys:
            strict["legacy_keyword_mismatch"].append(
                {"pointer": pointer, "keyword": "dependencies"})
        if di >= 4:
            if "additionalItems" in keys:
                strict["legacy_keyword_mismatch"].append(
                    {"pointer": pointer, "keyword": "additionalItems"})
            if isinstance(sub.get("items"), list):
                strict["legacy_keyword_mismatch"].append(
                    {"pointer": pointer, "keyword": "items (array form)"})
            if "$recursiveRef" in keys:
                strict["legacy_keyword_mismatch"].append(
                    {"pointer": pointer, "keyword": "$recursiveRef"})
            if "$recursiveAnchor" in keys:
                strict["legacy_keyword_mismatch"].append(
                    {"pointer": pointer, "keyword": "$recursiveAnchor"})
        if di >= 1:
            # Boolean exclusive bounds were draft-04 form; from
            # draft-06 on the keyword must be numeric, so a boolean
            # is not a bound at all.  Unified across draft-06+.
            for kw in ("exclusiveMinimum", "exclusiveMaximum"):
                if isinstance(sub.get(kw), bool):
                    strict["legacy_keyword_mismatch"].append(
                        {"pointer": pointer,
                         "keyword": kw + " (boolean form)"})
            # Plain id was renamed $id in draft-06.  It is an inert
            # identifier, not dropped validation: diagnostic only,
            # in every dialect from draft-06 on.
            if "id" in keys and "$id" not in keys:
                diag["plain_id"].append(
                    {"pointer": pointer, "keyword": "id"})
    result["strict"] = {k: v for k, v in strict.items() if v}
    result["diagnostics"] = {k: v for k, v in diag.items() if v}
    result["is_strict"] = bool(result["strict"])
    return result


def reachable_subschema_pointers(doc):
    """Pointers reachable from the root without entering definition
    containers, plus targets of internal $ref pointers/anchors.

    ``definitions``/``$defs`` values are only reachable when some
    reachable ``$ref`` points at them; external refs are not followed.
    """
    anchors = {}
    for pointer, sub, _di, _inert in _walk(doc, "", 2):
        for key in ("$anchor", "$dynamicAnchor", "$recursiveAnchor"):
            if isinstance(sub.get(key), str):
                anchors[sub[key]] = pointer
    reachable = set()
    stack = [("/", doc)]
    while stack:
        pointer, node = stack.pop()
        if pointer in reachable or not isinstance(node, dict):
            continue
        reachable.add(pointer)
        ref = node.get("$ref")
        if isinstance(ref, str) and ref.startswith("#"):
            try:
                target = resolve_fragment(doc, ref) \
                    if ref.startswith("#/") else None
            except (KeyError, IndexError, TypeError, ValueError):
                target = None
            if isinstance(target, dict):
                stack.append((ref[1:], target))
            elif ref[1:] in anchors:
                target_pointer = anchors[ref[1:]]
                try:
                    target = resolve_fragment(doc, "#" + target_pointer)
                except (KeyError, IndexError, TypeError, ValueError):
                    target = None
                if isinstance(target, dict):
                    stack.append((target_pointer, target))
        for key, value in node.items():
            if key in ("definitions", "$defs"):
                continue  # only via $ref, handled above
            child = pointer.rstrip("/") + "/" + _escape(key) \
                if pointer != "/" else "/" + _escape(key)
            if key in _MAP_SCHEMA_KEYS and isinstance(value, dict):
                for name, sub in value.items():
                    if isinstance(sub, dict):
                        stack.append((child + "/" + _escape(name), sub))
            elif key in _LIST_SCHEMA_KEYS and isinstance(value, list):
                for i, sub in enumerate(value):
                    if isinstance(sub, dict):
                        stack.append((child + "/" + str(i), sub))
            elif key == "items":
                if isinstance(value, list):
                    for i, sub in enumerate(value):
                        if isinstance(sub, dict):
                            stack.append((child + "/" + str(i), sub))
                elif isinstance(value, dict):
                    stack.append((child, value))
            elif key == "dependencies" and isinstance(value, dict):
                for name, sub in value.items():
                    if isinstance(sub, dict):
                        stack.append((child + "/" + _escape(name), sub))
            elif key in _SINGLE_SCHEMA_KEYS and isinstance(value, dict):
                stack.append((child, value))
    return reachable
