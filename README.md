# MROPilot: Evidence-Grounded Maintenance Copilot for Aircraft MRO

> An agentic AI system that turns a defect report into a cited, auditable troubleshooting plan, and refuses to answer when the evidence isn't there.

**Status:** 🚧 Early scaffold (Phases 0-5 baseline) | **Data:** public + synthetic only | **License:** MIT

---

## 1. Problem

Aircraft maintenance, repair and overhaul (MRO) is document-heavy and safety-critical. A technician facing a defect has to cross-reference maintenance manuals, service bulletins, airworthiness directives and past defect history. Mistakes are costly, and every action must be traceable.

Generic LLM assistants fail here because they hallucinate procedures, cannot show where a step came from, and have no concept of "I don't know, escalate."

## 2. Goals

- Convert a free-text defect report into a structured troubleshooting plan.
- **Every step cites its source** (document, section, page or chunk ID).
- **Abstain** when retrieved evidence is insufficient, and escalate to a human.
- Require **human sign-off** before anything is marked as approved.
- Produce a full **audit trail** for every run.
- Measure everything with a proper **evaluation harness**.

### Non-goals
- Not a certified airworthiness tool. This is a research/portfolio prototype.
- No real proprietary manuals or customer data.
- Does not make autonomous release-to-service decisions.

## 3. Quickstart

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev,anthropic]"
pytest                                   # runs with a mock LLM, no API key needed

# real run
cp .env.example .env                     # fill in key + model name
export $(grep -v '^#' .env | xargs)
# put public PDFs/text (e.g. FAA handbooks) into data/raw/
python -m mropilot.ingestion.cli data/raw data/processed/index.json
uvicorn mropilot.api.main:app --reload
python evals/run_eval.py
```

> **Note:** BM25 scores are meaningless on a corpus of one or two tiny documents (IDF collapses), so the agent will abstain. Index a real corpus before judging behaviour.

API:
- `POST /runs` with `{"text": "<defect report>"}` returns a plan, decision and status
- `POST /runs/{id}/review` with `{"approve": true, "reviewer": "...", "reason": "..."}` records the human decision
- `GET /audit/verify` checks the hash chain of the audit log

## 4. System overview

```
Defect report (text / structured form)
        │
        ▼
┌───────────────────┐
│ Intake Agent      │  extract component, symptom, ATA chapter; flag missing fields
└─────────┬─────────┘
          ▼
┌───────────────────┐
│ Retrieval         │  BM25 today; hybrid + reranker planned
└─────────┬─────────┘
          ▼
┌───────────────────┐
│ Reasoning Agent   │  drafts steps, each bound to evidence IDs
└─────────┬─────────┘     (steps with unknown/no citations are dropped in code)
          ▼
┌───────────────────┐
│ Verifier          │  checks each step against its cited chunk
└─────────┬─────────┘
          ▼
   confidence gate ──── fail ───► Abstain + Escalate
          │ pass
          ▼
   Human approval (API) ──► Audit log
```

## 5. Key design decisions

1. **Citation-first generation.** Steps are generated *from* retrieved chunks. A step without a valid evidence ID is rejected in code, not by the model.
2. **Abstention as a feature.** The gate fails closed: any unsupported step, missing critical field or low coverage means abstain.
3. **Supersession handling.** Chunks carry `revision` and `superseded` metadata; superseded sources are excluded from retrieval by default.
4. **Prompt-injection defence.** Retrieved text and defect reports are treated as untrusted data and delimited. Approval is never granted by the model.
5. **Tamper-evident audit log.** Every intake, retrieval, reasoning, verification, gate and human decision is logged in a hash-chained JSONL file.

## 6. Repository structure

```
mropilot/
├── README.md
├── pyproject.toml
├── .env.example
├── docs/
├── data/
│   ├── raw/                  # public docs you download (gitignored)
│   ├── processed/            # built index (gitignored)
│   └── synthetic/            # defect reports for evals
├── src/mropilot/
│   ├── schemas.py
│   ├── llm.py                # provider-agnostic client + mock
│   ├── ingestion/            # chunker, CLI
│   ├── retrieval/            # BM25 index
│   ├── agents/               # intake, reasoning, verifier
│   ├── graph/                # LangGraph workflow
│   ├── guardrails/           # abstention gate
│   ├── audit/                # hash-chained log
│   └── api/                  # FastAPI app
├── evals/
│   └── run_eval.py
└── tests/
```

## 7. Data sources (public / synthetic)

| Source | Use |
|---|---|
| FAA Aviation Maintenance Technician Handbooks | Stand-in for maintenance manual content |
| FAA Airworthiness Directives and Advisory Circulars | Regulatory documents, cross-references |
| NASA ASRS | Realistic free-text incident narratives |
| NTSB incident reports | Failure case narratives |
| Synthetic defect reports | Labelled evaluation set |

> Real OEM manuals are proprietary and are **not** used.

## 8. Evaluation plan

| Dimension | Metric | Target |
|---|---|---|
| Retrieval | Recall@k, MRR on gold evidence | TBD |
| Faithfulness | % steps supported by cited chunk | TBD |
| Citation accuracy | % citations pointing to correct source | TBD |
| Abstention | Precision/recall of correct refusals | TBD (harness implemented) |
| Robustness | Success under injected text in documents | TBD |
| Efficiency | Cost and latency per defect | TBD |

Ablations planned: no reranker, no verifier, no abstention gate, hosted vs local model.

## 9. Roadmap

- [x] Scaffold: schemas, chunker, BM25 retrieval, agents, gate, audit log, API
- [x] Unit and workflow tests with a mock LLM
- [ ] Real corpus ingestion and first eval run
- [ ] Synthetic defect set (30-50 cases) with gold evidence labels
- [ ] Hybrid retrieval (embeddings + reranker)
- [ ] Calibrate gate thresholds, add stemming to coverage check
- [ ] Prompt-injection assertions in tests
- [ ] Human approval UI and persistent run storage
- [ ] Full eval, ablations, failure-mode write-up
- [ ] Demo deployment and walkthrough video

## 10. Known limitations

- Gate thresholds are placeholders pending calibration.
- Coverage check is crude term overlap (no stemming).
- Runs are held in memory; no UI yet.
- Public handbooks are far simpler than real OEM manuals.
- Not validated by licensed maintenance engineers.

## 11. Disclaimer

Independent portfolio project. Not affiliated with or endorsed by any aerospace company. Not for operational use. Outputs must never be used for real maintenance decisions.
