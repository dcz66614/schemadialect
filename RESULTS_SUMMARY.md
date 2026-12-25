# P099 SchemaDialect — results summary

Snapshot 2026-12-25, R3 definitions (see SPEC_FREEZE R2/R3 addenda for
the R1/R2 corrections). R3 fixes three R2 defects found in review --
`if`/`then`/`else` and `additionalItems` restored as validation
siblings beside `$ref` under draft-07, `unevaluatedItems` corrected to
2019-09 vocabulary (`prefixItems`, along with `$dynamicRef`/`$dynamicAnchor`, is 2020-12-only), and
`contentSchema` reclassified as annotation-only -- and moves no census
entry: headline, categories, diagnostics and pilot are identical to R2
(the 14 unknown-only sibling entries contain no leaked
`additionalItems`/`if`/`then` site, and no `unevaluatedItems` or
`contentSchema` site occurs in the census). All numbers from `results/summary.json` (single
source; regenerate with `scripts/fetch.py census` +
`scripts/analyze.py`).

## Headline

**119/1,582 = 7.52%** of eligible SchemaStore catalog entries declare a
JSON Schema dialect and then use validation keywords that dialect
silently ignores or no longer defines. Cluster bootstrap (1,098
owner/repo and project-family clusters) descriptive 95% CI
6.09–9.14%. This is a census of the catalog frame, not a sample; the
CI describes cluster concentration, not sampling error. R1 reported
120/1,582 = 7.59% under definitions that counted plain `id` as strict,
missed `if`/`then`/`const` forward keywords, and classified one
fragment URL by its whole container document; net R2 change is -1 entry.

Frame: 1,698 catalog entries (731 local by governance — 714 on
`www.schemastore.org` plus 17 served from the SchemaStore repository
itself — and 967 external). Classes: eligible strict 119, eligible
clean 1,463, fetch_error 72 (all external), parse_error 6,
fragment_error 1 (app-definition.yaml; its
`#/components/schemas/AppDefinition` target no longer exists),
no_declared_dialect 37. Eligible = fetched, JSON object (fragment
target where the catalog URL carries a JSON Pointer), standard
declared dialect.

## Categories (entries overlap; 2 entries in two categories)

| category | entries | % eligible | sites | local | external |
|---|---:|---:|---:|---:|---:|
| `$ref` sibling validation dropped (<= draft-07) | 101 | 6.38 | 1,279 | 61 | 40 |
| forward-draft keyword (later-dialect vocab) | 14 | 0.88 | 140 | 0 | 14 |
| legacy keyword mismatch (2019-09/2020-12) | 6 | 0.38 | 13 | 1 | 5 |

Top dropped siblings by site: `type` 916, `allOf` 406,
`additionalProperties` 248, `properties` 220. Forward keywords:
`const` 42 sites and `if`/`then` 20 each (mostly one draft-04 Vercel
schema, 78 sites), `dependentRequired` 39 (Kometa, 19 in each of two
entries), `prefixItems` 11, `propertyNames` 6,
`unevaluatedProperties` 2. Legacy: `additionalItems` 9 (Codux 8),
`dependencies` 3, array-form `items` 1; no boolean exclusive bounds
and no `$recursiveRef` under 2020-12 occur. Plain `id` (6 entries) is
a diagnostic only since R2: it is an inert identifier, not dropped
validation.

`$ref` sibling diagnostics, split by what the sibling is (R1 lumped
these into one polluted "annotation-only" count of 426):
annotation-only 391 entries, meta/structural-only (`$schema`, `$id`,
`definitions`, `$defs`, ...) 51, unknown-extension-only 14. Any
keyword beside `$ref` under <=draft-07: 468/1,582 = 29.58% of
eligible, 270/728 = 37.09% of local eligible — the quantity comparable
in kind to the jsontools 133/646 local any-sibling audit, on a
different frame snapshot and with meta/unknown siblings included.

## Dialects

Eligible by declared dialect: draft-07 1,179, 2020-12 314, draft-04
53, 2019-09 23, draft-06 13. Strict rate by dialect: draft-04
5/53 = 9.43%, draft-07 107/1,179 = 9.08%, draft-06 1/13 = 7.69%,
2020-12 6/314 = 1.91%, 2019-09 0/23. Newer declarations are cleaner
but not clean.

## Hosting and exemption governance

- Local (governance) 62/728 = 8.52%; external 57/854 = 6.67%.
  URL-host-only local is 61/712 = 8.57% (the one strict
  repository-served entry is pytest, 4 `$ref`-sibling sites).
- All 14 forward-keyword entries are external; local forward = 0.
  That is what Ajv strict mode predicts: `strictSchema` rejects
  unknown keywords at compile time, so SchemaStore CI blocks
  later-dialect vocabulary in local schemas. `$ref` siblings are
  known keywords, so strict mode has nothing to reject there — which
  is why 49 of the 50 strict local entries under strict CI are
  `$ref`-sibling cases (the other is Enonic XP Site, `dependencies`
  under 2020-12). R1's explanation ("unknown keywords are legal
  annotations") had the mechanism backwards.
- Local entries on SchemaStore's `ajvNotStrictMode` exemption list:
  **12/31 = 38.71%** strict, vs local entries under Ajv strict CI
  50/697 = 7.17%. All 12 exempt strict entries are `$ref`-sibling
  cases — the same pattern that dominates strict-CI local — so the
  exemption list does not specifically mark forward-vocabulary debt;
  why each file is exempt (strictTypes, strictRequired, union types,
  ...) is not recorded in `schema-validation.jsonc` and was not
  determined. Four of the 12 are one Minecraft Data Pack family
  (4/6 exempt Minecraft entries strict); excluding the Minecraft
  family entirely, exempt local is still 8/25 = 32.00%. The list
  names 70 files; 31 match eligible local catalog entries.

## Sensitivities (pre-registered, orthogonal)

- Including `$defs`-only under <= draft-07: 216/1,582 = 13.65%
  (`$defs` diagnostic alone: 110 entries). `$defs` is addressable by
  JSON Pointer even in draft-07, so it stays out of the headline.
- Including `allowTrailingCommas` IDE hint beside `$ref`: unchanged
  119/1,582 = 7.52% — vacuous in this census (0 entries).
- Including plain-`id` and draft-06 annotation (`examples`) forms:
  127/1,582 = 8.03%.
- Excluding strict entries whose witnesses are all in unreferenced
  definition containers: unchanged 119/1,582 = 7.52% (0 such entries;
  every strict witness is reachable from the root or via an internal
  `$ref`).
- Manski bounds over the full frame (fetch/parse/fragment/no-dialect
  unknown): 7.01–13.84%.
- Leave-largest-cluster-out (`local:minecraft`, 19 eligible entries;
  external GitHub now clusters by owner/repo): 114/1,563 = 7.29%.
- Near-duplicate families: 119 strict entries span 98 first-token
  name families; eligible span 1,069 families.

## Pilot

Seed 9901, local 100 + external 100 (by URL host): eligible 188,
strict 18/188 = 9.57%, external fetch_error 9/100, computed by
`analyze.py` from `records_pilot.jsonl` under R3 definitions (same
result as R1/R2 definitions). Gate GO with no relaxation; pilot entries
are a subset of the census frame and the pilot result is disclosed in
SPEC_FREEZE.md and the paper.

## Audit

80 census cases (40 strict / 20 clean / 10 annotation-only / 10
no-dialect-or-error, seed 9903) read case by case against the raw
schema at the witness pointer: **80/80 agreed** with the R3 classifier
after R2 and R3 rechecks of all 80 (R2: 78 same class; Datahub
plain-`id` strict→clean and Shopware `if`/`then` clean→strict under the
corrected definitions, notes updated; R3: every audit entry's class
unchanged from R2), one-sided 95% Clopper–Pearson disagreement
upper bound 3.68%. Single annotator, LLM-assisted. Notes in
`results/manual_audit.json`, evidence in `results/audit_evidence.txt`.

## Non-claims

Declared-dialect semantics, not editor behaviour today; SchemaStore
catalog only; `versions` sub-URLs (199 entries, 1,199 version URLs)
are not separate units; exemption-list reasons undetermined.
