"""Run one experiment from the experiment table on the whole test set and save the results.

    uv run python -m evaluation.run R03 --limit 5    # try the first 5 questions
    uv run python -m evaluation.run R03              # finish the rest

The settings come from the experiment's row in notes/deney-tablosu.csv, so the table and the run
cannot disagree. Every question is saved as soon as it is scored: if the run stops, the same
command continues where it left off. A finished run is drawn next to the experiments before it.
"""

import argparse
import csv
import hashlib
import json
import sys
import time
from datetime import date
from pathlib import Path

from evaluation import eval as evaluation
from evaluation import plot
from evaluation.test import load_tests
from implementation import answer, ingest, usage

ROOT = Path(__file__).parent.parent
TABLE = ROOT / "notes" / "deney-tablosu.csv"
RESULTS = Path(__file__).parent / "results"

# A change in any of these files changes the scores, so an unfinished run is not continued after one
SCORED_FILES = ["implementation/answer.py", "evaluation/eval.py", "evaluation/tests.jsonl"]

RETRIEVAL_METRICS = ["mrr", "ndcg", "keyword_coverage", "doc_recall"]
ANSWER_METRICS = ["accuracy", "completeness", "relevance"]


def read_table():
    with open(TABLE, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_table(rows):
    with open(TABLE, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def open_collection(row):
    """Return the chunks that were split the way this experiment needs."""
    strategy = row["chunk_strategy"]
    name = ingest.COLLECTIONS[strategy]
    if name not in [collection.name for collection in answer.chroma.list_collections()]:
        sys.exit(f"{row['run_id']}: no chunks yet, first run: uv run python -m implementation.ingest --strategy {strategy}")
    return answer.chroma.get_collection(name)


def check_supported(row):
    """Stop if the code cannot run this experiment yet, or if the row and the code disagree."""
    use_rag = row["use_rag"] == "1"
    if use_rag and row["chunk_strategy"] not in ingest.COLLECTIONS:
        sys.exit(f"{row['run_id']}: '{row['chunk_strategy']}' chunking is not implemented yet")
    if row["use_routing"] != "0":
        sys.exit(f"{row['run_id']}: type routing is not implemented yet")

    in_code = {
        "answer_model": answer.MODEL,
        "judge_model": evaluation.MODEL,
    }
    if use_rag:
        in_code |= {
            "embedding_model": answer.embedding_model,
            "retrieval_k": str(answer.RETRIEVAL_K),
            "n_chunks": str(open_collection(row).count()),
        }
    wrong = [f"  {name}: table {row[name]}, code {value}" for name, value in in_code.items() if row[name] != value]
    if wrong:
        sys.exit(f"{row['run_id']}: the table and the code disagree\n" + "\n".join(wrong))


def make_settings(row):
    names = ["run_id", "config_name", "use_rag", "chunk_strategy", "chunk_size", "ingest_id", "n_chunks",
             "embedding_model", "chunk_model", "answer_model", "judge_model", "use_rewrite", "use_rerank",
             "use_routing", "use_date", "retrieval_k", "final_k"]
    code = b"".join((ROOT / name).read_bytes() for name in SCORED_FILES)
    return {name: row[name] for name in names} | {"code_hash": hashlib.sha256(code).hexdigest()[:12]}


def open_run(settings, total):
    """Return the unfinished run with the same settings, or start a new file. Finished runs are never touched."""
    name = settings["config_name"]
    for path in sorted(RESULTS.glob(f"{name}_20*.json")):
        run = json.loads(path.read_text(encoding="utf-8"))
        if run["settings"] == settings and len(run["questions"]) < total:
            return path, run

    path = RESULTS / f"{name}_{date.today()}.json"
    number = 2
    while path.exists():
        path = RESULTS / f"{name}_{date.today()}-{number}.json"
        number += 1
    return path, {"settings": settings, "questions": []}


def save_run(path, run):
    RESULTS.mkdir(exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(run, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


def run_question(index, test):
    """Answer one question, score it and return everything needed to study it later."""
    usage.take()  # start counting from zero
    start = time.perf_counter()
    generated_answer, chunks = answer.answer_question(test.question, test.history)
    latency = time.perf_counter() - start
    system_calls = usage.take()

    scores = evaluation.judge_answer(test, generated_answer)
    judge_calls = usage.take()

    sources = ["/".join(Path(chunk.metadata["source"]).parts[-2:]) for chunk in chunks]
    result = {
        "row": index,
        "id": test.id,
        "category": test.category,
        "question": test.question,
        "reference_answer": test.reference_answer,
        "generated_answer": generated_answer,
        "feedback": scores.feedback,
        "accuracy": scores.accuracy,
        "completeness": scores.completeness,
        "relevance": scores.relevance,
        "retrieved": sources,
        "confuser_retrieved": any(source in test.confusers for source in sources),
        "latency_s": round(latency, 2),
        "system_cost_usd": sum(call["cost"] or 0 for call in system_calls),
        "judge_cost_usd": sum(call["cost"] or 0 for call in judge_calls),
    }
    # no_answer questions have nothing to find and without RAG there is no search: no retrieval scores
    scored = test.keywords and answer.USE_RAG
    retrieval = evaluation.evaluate_retrieval(test, retrieved_docs=chunks) if scored else None
    for name in RETRIEVAL_METRICS:
        result[name] = getattr(retrieval, name) if retrieval else None
    return result


def average(results, name):
    values = [result[name] for result in results if result[name] is not None]
    return sum(values) / len(values) if values else None


def print_summary(results):
    def line(label, group):
        cells = [average(group, name) for name in RETRIEVAL_METRICS + ANSWER_METRICS]
        print(f"{label:<18}{len(group):>4}" + "".join(f"{'-' if c is None else format(c, '.2f'):>10}" for c in cells))

    print(f"\n{'Category':<18}{'n':>4}" + "".join(
        f"{name:>10}" for name in ["MRR", "nDCG", "Keyword%", "DocRec%", "Accuracy", "Complete", "Relevance"]))
    for category in dict.fromkeys(result["category"] for result in results):
        line(category, [result for result in results if result["category"] == category])
    line("ALL", results)

    system, judge = (sum(result[name] for result in results) for name in ["system_cost_usd", "judge_cost_usd"])
    print(f"\nCost: system ${system:.4f} + judge ${judge:.4f} = ${system + judge:.4f}")
    print(f"Average answer time: {average(results, 'latency_s'):.1f} s")


def fill_table(run_id, path, results):
    """Write the averages into the experiment's row and return True. A row that already has scores is left alone."""
    rows = read_table()
    row = next(row for row in rows if row["run_id"] == run_id)
    if row["accuracy_5"]:
        print(f"{run_id} already has scores in the table, so the table was not changed.")
        return False

    def cell(name, digits):
        value = average(results, name)
        return "" if value is None else f"{value:.{digits}f}"  # empty: not measured, which is not the same as 0

    row.update({
        "date": str(date.today()),
        "mrr": cell("mrr", 3),
        "ndcg": cell("ndcg", 3),
        "keyword_coverage_pct": cell("keyword_coverage", 1),
        "doc_recall_pct": cell("doc_recall", 1),
        "accuracy_5": f"{average(results, 'accuracy'):.2f}",
        "completeness_5": f"{average(results, 'completeness'):.2f}",
        "relevance_5": f"{average(results, 'relevance'):.2f}",
        "avg_latency_s": f"{average(results, 'latency_s'):.1f}",
        "system_cost_usd": f"{sum(result['system_cost_usd'] for result in results):.4f}",
        "judge_cost_usd": f"{sum(result['judge_cost_usd'] for result in results):.4f}",
        "judge_runs": "1",
        "results_json": path.relative_to(ROOT).as_posix(),
    })
    write_table(rows)
    print(f"{run_id} filled in {TABLE.relative_to(ROOT)}")
    return True


def main():
    parser = argparse.ArgumentParser(description="Run one experiment on the test set")
    parser.add_argument("run_id", help="run_id in notes/deney-tablosu.csv, e.g. R03")
    parser.add_argument("--limit", type=int, help="stop after this many questions in total")
    args = parser.parse_args()

    row = next((row for row in read_table() if row["run_id"] == args.run_id), None)
    if row is None:
        sys.exit(f"{args.run_id} is not in {TABLE.relative_to(ROOT)}")
    check_supported(row)
    answer.USE_RAG = row["use_rag"] == "1"
    if answer.USE_RAG:
        answer.collection = open_collection(row)
    answer.USE_REWRITE = row["use_rewrite"] == "1"
    answer.USE_RERANK = row["use_rerank"] == "1"
    answer.USE_DATE = row["use_date"] == "1"
    answer.FINAL_K = int(row["final_k"])

    tests = load_tests()
    path, run = open_run(make_settings(row), len(tests))
    results = run["questions"]
    todo = list(enumerate(tests))[len(results):args.limit]
    print(f"{args.run_id} ({row['config_name']}): rag={row['use_rag']} rewrite={row['use_rewrite']} rerank={row['use_rerank']} date={row['use_date']} chunks={row['final_k']}")
    print(f"{len(results)} of {len(tests)} questions already done, {len(todo)} to run now\n")

    for index, test in todo:
        result = run_question(index, test)
        results.append(result)
        save_run(path, run)
        recall = "   -" if result["doc_recall"] is None else f"{result['doc_recall']:3.0f}%"
        print(f"{len(results):>3}/{len(tests)}  {test.id:<9}{test.category:<17}"
              f"accuracy {result['accuracy']:.0f}  doc recall {recall}  {test.question[:60]}")

    if results:
        print_summary(results)
        print(f"Saved: {path.relative_to(ROOT)}")
    if len(results) == len(tests):
        if fill_table(args.run_id, path, results):
            plot.show(plot.with_previous(args.run_id))
    else:
        print(f"Not finished: {len(tests) - len(results)} questions left. Run the same command without --limit.")


if __name__ == "__main__":
    main()
