# P099 SchemaDialect — novelty review

Targeted search only (2026-12-25); absence of a closer neighbour is a
search result, not proof of absence.

## Closest neighbours

1. **jsontools.tools audit (2026-09-04)** —
   "133 of 646 real JSON Schemas have keywords that do nothing"
   (https://jsontools.tools/blog/json-schemas-with-keywords-that-do-nothing.html,
   read 2026-12-25). Audited 646 SchemaStore schemas that "resolve to a
   file" (the locally hosted subset), validated each against its
   declared meta-schema, and reported 133/646 (21%) with a keyword
   beside `$ref`, plus draft adoption (draft-07 592/646). This is the
   nearest prior measurement and overlaps our
   `ref_sibling_validation_dropped` category. Differences: (a) frame —
   we census the full catalog including external-URL entries
   (1,698 entries; external entries are the majority and are not
   covered by SchemaStore's own Ajv CI); (b) sibling definition — we
   count only validation keywords beside `$ref` in the headline
   (101 entries), while reporting annotation-only (391), meta-only
   (51) and unknown-only (14) siblings separately; any-sibling local
   is 270/728 = 37.09% on our frame, so the 21% figure is not
   reproduced even on the comparable any-sibling quantity — frame
   snapshot and sibling definition both differ (its site table caps
   at 10 and lists schemas such as tsconfig); (c) scope — we add
   forward-draft keywords under <= draft-07 and legacy keywords under
   2019-09/2020-12; (d) governance split — local vs external and
   ajvNotStrictMode exemption in vs out; (e) per-case manual audit
   across leaf classes with witness pointers. We do not claim to be
   first to notice `$ref` siblings in SchemaStore.

2. **Juan Cruz Viotti (Sourcemeta), "Solving the JSON Schema dialect
   fragmentation problem with auto-upgrades" (2026-10-30)**
   (https://www.sourcemeta.com/blog/json-schema-dialect-auto-upgrade/,
   read 2026-12-25). Notes
   SchemaStore's draft-07 dominance (~1,551 entries then, >1 TB/day)
   and that unknown keywords are silently treated as annotations.
   Vendor analysis, no per-category census of contradictions.

3. **VS Code JSON language service 6.0 / VS Code 1.131 (2026-09)**
   (https://apievangelist.com/2026/09/17/vs-code-is-finally-catching-up-with-json-schema-2020-12/,
   read 2026-12-25). The editor now gates keywords by declared draft
   and ignores `$ref` siblings under <= draft-07 — the behavioural
   change that makes previously lenient schemas lose constraints. This
   is the motivation, not a measurement of the catalog.

4. **Joseph Axisa, "Behavioral Differential Conformance of OpenAPI
   3.0 and 3.1 Tools Across 4,211 Public API Descriptions"
   (arXiv:2612.36008, 2026-12-21)**, OpenAPI 3.0/3.1 tool conformance
   over APIs.guru + GitHub OpenAPI descriptions (nullable, `$ref`
   siblings). Different ecosystem (REST contracts,
   not editor config schemas); cited to bound the claim.

5. **JSONSchemaBench** uses SchemaStore schemas for constrained
   decoding evaluation and filters invalid schemas out; it does not
   measure dialect contradictions.

6. **In-library**: P039 SchemaWitness is a synthetic two-schema
   acceptance-set differential lab; it does not measure SchemaStore.
   P077 CommitGap / P078 TrustGap etc. measure other registries'
   declaration gaps, not JSON Schema dialect semantics.

## Claim boundary

Contribution claimed: a full-catalog census (local + external) of
declared-dialect vs keyword contradictions in three mechanically
defined categories, with annotation siblings excluded from the
headline, exemption/hosting splits, witness pointers, a per-case
audit, and a reusable CLI. Not claimed: first discovery of `$ref`
sibling dropping, or any statement about schemas outside SchemaStore.
