# Lagrange Logistics RAG

A question-answering assistant over the internal documents of a fictional space cargo company, built to answer one question: **which parts of a RAG system are worth their cost?**

I added the usual components one at a time and measured each on the same 104 questions. The most useful result was a negative one: sending the model 10 chunks instead of 3 did as well as query rewriting plus LLM reranking, at about 40% of the cost.

The company is invented on purpose. No model can know it from training, so a right answer has to come from the documents. With retrieval switched off, the model gets 6 of 104 right, all of them questions where "we don't have that information" is the right answer.

## Results

Correct = the LLM judge gave accuracy 4 or 5 out of 5. Cost covers the assistant only, not the judge.

| Run | System | Chunks sent | Correct (of 104) | Needed documents found | Cost per 1,000 questions | Time per answer |
| --- | --- | :---: | :---: | :---: | :---: | :---: |
| R01 | No retrieval | 0 | 6 | – | $0.11 | 1.3 s |
| R02 | Fixed-size chunks + vector search | 3 | 84 | 85% | $0.15 | 1.4 s |
| R03 | Chunks split by an LLM | 3 | 86 | 86% | $0.18 | 1.3 s |
| R04 | R03 + query rewrite | 3 | 87 | 88% | $0.23 | 2.3 s |
| R05 | R04 + LLM rerank | 3 | 98 | 98% | $1.06 | 3.5 s |
| K10 | R03 with more chunks | 10 | 100 | 96% | $0.41 | 1.3 s |
| **K10D** | **K10 + document dates (final system)** | **10** | **100** | **96%** | **$0.44** | **1.1 s** |

What each step was worth:

| Step | Effect | Verdict |
| --- | --- | --- |
| Retrieval | 6 → 84 | Essential |
| LLM chunking instead of fixed size | 84 → 86; 8 questions better, 6 worse | No measurable gain (sign test p = 0.79) |
| Query rewrite | 86 → 87; follow-up questions 3 → 5 of 8 | Helps follow-ups, no measurable gain overall |
| LLM rerank | 87 → 98; 12 better, 1 worse | Real gain (p = 0.003), but the most expensive step |
| 10 chunks instead of 3 | 86 → 100; 15 better, 1 worse | Real gain (p = 0.0005), and cheap |
| Document dates in the prompt | 100 → 100; questions with outdated documents 7 → 8 of 8 | Kept: almost free, aimed at a known error, not proven by one run |

![Accuracy, document recall and MRR per question category for R03, R04 and R05](evaluation/plots/R03_R04_R05.png)

The knowledge base has only 153 chunks, so 10 of them usually include the right one. In a much larger one they may not, and reranking could earn its cost.

## What I learned

- **Test components one at a time.** Query rewrite first changed nothing: its results were added after the first 20 and then cut off. Rerank even made one answer worse, because it was given the original question ("When did she join?") instead of the rewritten one. The right chunk went from 4th place to outside the top 10. After the fix it was 1st.
- **Check the judge too.** The first judge prompt took points from correct answers for leaving out details nobody asked for. I read the 14 answers scored below 5: 11 were right. I rewrote the rules and checked them on 20 answers with a known right score, and all 20 matched.
- **A right answer does not prove that retrieval worked.** One question was right in K10 and wrong in K10D, although both got the same chunks. The chunk with the answer was missing both times, so the first answer was a lucky guess. That chunk never names its client, which is probably why the search misses it.
- **Averages hide the problem.** The final system scores 4.84 out of 5, yet 2 of the 8 questions that combine several documents still fail.

## How it works

```mermaid
flowchart LR
    subgraph Build["Once: build the index"]
        D[65 Markdown documents] --> S[LLM splits each one<br/>headline + summary + text]
        S --> E[Embeddings]
        E --> C[(ChromaDB<br/>153 chunks with source, type, date)]
    end
    Q[Question] -.-> W[Query rewrite<br/>off by default]
    Q --> V[Vector search<br/>top 20]
    W -.-> V
    C --> V
    V -.-> R[LLM rerank<br/>off by default]
    V --> K[Keep 10 chunks]
    R -.-> K
    K --> A[LLM answers<br/>newer document wins a conflict]
```

Models: `gpt-5.4-nano` for chunking, rewriting, reranking and answering, `gpt-5.4-mini` as the judge, `text-embedding-3-large` for embeddings.

### Synthetic data with planted traps

`world/world.yaml` is the single source of truth: people, prices, contracts, incidents. The documents are generated from it, and so are the test answers. Automated checks confirm that every needed fact is present and every forbidden one is absent, and an LLM audit looks for contradictions.

One lesson from this step: when the model had to look facts up in the full world file itself, the checks found 41 problems. When code looked them up and put the labelled values in the prompt, they found 0.

### Test set

| Category | Questions | What makes it hard | Final system |
| --- | :---: | --- | :---: |
| `direct_fact` | 55 | Nothing, this is the baseline | 54 |
| `temporal` | 8 | An outdated document says something else | 8 |
| `spanning` | 8 | The answer needs two or three documents | 6 |
| `no_answer` | 8 | The answer is not in the documents | 8 |
| `conversational` | 8 | "When did she join?" depends on earlier messages | 7 |
| `numerical` | 6 | The right cell of a table | 6 |
| `disambiguation` | 6 | Two people or products with similar names | 6 |
| `context_override` | 5 | Company rules differ from the real world | 5 |

## Limitations

- **Small and synthetic.** Finding the right text among 65 documents is easier than in a real company wiki.
- **No separate test set.** I chose the final system on the same 104 questions that I report. Results on new questions could be lower.
- **One run per configuration.** The LLM judge and the answers vary a little between runs, so differences of one or two questions mean nothing.
- **The judge does not see the documents.** It catches an invented detail only if that contradicts the reference answer. It also comes from the same vendor as the answering model.
- **Few questions per category.** With 5 to 8 trap questions in each, read category results as hints.
- **Follow-up questions.** Rewrite is off, so the search does not see the conversation. One of the 8 follow-up questions fails for this reason.

## What I would try next

1. **Two-step search** for questions that need several documents: first "who is the largest client?", then "who manages that client?".
2. **The document title at the top of every chunk**, so that a signature block says whose contract it is.
3. **Query rewrite with 10 chunks**, to fix the remaining follow-up question.

I designed type routing (an LLM picks which folders to search) but did not build it: few errors were left that it could fix.

## Run it

You need [uv](https://docs.astral.sh/uv/) and an OpenAI API key.

```bash
echo "OPENAI_API_KEY=your-key" > .env
uv run python -m implementation.ingest       # build the index once, about $0.04
uv run app.py                                # chat, with the retrieved chunks next to it
uv run python -m evaluation.eval 0           # score one test question
uv run python -m evaluation.run K10D         # run a whole experiment, about $0.13
```

The settings of each experiment are in `notes/deney-tablosu.csv`. LLM chunking can give a different number of chunks each time; `evaluation.run` stops if your index does not match the table. All eight full runs together cost about $1.

## Repository

| Path | Content |
| --- | --- |
| `knowledge-base/` | The 65 generated documents |
| `world/`, `generator/` | Source of truth, document plan, generation and checks |
| `implementation/` | Ingest and answering |
| `evaluation/` | Test set, metrics, judge, experiment runner, raw results and charts |
| `notes/` | Working notes and experiment log, in Turkish |

The starting code (ingest, answering, evaluation, UI) comes from the RAG example of Ed Donner's [LLM engineering course](https://github.com/ed-donner/llm_engineering) (MIT license, see `LICENSE-llm-engineering`). The fictional company, the trap questions, the experiments and the fixes described above are my additions.
