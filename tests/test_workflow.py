import json

from mropilot.audit.log import AuditLog
from mropilot.graph.workflow import build_graph
from mropilot.ingestion.chunker import chunk_text
from mropilot.llm import MockLLM
from mropilot.retrieval.bm25 import BM25Index

DOCS = [
    ("hyd", "1.0 HYDRAULIC SYSTEM\n\nInspect the hydraulic actuator seals for leak evidence. Replace seals if fluid is present."),
    ("elec", "2.0 ELECTRICAL SYSTEM\n\nCheck generator output voltage against limits."),
    ("fuel", "3.0 FUEL SYSTEM\n\nInspect fuel lines for chafing."),
    ("env", "4.0 ENVIRONMENTAL CONTROL\n\nCheck pack valve operation."),
]


def _index():
    chunks = []
    for doc_id, text in DOCS:
        chunks += chunk_text(doc_id, text)
    return BM25Index(chunks)


def test_answerable_case_goes_to_human(tmp_path):
    index = _index()
    cid = index.search("hydraulic actuator leak", k=1)[0].chunk.chunk_id
    llm = MockLLM([
        json.dumps({"aircraft_type": "B737", "ata_chapter": "32", "component": "hydraulic actuator",
                    "symptom": "fluid leak", "severity": "medium"}),
        json.dumps({"steps": [{"order": 1, "action": "Inspect actuator seals for leak evidence",
                               "evidence_ids": [cid]}], "missing": None}),
        json.dumps({"supported": True, "reason": "stated in evidence"}),
    ])
    graph = build_graph(llm, index, AuditLog(tmp_path / "a.jsonl"))
    state = graph.invoke({"run_id": "t1", "text": "hydraulic actuator fluid leak on B737"})
    assert state["status"] == "pending_approval"


def test_hallucinated_citation_is_dropped_and_abstains(tmp_path):
    llm = MockLLM([
        json.dumps({"aircraft_type": "B737", "ata_chapter": "32", "component": "hydraulic actuator",
                    "symptom": "fluid leak", "severity": "low"}),
        json.dumps({"steps": [{"order": 1, "action": "Do something", "evidence_ids": ["made:up:id"]}],
                    "missing": None}),
    ])
    graph = build_graph(llm, _index(), AuditLog(tmp_path / "a.jsonl"))
    state = graph.invoke({"run_id": "t2", "text": "hydraulic actuator fluid leak on B737"})
    assert state["status"] == "abstained"
