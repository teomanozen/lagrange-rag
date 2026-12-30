import os
from itertools import zip_longest
from openai import OpenAI
from dotenv import load_dotenv
from chromadb import PersistentClient
from litellm import completion
from pydantic import BaseModel, Field
from pathlib import Path

from implementation import usage
from implementation.retrying import retry_api


load_dotenv(override=True)

MODEL = "openai/gpt-5.4-nano"
DB_NAME = str(Path(__file__).parent.parent / "preprocessed_db")
KNOWLEDGE_BASE_PATH = Path(__file__).parent.parent / "knowledge-base"
SUMMARIES_PATH = Path(__file__).parent.parent / "summaries"

collection_name = "docs"
embedding_model = "text-embedding-3-large"

openai = OpenAI()

chroma = PersistentClient(path=DB_NAME)
collection = chroma.get_or_create_collection(collection_name)

RETRIEVAL_K = 20
FINAL_K = 10  # the ablation runs R01-R05 used 3, set by evaluation/run.py from the experiment table

COMPANY = "Lagrange Logistics"

# Switches: set one to 0 or 1 in .env (or the shell). The defaults are the final system (experiment K10D): 10 chunks
# without rewrite and rerank did as well as 3 chunks with both, for less money. USE_RAG=0 turns off the whole search
USE_RAG = os.getenv("USE_RAG", "1") == "1"
USE_REWRITE = os.getenv("USE_REWRITE", "0") == "1"
USE_RERANK = os.getenv("USE_RERANK", "0") == "1"
# Show the answer model the date of each document and tell it to prefer the newer one
USE_DATE = os.getenv("USE_DATE", "1") == "1"

# Print the rewritten question; the single-row evaluation turns this on
SHOW_REWRITE = False

SYSTEM_PROMPT = """
You are a knowledgeable, friendly assistant representing the company {company}.
You are chatting with a user about {company}.
Your answer will be evaluated for accuracy, relevance and completeness, so make sure it only answers the question and fully answers it.
If you don't know the answer, say so.
For context, here are specific extracts from the Knowledge Base that might be directly relevant to the user's question:
{context}
{date_rule}
With this context, please answer the user's question. Be accurate, relevant and complete.
"""

# Added after the context when USE_DATE is on
DATE_RULE = """
Each extract shows the date of the document it comes from. If two extracts disagree about the same fact, use the one with the later document date.
"""

# The same prompt without the lines about the context
NO_RAG_SYSTEM_PROMPT = """
You are a knowledgeable, friendly assistant representing the company {company}.
You are chatting with a user about {company}.
Your answer will be evaluated for accuracy, relevance and completeness, so make sure it only answers the question and fully answers it.
If you don't know the answer, say so.

Please answer the user's question. Be accurate, relevant and complete.
"""


class Result(BaseModel):
    page_content: str
    metadata: dict


class RankOrder(BaseModel):
    order: list[int] = Field(
        description="The order of relevance of chunks, from most relevant to least relevant, by chunk id number"
    )


@retry_api
def rerank(question, chunks):
    system_prompt = """
You are a document re-ranker.
You are provided with a question and a list of relevant chunks of text from a query of a knowledge base.
The chunks are provided in the order they were retrieved; this should be approximately ordered by relevance, but you may be able to improve on that.
You must rank order the provided chunks by relevance to the question, with the most relevant chunk first.
Reply only with the list of ranked chunk ids, nothing else. Include all the chunk ids you are provided with, reranked.
"""
    user_prompt = f"The user has asked the following question:\n\n{question}\n\nOrder all the chunks of text by relevance to the question, from most relevant to least relevant. Include all the chunk ids you are provided with, reranked.\n\n"
    user_prompt += "Here are the chunks:\n\n"
    for index, chunk in enumerate(chunks):
        user_prompt += f"# CHUNK ID: {index + 1}:\n\n{chunk.page_content}\n\n"
    user_prompt += "Reply only with the list of ranked chunk ids, nothing else."
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
    response = completion(model=MODEL, messages=messages, response_format=RankOrder)
    usage.track("rerank", MODEL, response)
    reply = response.choices[0].message.content
    order = RankOrder.model_validate_json(reply).order
    # The model can repeat, invent or forget chunk ids: drop the bad ones, put the forgotten ones at the end
    valid = [i for i in dict.fromkeys(order) if 1 <= i <= len(chunks)]
    missing = [i for i in range(1, len(chunks) + 1) if i not in valid]
    return [chunks[i - 1] for i in valid + missing]


def describe_source(chunk):
    source = chunk.metadata["source"]
    return f"{source} (document date: {chunk.metadata['date']})" if USE_DATE else source


def make_rag_messages(question, history, chunks):
    history = history or []
    context = "\n\n".join(f"Extract from {describe_source(chunk)}:\n{chunk.page_content}" for chunk in chunks)
    prompt = SYSTEM_PROMPT if USE_RAG else NO_RAG_SYSTEM_PROMPT
    system_prompt = prompt.format(company=COMPANY, context=context, date_rule=DATE_RULE if USE_DATE else "")
    return (
        [{"role": "system", "content": system_prompt}]
        + history
        + [{"role": "user", "content": question}]
    )


@retry_api
def rewrite_query(question, history=None):
    """Rewrite the user's question to be a more specific question that is more likely to surface relevant content in the Knowledge Base."""
    history = history or []
    message = f"""
You are in a conversation with a user, answering questions about the company {COMPANY}.
You are about to look up information in a Knowledge Base to answer the user's question.

This is the history of your conversation so far with the user:
{history}

And this is the user's current question:
{question}

Respond only with a short, refined question that you will use to search the Knowledge Base.
It should be a VERY short specific question most likely to surface content. Focus on the question details.
IMPORTANT: Respond ONLY with the precise knowledgebase query, nothing else.
"""
    response = completion(model=MODEL, messages=[{"role": "system", "content": message}])
    usage.track("rewrite", MODEL, response)
    return response.choices[0].message.content


def merge_chunks(chunks, rewritten_chunks):
    """Take one chunk from each list in turn, skipping duplicates.

    With rerank off only the first FINAL_K chunks are kept, so appending the second list
    to the end of the first would throw away everything the rewritten question found.
    """
    merged = []
    existing = set()
    for pair in zip_longest(chunks, rewritten_chunks):
        for chunk in pair:
            if chunk is not None and chunk.page_content not in existing:
                existing.add(chunk.page_content)
                merged.append(chunk)
    return merged


@retry_api
def fetch_context_unranked(question):
    response = openai.embeddings.create(model=embedding_model, input=[question])
    usage.track("embedding", embedding_model, response)
    query = response.data[0].embedding
    results = collection.query(query_embeddings=[query], n_results=RETRIEVAL_K)
    chunks = []
    for result in zip(results["documents"][0], results["metadatas"][0]):
        chunks.append(Result(page_content=result[0], metadata=result[1]))
    return chunks


def fetch_context(original_question, history=None):
    """Retrieve the final chunks for a question.

    history: earlier messages of the conversation. It is passed to rewrite_query so a follow-up
    like "When did she join?" can be rewritten into a self-contained query (mandatory fix 2).
    USE_REWRITE / USE_RERANK turn the two LLM steps off for the ablation study.
    """
    chunks = fetch_context_unranked(original_question)
    # rerank does not see the history, so give it the self-contained question when there is one
    search_question = original_question
    if USE_REWRITE:
        rewritten_question = rewrite_query(original_question, history)
        search_question = rewritten_question
        if SHOW_REWRITE:
            print(f"Rewritten question: {rewritten_question}")
        chunks = merge_chunks(chunks, fetch_context_unranked(rewritten_question))
    if USE_RERANK:
        chunks = rerank(search_question, chunks)
    return chunks[:FINAL_K]


@retry_api
def generate_answer(messages):
    response = completion(model=MODEL, messages=messages)
    usage.track("answer", MODEL, response)
    return response.choices[0].message.content


def answer_question(question: str, history: list[dict] | None = None) -> tuple[str, list]:
    """
    Answer a question using RAG and return the answer and the retrieved context (empty when USE_RAG is off)
    """
    history = history or []
    chunks = fetch_context(question, history) if USE_RAG else []
    messages = make_rag_messages(question, history, chunks)
    return generate_answer(messages), chunks