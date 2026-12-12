# MROPilot: Evidence-Grounded Maintenance Copilot for Aircraft MRO

> An agentic AI system that turns a defect report into a cited, auditable troubleshooting plan, and refuses to answer when the evidence isn't there.

**Status:** 🚧 In design | **Data:** public + synthetic only | **License:** MIT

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

## 3. System overview

```
Defect report (text / structured form)
        │
        ▼
┌───────────────────┐
│ Intake Agent      │  normalise, extract ATA chapter, component, symptom, severity
└─────────┬─────────┘
          ▼
┌───────────────────┐
│ Planner Agent     │  decomposes into diagnostic sub-questions
└─────────┬─────────┘
          ▼
┌───────────────────┐     ┌────────────────────────┐
│ Retrieval Agent   │◄───►│ Hybrid index           │
│ (tools)           │     │ BM25 + vectors + rerank│
└─────────┬─────────┘     └────────────────────────┘
          ▼
┌───────────────────┐
│ Reasoning Agent   │  drafts steps, each bound to evidence IDs
└─────────┬─────────┘
          ▼
┌───────────────────┐
│ Verifier / Critic │  checks citations, contradictions, unsupported claims
└─────────┬─────────┘
          ▼
   confidence gate ──── low ───► Abstain + Escalate
          │ high
          ▼
┌───────────────────┐
│ Human Approval UI │  approve / edit / reject, with reason
└─────────┬─────────┘
          ▼
   Audit log + final work-card draft
```

## 4. Agent roles

| Agent | Responsibility | Key tools |
|---|---|---|
| Intake | Parse defect, map to ATA chapter and component, flag missing fields | schema validator, ATA lookup |
| Planner | Break defect into diagnostic questions, decide retrieval strategy | none (pure reasoning) |
| Retrieval | Fetch evidence from manuals, bulletins, ADs, past defects | hybrid search, reranker, metadata filter |
| Reasoning | Compose ordered troubleshooting steps with citations | citation formatter |
| Verifier | Check each step against its cited chunk, detect contradictions | NLI/entailment check, rule checks |
| Orchestrator | State machine, retries, budget and loop limits | LangGraph state, tracer |

## 5. Data sources (public / synthetic)

| Source | Use |
|---|---|
| FAA Aviation Maintenance Technician Handbooks (public) | Stand-in for maintenance manual content |
| FAA Airworthiness Directives and Advisory Circulars | Regulatory documents, cross-references |
| NASA ASRS (Aviation Safety Reporting System) | Realistic free-text incident narratives |
| NTSB incident reports | Failure case narratives |
| Synthetic defect reports (LLM-generated, human-reviewed) | Labelled evaluation set |
| Synthetic "service bulletins" | Controlled conflict and supersession tests |

> Real OEM manuals are proprietary and are **not** used. Document the gap honestly in the write-up.

## 6. Tech stack (planned)

- **Language:** Python 3.11+
- **Orchestration:** LangGraph (state machine with checkpoints)
- **LLM layer:** provider-agnostic wrapper (hosted + local models)
- **Retrieval:** Qdrant or pgvector, BM25 (rank_bm25 or OpenSearch), cross-encoder reranker
- **Ingestion:** PyMuPDF / unstructured, section-aware chunking
- **Backend:** FastAPI
- **Storage:** PostgreSQL (audit log, runs), object store for documents
- **UI:** Streamlit or React for the approval workflow
- **Tracing:** OpenTelemetry + Langfuse (or similar)
- **Eval:** pytest + custom harness, Ragas-style metrics
- **Packaging:** Docker Compose

## 7. Key design decisions

1. **Citation-first generation.** Steps are generated *from* retrieved chunks, never from model memory. A step without an evidence ID is rejected.
2. **Abstention as a feature.** A confidence gate combines retrieval score, verifier agreement and coverage. Below threshold → "insufficient evidence", with what's missing.
3. **Supersession handling.** Document revisions and superseded bulletins are tracked in metadata so the agent prefers the latest valid source.
4. **Prompt-injection defence.** Retrieved text is treated as untrusted data. It is delimited, and tool permissions are never granted based on document content.
5. **Immutable audit log.** Every prompt, retrieval, tool call, verifier verdict and human decision is logged with a run ID.

## 8. Repository structure

```
mropilot/
├── README.md
├── docs/
│   ├── architecture.md
│   ├── data-sources.md
│   ├── threat-model.md
│   ├── eval-methodology.md
│   └── decisions/            # ADRs
├── data/
│   ├── raw/                  # downloaded public docs (gitignored)
│   ├── processed/
│   └── synthetic/            # defect reports + gold labels
├── src/mropilot/
│   ├── ingestion/            # parse, chunk, metadata, index
│   ├── retrieval/            # hybrid search, rerank, filters
│   ├── agents/               # intake, planner, reasoning, verifier
│   ├── graph/                # LangGraph workflow, state, gates
│   ├── guardrails/           # abstention, injection defence, schema checks
│   ├── audit/                # logging, run store
│   ├── api/                  # FastAPI routes
│   └── ui/                   # approval interface
├── evals/
│   ├── datasets/
│   ├── metrics/
│   ├── run_eval.py
│   └── reports/
├── tests/
├── docker-compose.yml
├── pyproject.toml
└── Makefile
```

## 9. Evaluation plan

| Dimension | Metric | Target |
|---|---|---|
| Retrieval | Recall@k, MRR on gold evidence | TBD |
| Faithfulness | % steps supported by cited chunk | TBD |
| Citation accuracy | % citations pointing to correct source | TBD |
| Abstention | Precision/recall of correct refusals on unanswerable cases | TBD |
| Task quality | Expert-rubric score of plans (1-5) | TBD |
| Robustness | Success under injected malicious text in documents | TBD |
| Efficiency | Cost and latency per defect | TBD |

**Test set design:** answerable cases, unanswerable cases (evidence removed), conflicting-source cases, superseded-document cases, and adversarial cases.

**Ablations:** no reranker, no verifier, no abstention gate, hosted vs local model.

## 10. Roadmap

- [ ] **Phase 0:** Scope, threat model, data inventory
- [ ] **Phase 1:** Ingestion pipeline and hybrid retrieval baseline
- [ ] **Phase 2:** Synthetic defect dataset with gold evidence labels
- [ ] **Phase 3:** Single-agent RAG baseline + first eval run
- [ ] **Phase 4:** Multi-agent workflow (planner, reasoning, verifier)
- [ ] **Phase 5:** Confidence gate, abstention, escalation
- [ ] **Phase 6:** Human approval UI and audit trail
- [ ] **Phase 7:** Full eval, ablations, failure-mode write-up
- [ ] **Phase 8:** Demo deployment and short walkthrough video

## 11. Known limitations (to be updated)

- Public handbooks are far simpler than real OEM manuals.
- Synthetic defects may not reflect real hangar language.
- Not validated by licensed maintenance engineers.

## 12. Disclaimer

Independent portfolio project. Not affiliated with or endorsed by any aerospace company. Not for operational use. Outputs must never be used for real maintenance decisions.
