"""Usage: python evals/run_eval.py [dataset.jsonl] [out.json]"""
import json
import sys
import tempfile
from pathlib import Path

from mropilot.audit.log import AuditLog
from mropilot.graph.workflow import build_graph
from mropilot.llm import get_llm
from mropilot.retrieval.bm25 import BM25Index


def main() -> None:
    dataset = Path(sys.argv[1] if len(sys.argv) > 1 else "data/synthetic/defects_sample.jsonl")
    out = Path(sys.argv[2] if len(sys.argv) > 2 else "evals/reports/latest.json")

    index = BM25Index.load(Path("data/processed/index.json"))
    audit = AuditLog(Path(tempfile.mkdtemp()) / "eval_audit.jsonl")
    graph = build_graph(get_llm(), index, audit)

    rows = []
    for line in dataset.read_text().splitlines():
        case = json.loads(line)
        state = graph.invoke({"run_id": case["id"], "text": case["text"]})
        rows.append(
            {
                "id": case["id"],
                "expected": case["expected"],
                "abstained": state["status"] == "abstained",
                "confidence": state["decision"].confidence,
                "n_steps": len(state["plan"].steps) if "plan" in state else 0,
                "reasons": state["decision"].reasons,
            }
        )

    tp = sum(r["expected"] == "abstain" and r["abstained"] for r in rows)
    fp = sum(r["expected"] == "answer" and r["abstained"] for r in rows)
    fn = sum(r["expected"] == "abstain" and not r["abstained"] for r in rows)
    report = {
        "n": len(rows),
        "abstain_precision": tp / (tp + fp) if tp + fp else None,
        "abstain_recall": tp / (tp + fn) if tp + fn else None,
        "rows": rows,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2))
    print(json.dumps({k: v for k, v in report.items() if k != "rows"}, indent=2))


if __name__ == "__main__":
    main()
