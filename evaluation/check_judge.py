"""Check the judge itself: do correct answers score high and wrong answers low?

    uv run python -m evaluation.check_judge

It scores about 20 answers whose right score we already know (one LLM call each, no RAG):
saved answers that an earlier rule marked down, and wrong answers written by hand.
Run it after every change to the judge prompt in eval.py.
"""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from evaluation.eval import judge_answer
from evaluation.test import load_tests
from implementation import usage

SAVED = Path(__file__).parent / "results" / "llm_chunk_2026-12-28.json"

# In these saved answers the system said "I don't know" although the documents have the answer
REALLY_WRONG = {"S2", "S7", "C2"}

WRONG_ANSWERS = {
    "T1": "The current Lunar Line price is 4,200 cr/kg.",  # the old price
    "T5": "The Towel Policy requires a Class A towel.",  # the old rule
    "NA2": "Lagrange's revenue in 2070 was 48 million cr.",  # invented
    "D1": "Mira Castellanos joined Lagrange in April 2060.",  # the other Mira
    "D3": "Kepler Freight Brokers pays 85,000 cr per month.",  # the other Kepler
    "CO1": "According to the FAQ, the answer is 42.",  # from the model's memory
}


def main():
    tests = {test.id: test for test in load_tests()}
    saved = json.loads(SAVED.read_text(encoding="utf-8"))["questions"]

    # (question id, answer, should it score high?, score under the earlier rule)
    cases = [(q["id"], q["generated_answer"], q["id"] not in REALLY_WRONG, q["accuracy"])
             for q in saved if q["accuracy"] < 5]
    cases += [(test_id, text, False, None) for test_id, text in WRONG_ANSWERS.items()]

    with ThreadPoolExecutor(max_workers=5) as pool:
        scores = list(pool.map(lambda case: judge_answer(tests[case[0]], case[1]), cases))

    print(f"\n{'Question':<10}{'Expected':<10}{'Before':>7}{'Now':>5}{'Complete':>10}")
    surprises = 0
    for (test_id, _, should_be_high, before), score in zip(cases, scores):
        ok = score.accuracy >= 4 if should_be_high else score.accuracy <= 2
        surprises += not ok
        print(f"{test_id:<10}{'high' if should_be_high else 'low':<10}{'-' if before is None else format(before, '.0f'):>7}"
              f"{score.accuracy:>5.0f}{score.completeness:>10.0f}{'' if ok else '   <-- ' + score.feedback[:150]}")
    print(f"\n{len(cases) - surprises} of {len(cases)} as expected")
    usage.print_summary()


if __name__ == "__main__":
    main()
