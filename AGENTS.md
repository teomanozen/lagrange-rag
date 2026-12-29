# Lagrange Logistics RAG

_Project instructions for coding agents (read by Claude Code and Antigravity). Working notes and the full roadmap: notes/PLAN.md; question categories: notes/test-kategorileri.md._

A RAG assistant over the internal documents of Lagrange Logistics, a fictional Earth–Moon–Mars
cargo company. Python + Gradio + ChromaDB + LiteLLM. The point of the project is measurement:
the contribution of each retrieval component (LLM chunking, query rewrite, rerank, type routing)
is measured with an ablation study on a designed test set. The scientific side is the focus,
not UI polish. This is a portfolio/CV project for an AI engineer role.

## How to work with the user

- Talk to the user in **Turkish**. All code, comments, prompts, documents and README are in **English**.
- The user wants to **understand** the code, not just get it working. Before a non-trivial change,
  say what you will change and why; after it, explain the change briefly. Prefer small diffs over
  rewrites. Keep the original course code (ingest/answer/eval/evaluator/app) recognisable.
- Be concise, honest, and push back when something is a bad idea. Say "I don't know" rather than guess.
- Brief parenthetical explanations of technical terms are welcome; don't overdo them.
- Do not create new markdown files unless asked. Do not rewrite files the user did not ask about.
- At the end of each phase or after an important decision, remind the user to update `notes/PLAN.md`
  (and offer to do it).
- Commit straight to `master`: this project needs no feature branches or PRs. Commit once at the end of the day, when the user closes it, not after every step.

## Repository layout

```
knowledge-base/          # 65 generated docs, folder name = doc type. FROZEN: do not edit by hand
world/world.yaml         # single source of truth: company, people, clients, incidents, traps (v0.3)
world/doc_plan.yaml      # which document states which facts; notes, forbid lists
world/audit_report.md    # last LLM audit of the knowledge base
generator/generate.py    # builds knowledge-base/ from world + plan; --check, --audit
generator/build_tests.py # builds evaluation/tests.jsonl (49 traps + 55 direct_fact)
implementation/ingest.py # LLM chunking (headline + summary + original text) or --strategy fixed -> Chroma
implementation/answer.py # query rewrite (with history), dual retrieval, merge, LLM rerank, answer
evaluation/test.py       # TestQuestion + load_tests(path)
evaluation/run.py        # runs one row of notes/deney-tablosu.csv on all tests, saves evaluation/results/*.json, then draws it next to the two before it
evaluation/check_judge.py # scores answers with a known right score; run it after changing the judge prompt
evaluation/plot.py       # draws finished runs from the saved results, no API calls -> evaluation/plots/*.png
evaluation/eval.py       # MRR, nDCG, keyword coverage, doc_recall, LLM-as-judge
evaluator.py             # Gradio evaluation dashboard
app.py                   # Gradio chat + retrieved context panel
notes/                   # user's Turkish working notes (PLAN.md, DENEY-RAPORU.md, test-kategorileri.md, terimler.md = glossary)
```

Run everything from the repo root with uv, as modules: `uv run python -m generator.generate --check`,
`uv run python -m implementation.ingest`, `uv run python -m evaluation.eval <row>`, `uv run evaluator.py`.

## Key design decisions (do not undo without discussing)

- **World first.** world.yaml holds the truth; documents are generated from it; test answers come
  from it. The RAG system only sees the documents. Traps are deliberate gaps between truth and
  documents (an outdated brochure, a report that omits a name, two similar names).
- **The knowledge base is frozen.** Any change goes world.yaml -> doc_plan.yaml -> regenerate ->
  `--check` (must be 0 problems) -> `--audit`.
- **8 question categories:** direct_fact, temporal, spanning, numerical, no_answer, disambiguation,
  conversational, context_override. Each tests a component; results are always read per category.
  See notes/test-kategorileri.md.
- **Hitchhiker's Guide nods are short only** (42 kg limit, Towel Policy, "Don't Panic", FAQ answer 41).
  No characters, places or quotes: the model knows that universe and would answer from memory.
- **Not in scope:** audio, analytics/logging, personas (replaced by the type routing experiment),
  5 providers / factory pattern, LangChain, code generation.

## Current state

- Phase 1 (world + knowledge base) done: 65 docs, check 0 problems, audit clean (remaining findings
  are harmless, listed under Limitations in notes/PLAN.md).
- Phase 2 (test set) done: evaluation/tests.jsonl, 104 questions.
- Phase 3 (core fixes) in progress. Done in answer.py / eval.py / test.py:
  history is passed through fetch_context -> rewrite_query and from eval.py (needed for the
  conversational category); `load_tests(path)` fixed; USE_REWRITE / USE_RERANK switches (env vars,
  default on); doc_recall metric; no_answer skipped in retrieval metrics; "Insurellm" renamed.
  app.py and evaluator.py renamed. Still to do: first ingest run on the Lagrange knowledge base.
- The RAG code (implementation/, evaluation/eval.py, evaluator.py, app.py) comes from the user's LLM
  engineering course (week 5, the Insurellm example in ../llm_engineering/week5). It was copied into
  this repo with the Phase 3 changes applied; the course folder is only a reference now.

## Next steps

1. Ingest the knowledge base, run a few single questions with `evaluation.eval <row>`
   (row 13 = C2, a conversational question: check that the rewrite resolves "she").
2. Phase 4: baseline. RAG off (answer without retrieval) and simple chunking (fixed size + overlap,
   to be added to ingest.py as a second strategy, stored in its own collection).
3. Phase 5: ablation, cumulative and leave-one-out tables, per-category chart; type routing
   (LLM predicts doc types, Chroma `where` filter) with router accuracy from `doc_types`.
   Run the LLM judge 2–3 times and average. Save each run to evaluation/results/<config>_<date>.json.
4. Phase 6: Gradio tabs (Chat, Knowledge Base, Evaluation), provider/model dropdown, RAG-off switch.
5. Phase 7: README (architecture, data pipeline, ablation tables, Limitations), CV bullets with real numbers.

## Practical details

**Environment (.env):** `OPENAI_API_KEY`; `GENERATOR_MODEL` and `AUDIT_MODEL` (generator.py; last good
run: gpt-5.4-mini for generation, gpt-5.4 for audit); `TEMPLATE_KB_PATH` (Insurellm knowledge base,
used only as structural templates by the generator); `USE_REWRITE` / `USE_RERANK` (answer.py, default on).
Model names are hard-coded in several files: answer.py (`MODEL`, used for rewrite,
rerank and the answer), ingest.py (`MODEL`, chunking), eval.py (`MODEL`, the judge). Keep the judge
different from (and ideally stronger than) the answering model. Check with the user before changing models.

**Cost and run time:** ingest makes one LLM call per document (65) plus embeddings. A full answer
evaluation makes roughly 4 LLM calls per question (rewrite, rerank, answer, judge), ~400 calls for
104 questions, and the plan is to repeat it 2–3 times per configuration. Tell the user before
starting a full run; test on single rows (`evaluation.eval <row>`) first.

**Test set:** `evaluation/tests.jsonl` is generated by `generator/build_tests.py`; regenerate it, do
not edit it by hand. Questions carry `history` (conversational), `source_docs` (used by doc_recall),
`confusers` (for error analysis: did a wrong answer retrieve a confuser or nothing?) and `doc_types`
(type routing accuracy). no_answer questions have no keywords and are skipped in retrieval metrics.

**Knowledge base documents** start with YAML front matter (`title`, `date`, `type`). `type` equals the
folder name and is also stored by ingest as chunk metadata, which type routing will filter on.
`date` is the hook for temporal handling (preferring newer documents).

**Vector store:** `preprocessed_db/`, collections `docs` (LLM chunks) and `docs_fixed` (R02). An ingest run rebuilds only its own.
For the simple-chunking baseline use a separate collection (or directory) so both can be compared
without re-ingesting.

**app.py:** already passes chat history to `answer_question`. Still to do: show `Path(source).name`
instead of the absolute path in the context panel; add tabs (the chat block goes into a
`gr.Tab("Chat")`). Pin the Gradio version
in pyproject.toml: `gr.Chatbot(type="messages", show_copy_button=...)` may differ between versions.

**evaluator.py:** to embed it as a tab in app.py, move the `gr.Blocks` body out of `main()` into a
`build_ui()` function without changing its logic. It does not display the new `doc_recall` metric
yet; add it next to MRR / nDCG / coverage. Its per-category bar charts are the basis for the
per-category analysis.

## Records for the final report

The user will write a report (README + a longer write-up) at the end, so keep a trail:
- Save every evaluation run to `evaluation/results/<config>_<YYYY-MM-DD>.json` with the configuration
  (USE_REWRITE, USE_RERANK, chunking strategy, routing on/off, FINAL_K), the model names (answer, judge,
  embedding), per-question results and per-category averages. Never overwrite earlier runs.
- Log decisions, surprises and lessons in `notes/PLAN.md` as they happen (it is the decision log),
  and keep its Limitations draft up to date.

## Known code issues not yet fixed (fix only if they cause trouble)

- rerank: an LLM reply that skips, repeats or invents chunk ids can raise IndexError or drop chunks.
- ingest: all chunks are embedded in one API call; `original_text` is not verified against the source;
  `source` metadata is an absolute path.
- Embeddings are hard-wired to the OpenAI client (text-embedding-3-large).
- eval.py: the judge model is set in code; `evaluate_retrieval`'s k is not passed to fetch_context.