# MIZAN V0.1 — Implementation Report

**Status: IMPLEMENTED — PENDING AUDIT**

MIZAN V0.1 is an executable declarative concept language in the isolated
package `src/trading_system/mizan_lang/`: Lark grammar -> typed immutable
AST -> semantic validation -> deterministic IR (SHA-256 canonical digest)
-> Kleene three-valued runtime over immutable causal EvidenceContexts.
It creates no scores, probabilities, signals, entries, stops, targets, or
PnL. SUPPORTED is a descriptive state, never a profitability claim.

Grammar: `LANGUAGE MIZAN VERSION "x.y"`, `CONCEPT name VERSION "x.y" { }`
with DESCRIPTION/INPUT/RELATION ... RELEVANT_TO .../RULE name: WHEN
AND/OR/NOT/parens/UNKNOWN_IF ... IS UNKNOWN/EXPLAIN blocks.
Example: `examples/mizan/displacement.mzn`; CLI:
`PYTHONPATH=src python3 -m trading_system.mizan_lang.cli <file.mzn>
[--concept NAME] [--evidence f.json] [--json]` (exit 0/2/3).
Benchmark: `examples/mizan/benchmark_runtime.py`. Tests:
`python3 -m pytest tests/mizan_lang -q` = 57 passed. Known limits:
boolean evidence for logical operands, RELEVANT_TO only, narrow market
adapter (explicit items only), Lark dependency (`lark>=1.2,<2`).
`authoring.py` validates ConceptDrafts and reports unresolved
ambiguities; V0.1 does not convert prose to logic.

**IMPLEMENTED — PENDING AUDIT.** No CLOSED module, existing test, status
record, or MANIFEST.sha256 modified; pyproject.toml gained only the Lark
dependency and the `mizan` entry point.
