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
