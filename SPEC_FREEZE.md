# P099 SchemaDialect — SPEC_FREEZE

Frozen 2026-12-25, after pilot, before main census. Ideation: Gemini
(https://gemini.google.com/app/10617260e1cf45c4); all numbers below are
independent measurements, not ideation estimates.

## Question

Among SchemaStore catalog entries whose schema declares a standard JSON
Schema dialect, how many contain validation keywords that the declared
dialect silently ignores or no longer defines — so a conforming
validator drops constraints the author wrote, without error?

## Frame and unit

- Frame: SchemaStore `catalog.json`
  (https://www.schemastore.org/api/json/catalog.json), snapshot
  2026-12-25, 1,698 entries, SHA-256 recorded in summary.json.
- Unit: one catalog entry (its `url` schema). `versions` sub-URLs are
  not separate units; their count is reported.
- Local = URL host `www.schemastore.org` (714); external = any other
  host (984).
- Exemption list: SchemaStore `src/schema-validation.jsonc`
  (ajvNotStrictMode etc.), snapshot SHA-256 in summary.json.

## Pilot (seed 9901, stratified local 100 + external 100)

Pre-registered gate: eligible >= 140; external fetch_error <= 20%;
strict >= 5% of eligible across >= 10 independent projects; zero
traversal false positives on property-name traps (package.json schema
checked live: draft-07, no strict finding).

Pilot result: eligible 188 (local 100, external 88); external
fetch_error 9/100; strict 18/188 = 9.57% across 18 catalog projects;
dialects draft-07 145, 2020-12 36, draft-04 5, draft-06 1, 2019-09 1.
**GO, no relaxation.** Pilot entries are a subset of the census frame
and are reused in the census (disclosed; census is the full frame, so
there is no pilot/main double counting issue).

## Definitions (headline)

Eligible: fetched, parses as a JSON object, root `$schema` normalizes
to draft-04 / draft-06 / draft-07 / 2019-09 / 2020-12.
Independent classes (never in denominator): fetch_error, parse_error,
no_declared_dialect (missing or non-standard `$schema`).

Strict (headline_validation_contradiction), any of:

1. `forward_draft_keyword` — declared draft-04/06/07, subschema uses
   prefixItems / dependentRequired / dependentSchemas /
   unevaluatedProperties / unevaluatedItems / minContains /
   maxContains (2019-09+ vocabulary, inert under <= draft-07).
2. `legacy_keyword_mismatch` — declared 2019-09/2020-12, subschema
   uses `dependencies`; or declared 2020-12 and uses
   `additionalItems` or array-form `items`; or boolean-form
   exclusiveMinimum/exclusiveMaximum; or plain `id` without `$id`.
3. `ref_sibling_validation_dropped` — declared draft-04/06/07, an
   object combines `$ref` with validation keywords (type, properties,
   required, enum, allOf, items, minimum, ...), which <= draft-07
   semantics ignore.

Traversal visits subschema positions only (properties /
patternProperties / dependentSchemas / definitions / $defs values;
allOf / anyOf / oneOf / prefixItems items; items; additionalProperties
etc.). Property *names* and enum/const/default/examples values are
never traversed.

Diagnostics, never in headline: `$defs`-only under <= draft-07;
draft-06 keywords (const/contains/propertyNames/examples) under
draft-04; `$ref` with annotation-only siblings (title, description,
default, format, x-*, ...); `allowTrailingCommas` IDE hint next to
`$ref`; boolean exclusive* / plain `id` under draft-06/07.

## Pre-registered sensitivities (orthogonal, all reported)

1. Local vs external hosting.
2. ajvNotStrictMode exemption list: in vs out (local entries matched
   by filename).
3. Including `$defs`-only as strict.
4. Including ide_hint_ref_sibling (allowTrailingCommas) as strict.
5. Including draft-06-keywords-in-draft-04 and boolean-exclusive /
   plain-id in draft-06/07 as strict.
6. Manski bounds over fetch_error + parse_error + no_declared_dialect
   (all frame entries as denominator).
7. By declared dialect.
8. Leave-largest-cluster-out (cluster = host for external, catalog
   project family for local; domain estimation, no row deletion).

## Statistics

Census of the frame: no sampling CI for the headline. Report cluster
bootstrap (by host/project family) descriptive CI and LOO. Percentages
computed directly from k/n.

## Audit

80 census cases stratified across leaf classes (strict / clean /
annotation-only / no-dialect-or-error), seed 9903, read case by case
against the raw schema at the witness pointer; single annotator,
LLM-assisted, disclosed. Audit notes record the actual keyword,
pointer, dialect and host per case.

## Non-claims

- Not a claim that editors show wrong squiggles today: VS Code's JSON
  language service historically applied some newer keywords leniently;
  the measurement is declared-dialect vs keyword semantics.
- Not a claim about schemas outside the SchemaStore catalog.
- Annotation siblings next to `$ref` are common and harmless; they are
  excluded from the headline by design.

## R2 addendum (2026-12-25, Gemini R1 REVISE corrections)

The frozen definitions above contained errors identified in final
review R1 (https://gemini.google.com/app/009d9001ce10f15f).  The census
was re-run on the same snapshot with these corrections, disclosed here
rather than silently edited into the freeze:

1. Keyword introduction dialects are per-keyword: `prefixItems` is
   2020-12 vocabulary (forward under 2019-09 too);
   `unevaluatedItems` is 2019-09 vocabulary, with
   `unevaluatedProperties` (R3 correction: this addendum originally
   misassigned it to 2020-12); `if`/`then`/`else` are draft-07
   (forward under draft-04/06);
   `const`/`contains`/`propertyNames` are draft-06 validation
   (forward under draft-04; `examples` stays diagnostic);
   `$recursiveRef`/`$recursiveAnchor` are 2019-09 only (legacy under
   2020-12), `$dynamicRef`/`$dynamicAnchor` 2020-12 only.
2. Plain `id` is an inert identifier, not dropped validation: moved
   out of the headline to a diagnostic in every dialect from draft-06
   on.  Boolean exclusive bounds are legacy in every dialect from
   draft-06 on (unified; R1 had them diagnostic in draft-06/07).
3. `$ref` siblings are split validation / annotation / meta-structural
   (`$schema`, `$id`, `definitions`, `$defs`, ...) / unknown-extension.
   R1's single annotation bucket (426 entries) was polluted by root
   wrappers; R2 annotation-only is 391, meta-only 51, unknown-only 14.
   A forward keyword beside `$ref` is counted once, as forward.
4. Subschemas under a keyword the declared dialect does not recognise
   (or under validation siblings dropped beside `$ref`) are inert and
   not double-counted.  A nested `$schema` switches dialect for its
   subtree.  Strict entries whose witnesses are all in unreferenced
   definition containers are reported as a sensitivity (0 such entries).
5. Catalog URLs with a JSON Pointer fragment classify the fragment
   target, inheriting the container dialect; an unresolvable fragment
   is its own class (`fragment_error`, 1 entry: app-definition.yaml,
   whose `#/components/schemas/AppDefinition` target no longer exists).
   R1 classified the whole container document, which had made Ansible
   Playbook strict from other definitions; its target is clean.
6. Entries served from the SchemaStore repository itself (17) count as
   local for governance, since SchemaStore CI governs those files;
   URL-host hosting is also reported.  External GitHub entries cluster
   by owner/repo for the bootstrap/LOO (R1 used one
   raw.githubusercontent.com super-cluster of 549).
7. Pilot statistics are computed by `analyze.py` from
   `records_pilot.jsonl` (R1 hardcoded them); under R2 definitions the
   pilot is unchanged at 18/188 = 9.57%.

Headline moves 120/1,582 = 7.59% (R1) to 119/1,582 = 7.52% (R2):
plain-`id` removal and the Ansible fragment correction remove entries,
`if`/`then`/`const` forward detection adds entries, net -1.

## R3 addendum (2026-12-25, Gemini R2 REVISE corrections)

R2 review (same conversation) found three residual defects; all fixed
and the census re-run on the same snapshot:

1. `VALIDATION_KEYWORDS` had lost `if`/`then`/`else` in the R2
   refactor and never contained `additionalItems`, so a draft-07
   `$ref` + `if`/`then`/`else` or `$ref` + `additionalItems` site
   classified as unknown-extension diagnostic (clean) instead of
   dropped validation. Both restored (under draft-04/06,
   `if`/`then`/`else` beside `$ref` still count once, as forward).
   Census check: no such site occurs — the 14 unknown-only entries
   contain no leaked `additionalItems`/`if`/`then` sibling, and
   headline/categories/diagnostics are byte-identical to R2.
2. `unevaluatedItems` was misassigned to 2020-12 in code, paper and
   the R2 addendum above; it was introduced in 2019-09 together with
   `unevaluatedProperties` (2020-12 only adjusted its interaction
   with `contains`). Corrected to 2019-09; `prefixItems` (along with
   `$dynamicRef`/`$dynamicAnchor`) is 2020-12-only. No `unevaluatedItems` site occurs in the census.
3. `contentSchema` was in the forward-validation set; it is
   annotation-only by default in 2019-09/2020-12 (like
   `contentEncoding`/`contentMediaType`), so it moved to annotation
   siblings and is never headline. No `contentSchema` site occurs
   in the census.
4. Paper abstract corrected: exempt strict entries are 12/12
   `$ref`-sibling cases, strict-CI local 49/50 (not "in every case");
   Figure 2 left-axis label clipping addressed with save padding
   (further widened in PASS close-out, 2026-12-25).

Headline unchanged: 119/1,582 = 7.52%. Audit 80/80 rechecked under
R3 (every audit entry's class unchanged). Regression tests added for
all three definition fixes.
