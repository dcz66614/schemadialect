# SchemaDialect

Audit JSON Schema documents for dialect contradictions: validation
keywords that the declared `$schema` dialect silently ignores or no
longer defines.

Census of the SchemaStore catalog (2026-12-25): **119/1,582 = 7.52%**
of eligible entries contain at least one such contradiction —
validation keywords beside `$ref` under draft-07 and earlier (101
entries), later-dialect keywords under an older declared draft (14),
or removed keyword forms under 2019-09/2020-12 (6). Local schemas on
SchemaStore's Ajv non-strict exemption list are strict at 38.71%
(12/31), versus 7.17% (50/697) for local schemas under strict CI;
all 14 forward-keyword entries are externally hosted.

## CLI

```bash
pip install .
schema-dialect path/to/schema.json        # exit 1 if strict, 0 clean, 2 error
schema-dialect https://example.com/schema.json --json
schema-dialect "https://example.com/ansible.json#/$defs/playbook"  # fragment target
```

Example output:

```
declared $schema: http://json-schema.org/draft-07/schema#
dialect: draft-07
STRICT ref_sibling_validation_dropped at /properties/x keyword=$ref siblings=type
```

Annotation siblings next to `$ref` (`description`, `default`, ...) are
reported as diagnostics, never as strict findings. Traversal visits
subschema positions only, so a config property literally named
`dependencies` or `prefixItems` is not mistaken for a keyword.

## Reproduce the census

```bash
python3 scripts/fetch.py pilot    # stratified pilot, seed 9901
python3 scripts/fetch.py census   # full catalog, cached under data/
python3 scripts/analyze.py        # writes results/summary.json
python3 scripts/verify_all.py
```

## Layout

- `src/schema_dialect/` — classifier core + CLI (analyze and CLI share
  the same core).
- `paper/paper.pdf` — measurement paper.
- `RESULTS_SUMMARY.md`, `SPEC_FREEZE.md`, `NOVELTY_REVIEW.md`.
- `results/summary.json` — single source for every reported number;
  `results/manual_audit.json` — 80-case audit.

Gemini final review R3 (2026-12-25): **FINAL_VERDICT: PASS**
(see `review/`). Public release pending owner approval.

MIT license. Not affiliated with SchemaStore or the JSON Schema
project.
