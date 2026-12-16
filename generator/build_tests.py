"""
Build evaluation/tests.jsonl from world.yaml and doc_plan.yaml.

Two sources of questions:
  1. Traps (world.yaml -> traps): copied as they are (49 questions, 7 categories).
  2. direct_fact: generated from structured records (people, contracts, incidents) with fixed
     templates. No LLM is used, so the set is reproducible and every reference answer comes
     straight from world.yaml.

Every question is validated against the frozen knowledge base: a question whose keywords do
not all appear in its source documents is dropped and reported (a question without an answer
in the documents would measure a data error, not a RAG error).

Usage (from the repo root):
    uv run python -m generator.build_tests
"""

import json
from collections import Counter

import yaml

from generator.generate import WORLD_PATH, KNOWLEDGE_BASE_PATH, ROOT, load_plan

OUTPUT_PATH = ROOT / "evaluation" / "tests.jsonl"


def find_doc(entries, doc_type, fact):
    """Path of the document of this type whose plan lists exactly this fact pointer."""
    for doc in entries:
        if doc["type"] == doc_type and fact in doc.get("facts", []):
            return doc["path"]
    return None


def question(qid, category, text, answer, keywords, source_doc, doc_type):
    return {
        "id": qid,
        "question": text,
        "keywords": keywords,
        "reference_answer": answer,
        "category": category,
        "source_docs": [source_doc],
        "confusers": [],
        "doc_types": [doc_type],
    }


def direct_fact_questions(world, entries):
    """
    Template questions from structured records.

    To keep the set balanced and close to 60 questions, each record contributes a fixed
    subset of attributes instead of every possible question:
      people     -> one question each, rotating through role / team / join year
      contracts  -> signatory, account manager, term (fee is skipped: several traps already use it)
      incidents  -> severity and the people involved
    """
    out = []

    # People: rotate the attribute so the set covers all three without tripling in size
    for n, p in enumerate(world["people"]):
        path = find_doc(entries, "employees", f"people: {p['name']}")
        if not path:
            continue
        role = p["role"].split(" (")[0]
        year = str(p["joined"])[:4]
        kind = n % 3
        if kind == 0:
            out.append(question(f"DF-P{n:02d}", "direct_fact", f"What is {p['name']}'s role at Lagrange?",
                                f"{p['name']} is {role}.", [p["name"], role], path, "employees"))
        elif kind == 1:
            out.append(question(f"DF-P{n:02d}", "direct_fact", f"Which team does {p['name']} belong to?",
                                f"{p['name']} is in {p['team']}.", [p["name"], p["team"]], path, "employees"))
        else:
            out.append(question(f"DF-P{n:02d}", "direct_fact", f"In which year did {p['name']} join Lagrange?",
                                f"{p['name']} joined in {year}.", [p["name"], year], path, "employees"))

    # Contracts
    for n, c in enumerate(world["clients"]):
        path = find_doc(entries, "contracts", f"clients: {c['id']}")
        if not path:
            continue
        name = c["client"]
        signer = c["signed_by_lagrange"].split(" (")[0]
        out.append(question(f"DF-C{n:02d}a", "direct_fact", f"Who signed the {name} contract on behalf of Lagrange?",
                            f"{signer} signed the {name} contract ({c['id']}) for Lagrange.", [signer, name], path, "contracts"))
        out.append(question(f"DF-C{n:02d}b", "direct_fact", f"Who is the Lagrange account manager for {name}?",
                            f"{c['account_manager']} manages the {name} account.", [c["account_manager"], name], path, "contracts"))
        out.append(question(f"DF-C{n:02d}c", "direct_fact", f"How long is the {name} contract?",
                            f"The {name} contract runs for {c['term_months']} months.", [str(c["term_months"]), name], path, "contracts"))

    # Incidents
    for n, i in enumerate(world["incidents"]):
        path = find_doc(entries, "incidents", f"incidents: {i['id']}")
        if not path:
            continue
        sev = i["severity"].split(" ")[0]
        out.append(question(f"DF-I{n:02d}a", "direct_fact", f"What severity was {i['id']}?",
                            f"{i['id']} was {sev}.", [i["id"], sev], path, "incidents"))
        people = i.get("people", [])
        if people:
            out.append(question(f"DF-I{n:02d}b", "direct_fact", f"Who was involved in {i['id']}?",
                                f"{' and '.join(people)} were involved in {i['id']}.", [i["id"]] + people, path, "incidents"))
    return out


def trap_questions(world):
    """Traps already have the TestQuestion fields; only defaults are filled in."""
    out = []
    for t in world["traps"]:
        q = {k: t.get(k) for k in ["id", "question", "keywords", "reference_answer", "category",
                                   "source_docs", "confusers", "doc_types"]}
        if t.get("history"):
            q["history"] = t["history"]
        out.append(q)
    return out


def remove_overlaps(direct, traps):
    """Drop a direct_fact question that asks for the same answer about the same entity as a trap."""
    trap_keys = {frozenset(k.lower() for k in t["keywords"]) for t in traps}
    return [q for q in direct if frozenset(k.lower() for k in q["keywords"]) not in trap_keys]


def validate(questions):
    """Keep only questions whose keywords all appear in their source documents."""
    kept, dropped = [], []
    for q in questions:
        texts = []
        for path in q["source_docs"]:
            p = KNOWLEDGE_BASE_PATH / path
            texts.append(p.read_text(encoding="utf-8").lower() if p.exists() else "")
        missing = [kw for kw in q["keywords"] if not any(kw.lower() in t for t in texts)]
        (dropped if missing else kept).append((q, missing))
    for q, missing in dropped:
        print(f"  dropped {q['id']}: {missing} not found in {q['source_docs']}")
    return [q for q, _ in kept]


if __name__ == "__main__":
    with open(WORLD_PATH, "r", encoding="utf-8") as f:
        world = yaml.safe_load(f)
    entries = load_plan()

    traps = trap_questions(world)
    direct = remove_overlaps(direct_fact_questions(world, entries), traps)
    questions = validate(traps + direct)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        for q in questions:
            f.write(json.dumps(q, ensure_ascii=False) + "\n")

    counts = Counter(q["category"] for q in questions)
    print(f"Wrote {len(questions)} questions to {OUTPUT_PATH}")
    for category, n in sorted(counts.items(), key=lambda x: -x[1]):
        print(f"  {category:18} {n}")