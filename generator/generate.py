"""
Generate the Lagrange Logistics knowledge base from world.yaml + doc_plan.yaml.

Usage (from the repo root):
    uv run python -m generator.generate            # generate missing documents, then check
    uv run python -m generator.generate --force    # regenerate everything
    uv run python -m generator.generate --check    # only run the checks
    uv run python -m generator.generate --audit    # LLM audit for invented/contradicting facts
"""

import os
import sys
from pathlib import Path
from multiprocessing import Pool

import yaml
from dotenv import load_dotenv
from litellm import completion
from pydantic import BaseModel, Field
from tenacity import retry, wait_exponential, stop_after_attempt
from tqdm import tqdm


load_dotenv(override=True)

MODEL = os.getenv("GENERATOR_MODEL", "openai/gpt-5.4-mini")
ROOT = Path(__file__).parent.parent
WORLD_PATH = ROOT / "world" / "world.yaml"
PLAN_PATH = ROOT / "world" / "doc_plan.yaml"
KNOWLEDGE_BASE_PATH = ROOT / "knowledge-base"
# Insurellm knowledge base, used only as structural templates
TEMPLATE_PATH = Path(os.getenv("TEMPLATE_KB_PATH", ROOT.parent / "week5" / "knowledge-base"))

WORKERS = 3
wait = wait_exponential(multiplier=1, min=10, max=240)

# Defaults for groups whose entries don't name a template / sections themselves
DEFAULT_TEMPLATES = {
    "employees": "employees/Maxine Thompson.md",
    "contracts": "contracts/Contract with DriveSmart Insurance for Carllm.md",
}
DEFAULT_SECTIONS = {
    "incidents": ["Summary", "Timeline", "Impact", "Root cause", "Action items"],
    "meetings": ["Attendees", "Agenda", "Notes", "Decisions", "Action items"],
    "policies": ["Purpose", "Scope", "Policy", "Exceptions"],
}

SYSTEM_PROMPT = """
You write internal documents for Lagrange Logistics, a fictional Earth–Moon–Mars cargo company.
These documents form a company knowledge base that a chatbot will later be tested on.

Rules:
- State the facts you are given exactly (names, numbers, dates, IDs). Never change them.
- Include ONLY the facts listed for this document. The full world file is reference material:
  do not bring in other facts from it unless they are listed.
- Do not invent new people, clients, prices, dates, numbers or events.
  You may add generic, non-factual prose (process descriptions, polite boilerplate) to make it read naturally.
- Write as if the document date is "today". Never mention events after the document date.
- Tone: serious, corporate, internal documentation. Humour only where the facts themselves are funny.
- Output clean Markdown. Use tables where the facts are tabular.
"""


class GeneratedDoc(BaseModel):
    title: str = Field(description="The document title")
    content: str = Field(description="The full document body in Markdown, without the title heading")


def load_plan():
    """Flatten doc_plan.yaml into a list of entries, each tagged with its doc type (folder)."""
    with open(PLAN_PATH, "r", encoding="utf-8") as f:
        plan = yaml.safe_load(f)
    entries = []
    for doc_type, docs in plan.items():
        for doc in docs:
            doc = dict(doc)
            doc["type"] = doc_type
            doc.setdefault("template", DEFAULT_TEMPLATES.get(doc_type))
            doc.setdefault("sections", DEFAULT_SECTIONS.get(doc_type))
            entries.append(doc)
    return entries


def make_messages(doc, world_text, required=None):
    template_text = ""
    if doc.get("template"):
        template_text = (TEMPLATE_PATH / doc["template"]).read_text(encoding="utf-8")

    user_prompt = f"""
Document to write: {doc['path']}
Document type: {doc['type']}
Document date: {doc['date']}
Suggested title: {doc.get('title', '(choose a fitting title)')}

Facts this document must state (keys refer to the world file):
{yaml.safe_dump(doc['facts'], allow_unicode=True)}
"""
    if required:
        lines = "\n".join(f"- {label}: {value}" for label, value in required)
        user_prompt += (
            "\nThese values MUST appear verbatim in the document, each in the role given by its label "
            "(same spelling and number format, e.g. '940,000' not '940000'):\n"
            f"{lines}\n"
        )
    if doc.get("notes"):
        user_prompt += f"\nSpecial instructions (important):\n{doc['notes']}\n"
    if doc.get("forbid"):
        user_prompt += f"\nThese strings must NOT appear anywhere in the document: {doc['forbid']}\n"
    if doc.get("sections"):
        user_prompt += f"\nUse these sections: {doc['sections']}\n"
    if template_text:
        user_prompt += (
            "\nImitate the STRUCTURE and STYLE of this example document from another company. "
            "Do not copy its content:\n\n"
            f"<example>\n{template_text}\n</example>\n"
        )
    user_prompt += f"\nWorld file (reference):\n<world>\n{world_text}\n</world>\n"

    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]


@retry(wait=wait, stop=stop_after_attempt(5))
def generate_document(args):
    doc, world_text, required = args
    response = completion(model=MODEL, messages=make_messages(doc, world_text, required), response_format=GeneratedDoc)
    generated = GeneratedDoc.model_validate_json(response.choices[0].message.content)

    # Front matter carries the metadata the RAG system can use later (e.g. prefer newer documents)
    text = (
        f"---\ntitle: {generated.title}\ndate: {doc['date']}\ntype: {doc['type']}\n---\n\n"
        f"# {generated.title}\n\n{generated.content.strip()}\n"
    )
    out_path = KNOWLEDGE_BASE_PATH / doc["path"]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(text, encoding="utf-8")
    return doc["path"]


def generate_all(entries, force=False):
    # The trap index (questions + answers) must never reach the generator, or it could leak answers
    with open(WORLD_PATH, "r", encoding="utf-8") as f:
        world = yaml.safe_load(f)
    # Required values are computed from the full world (traps included) ...
    required = {d["path"]: required_values(d, world) for d in entries}
    # ... but the trap index itself (questions + answers) must never reach the generator
    world.pop("traps", None)
    world_text = yaml.safe_dump(world, allow_unicode=True, sort_keys=False)
    todo = [d for d in entries if force or not (KNOWLEDGE_BASE_PATH / d["path"]).exists()]
    print(f"{len(entries)} documents in plan, {len(todo)} to generate with {MODEL}")
    with Pool(processes=WORKERS) as pool:
        for _ in tqdm(pool.imap_unordered(generate_document, [(d, world_text, required[d["path"]]) for d in todo]), total=len(todo)):
            pass


def labeled_values(doc, world):
    """
    For one planned document, the values that MUST appear in it, each with a label saying
    what it is (e.g. ("signed for Lagrange by", "Martin Kovac")).

    The label matters for the generator: without it the model sees a bare list of names and
    may put them in the wrong role (an account manager written down as the client signatory).
    The check only needs the values; see expected_values().

    Only structured entities are covered, because their facts are short and exact:
      "people: <name>"     -> name, role, team, year joined
      "clients: <id>"      -> contract id, client, both signatories, account manager, term, fee
      "incidents: <id>"    -> incident id, severity, people involved
    The full record is expected only in the entity's own document type; elsewhere only the
    name or ID. A fact with extra text in parentheses is a partial reference and is skipped.
    """
    people = {p["name"]: p for p in world["people"]}
    clients = {c["id"]: c for c in world["clients"]}
    incidents = {i["id"]: i for i in world["incidents"]}
    pairs = []
    for fact in doc.get("facts", []):
        if not isinstance(fact, str) or "(" in fact or ":" not in fact:
            continue
        kind, key = (part.strip() for part in fact.split(":", 1))
        if kind == "people" and key in people:
            p = people[key]
            if doc["type"] == "employees":
                role = p["role"].split(" (")[0]  # "Senior Cargo Captain (Lunar Line)" -> "Senior Cargo Captain"
                pairs += [("name", p["name"]), ("role", role), ("team", p["team"]),
                          ("joined (year)", str(p["joined"])[:4])]
            else:
                pairs.append(("person mentioned", p["name"]))
        elif kind == "clients" and key in clients:
            c = clients[key]
            if doc["type"] == "contracts":
                signer = c["signed_by_lagrange"].split(" (")[0]  # "Ada Kowalczyk (CEO at the time)" -> "Ada Kowalczyk"
                pairs += [("contract number", c["id"]), ("client", c["client"]),
                          ("signed for Lagrange by", signer),
                          ("signed for the client by", c["signed_by_client"].split(",")[0]),  # "Anika Larsen, CTO" -> "Anika Larsen"
                          ("Lagrange account manager", c["account_manager"]),
                          ("term in months", str(c["term_months"]))]
                if "monthly_fee_cr" in c:
                    pairs.append(("monthly fee (cr)", str(c["monthly_fee_cr"])))
            else:
                pairs.append(("client mentioned", c["client"]))
        elif kind == "incidents" and key in incidents:
            i = incidents[key]
            if doc["type"] == "incidents":
                pairs += [("incident id", i["id"]), ("severity", i["severity"].split(" ")[0])]
                pairs += [("person involved", name) for name in i.get("people", [])]
            else:
                pairs.append(("incident mentioned", i["id"]))
    # A value the plan forbids in this document is never expected (forbid wins)
    forbid = [f.lower() for f in doc.get("forbid", [])]
    return [(label, v) for label, v in pairs if not any(f in v.lower() for f in forbid)]


def expected_values(doc, world):
    """The values check 4 searches for: labeled_values() without the labels."""
    return [v for _, v in labeled_values(doc, world)]


def required_values(doc, world):
    """
    Labeled values the generator must write into this document, sent in the prompt.

    = labeled_values() (structured facts, also checked by check 4)
    + trap keywords for which this document is the ONLY allowed source
      (the only source document that does not forbid the keyword).
    Keywords of spanning traps that have several allowed sources are left out on purpose:
    requiring them everywhere could shorten the chain the trap depends on.
    """
    pairs = list(labeled_values(doc, world))
    present = {v for _, v in pairs}
    plan = {d["path"]: d for d in load_plan()}

    def allowed(path, kw):
        return not any(f.lower() in kw.lower() or kw.lower() in f.lower() for f in plan[path].get("forbid", []))

    for trap in world.get("traps", []):
        for kw in trap["keywords"]:
            sources = [p for p in trap["source_docs"] if p in plan and allowed(p, kw)]
            if sources == [doc["path"]] and kw not in present:
                pairs.append(("must appear where it fits naturally", kw))
                present.add(kw)
    return pairs


def check(entries):
    """
    Verify that the generated knowledge base matches the plan and still supports every trap.

    Inputs:
      entries  - the flattened doc_plan.yaml (one dict per document, from load_plan())
      also reads world.yaml (for the traps and entities) and the files in knowledge-base/

    Runs four checks:
      1. Does every planned document exist?            (missing files)
      2. Is anything written that must NOT be there?   (forbid list from doc_plan.yaml)
      3. Is everything there that MUST be there?       (trap keywords from world.yaml)
      4. Are the structured facts of each document there? (people, contracts, incidents)

    All checks are plain substring searches, case-insensitive. They do not check meaning:
    invented or contradicting statements are the job of the LLM audit (--audit).

    Returns the number of problems (0 = everything OK).
    """
    with open(WORLD_PATH, "r", encoding="utf-8") as f:
        world = yaml.safe_load(f)
    problems = []

    def read(path):
        """Return the document text in lowercase, or None if the file does not exist.
        Lowercasing here (and on the search terms below) makes every search case-insensitive."""
        p = KNOWLEDGE_BASE_PATH / path
        return p.read_text(encoding="utf-8").lower() if p.exists() else None

    # 1. Every planned document exists.
    #    Catches failed generations and files you deleted but did not regenerate.
    for doc in entries:
        if read(doc["path"]) is None:
            problems.append(f"missing document: {doc['path']}")

    # 2. Forbidden strings must NOT appear (source: "forbid" in doc_plan.yaml).
    #    The same list was sent to the model as "must NOT appear"; here we verify it listened.
    #    These protect the traps, e.g. the old Lunar Line brochure must not contain the new
    #    price "3,650", and the INC-2070-022 report must not name who signed the client's
    #    contract (otherwise the spanning question could be answered in one hop).
    for doc in entries:
        text = read(doc["path"])
        for s in doc.get("forbid", []):        # documents without a forbid list are skipped
            if text and s.lower() in text:     # "if text": skip missing files (already reported in check 1)
                problems.append(f"{doc['path']}: contains forbidden '{s}'")

    # 3. Required keywords MUST appear (source: "traps" in world.yaml).
    #    For each trap, look for its keywords ONLY in its own source_docs, not the whole
    #    knowledge base. Question asked: "Is the answer to this trap actually written
    #    in the documents where we said it would be?"
    #    Each keyword needs to appear in at least ONE of the source documents. Spanning traps
    #    rely on this: "Jonas Lindqvist" is only in his profile and deliberately forbidden in
    #    the incident report.
    #    no_answer traps have no keywords and no source_docs, so nothing is checked for them.
    for trap in world["traps"]:
        texts = [read(p) or "" for p in trap["source_docs"]]  # missing file -> empty text
        for kw in trap["keywords"]:
            if not any(kw.lower() in t for t in texts):
                problems.append(f"trap {trap['id']}: keyword '{kw}' not found in {trap['source_docs']}")

    # 4. Fact coverage for structured entities (source: world.yaml via expected_values()).
    #    Catches facts the model silently dropped even when no trap depends on them,
    #    e.g. the missing account managers in the first generation round.
    #    These facts will later become direct_fact test questions, so a gap here would
    #    show up as a "RAG error" that is really a data error.
    for doc in entries:
        text = read(doc["path"])
        if not text:
            continue
        for value in expected_values(doc, world):
            if value.lower() not in text:
                problems.append(f"{doc['path']}: expected '{value}' not found")

    # Report. The return value becomes the exit code in __main__ (0 = OK, 1 = problems),
    # so this check can later run in an automated pipeline (e.g. CI).
    for p in problems:
        print("  ✗", p)
    print(f"Check finished: {len(problems)} problem(s)")
    return len(problems)


# ---------------------------------------------------------------------------
# LLM audit (--audit): catches invented or contradicting statements, which
# substring checks cannot see. Run it once after the knowledge base is final.
# ---------------------------------------------------------------------------

AUDIT_MODEL = os.getenv("AUDIT_MODEL", MODEL)

AUDIT_PROMPT = """
You are auditing one document from the knowledge base of Lagrange Logistics, a fictional company.
The world file is the single source of truth. The document was generated from it.

Report every statement in the document that:
- CONTRADICTS the world file (a different number, date, name, role, owner, etc.), or
- INVENTS a specific fact that is not in the world file (a new person, client, price, date,
  number, event or relationship).

Do NOT report:
- generic prose, boilerplate or process descriptions without specific facts,
- outdated information that the document's planning notes ask for on purpose (these are deliberate traps),
- facts that are in the world file even if the document's fact list did not mention them.

Be precise and quote the exact sentence. If there are no issues, return an empty list.
"""


class AuditIssue(BaseModel):
    quote: str = Field(description="The exact sentence from the document")
    kind: str = Field(description="'contradiction' or 'invented'")
    explanation: str = Field(description="What the world file says instead, or why it is invented")


class AuditResult(BaseModel):
    issues: list[AuditIssue]


@retry(wait=wait, stop=stop_after_attempt(5))
def audit_document(args):
    doc, world_text = args
    text = (KNOWLEDGE_BASE_PATH / doc["path"]).read_text(encoding="utf-8")
    user_prompt = (
        f"Document: {doc['path']} (date {doc['date']})\n"
        f"Planning notes for this document: {doc.get('notes', 'none')}\n\n"
        f"<world>\n{world_text}\n</world>\n\n<document>\n{text}\n</document>"
    )
    messages = [{"role": "system", "content": AUDIT_PROMPT}, {"role": "user", "content": user_prompt}]
    response = completion(model=AUDIT_MODEL, messages=messages, response_format=AuditResult)
    return doc["path"], AuditResult.model_validate_json(response.choices[0].message.content).issues


def audit_all(entries):
    """Audit every existing document and write the findings to world/audit_report.md."""
    with open(WORLD_PATH, "r", encoding="utf-8") as f:
        world = yaml.safe_load(f)
    world.pop("traps", None)
    world_text = yaml.safe_dump(world, allow_unicode=True, sort_keys=False)
    todo = [d for d in entries if (KNOWLEDGE_BASE_PATH / d["path"]).exists()]
    print(f"Auditing {len(todo)} documents with {AUDIT_MODEL}")
    results = []
    with Pool(processes=WORKERS) as pool:
        for result in tqdm(pool.imap_unordered(audit_document, [(d, world_text) for d in todo]), total=len(todo)):
            results.append(result)

    lines = ["# Audit report", ""]
    total = 0
    for path, issues in sorted(results):
        if not issues:
            continue
        total += len(issues)
        lines.append(f"## {path}")
        for issue in issues:
            lines.append(f"- **{issue.kind}**: \"{issue.quote}\"  \n  {issue.explanation}")
        lines.append("")
    lines.insert(1, f"{total} issue(s) in {sum(1 for _, i in results if i)} document(s).")
    report = ROOT / "world" / "audit_report.md"
    report.write_text("\n".join(lines), encoding="utf-8")
    print(f"Audit finished: {total} issue(s). Report: {report}")
    return total


if __name__ == "__main__":
    entries = load_plan()
    if "--audit" in sys.argv:
        audit_all(entries)
        sys.exit(0)
    if "--check" not in sys.argv:
        generate_all(entries, force="--force" in sys.argv)
    sys.exit(1 if check(entries) else 0)