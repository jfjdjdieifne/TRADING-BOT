"""CLI: python -m trading_system.mizan_lang.cli <file.mzn> [--concept NAME]
       [--evidence evidence.json] [--json]

Exit 0 = successful evaluation; 2 = source/semantic error; 3 = runtime error.
No network, no live trading connection."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from .compiler import compile_program
from .errors import MizanError
from .explanation import build_explanation
from .market_adapter import build_evidence_context
from .parser import parse_file
from .runtime import evaluate_concept

def _load_context(path: str | None, compiled, concept_name: str):
    if not path:
        concept = compiled.concept(concept_name)
        return build_evidence_context(symbol="", decision_position=0,
                                      evidence_items=[])
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return build_evidence_context(
        symbol=data.get("symbol", ""),
        decision_position=int(data.get("decision_position", 0)),
        evidence_items=data.get("evidence", []),
        metadata=data.get("metadata", {}),
        timeline_id=data.get("timeline_id", ""))

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="mizan", description="MIZAN V0.1 runner")
    ap.add_argument("source", help="path to .mzn source file")
    ap.add_argument("--concept", default=None, help="concept name to evaluate")
    ap.add_argument("--evidence", default=None, help="JSON evidence file")
    ap.add_argument("--json", action="store_true", help="JSON output")
    args = ap.parse_args(argv)
    try:
        program = parse_file(args.source)
        compiled = compile_program(program)
    except MizanError as exc:
        print(f"source error: {exc}", file=sys.stderr); return 2
    except OSError as exc:
        print(f"source error: {exc}", file=sys.stderr); return 2
    concept_name = args.concept or (compiled.concepts[0].name
                                    if compiled.concepts else "")
    try:
        context = _load_context(args.evidence, compiled, concept_name)
        evaluation = evaluate_concept(compiled, concept_name, context)
    except (MizanError, ValueError, KeyError) as exc:
        print(f"runtime error: {exc}", file=sys.stderr); return 3
    explanation = build_explanation(evaluation)
    if args.json:
        out = {
            "concept": evaluation.concept_name,
            "version": evaluation.concept_version,
            "runtime_version": evaluation.runtime_version,
            "decision_position": evaluation.decision_position,
            "symbol": evaluation.symbol,
            "state": evaluation.state.value,
            "rules": {r.name: r.truth.value for r in evaluation.rule_results},
            "supporting_evidence": list(evaluation.supporting_evidence),
            "contradictory_evidence": list(evaluation.contradictory_evidence),
            "unknown_evidence": list(evaluation.unknown_evidence),
            "unavailable_evidence": list(evaluation.unavailable_evidence),
            "conflicted_evidence": list(evaluation.conflicted_evidence),
            "explanation": explanation.render(),
        }
        print(json.dumps(out, indent=2, ensure_ascii=False))
    else:
        print(explanation.render())
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
