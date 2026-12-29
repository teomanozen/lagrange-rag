"""Split the knowledge base into chunks and store them in the vector database.

    uv run python -m implementation.ingest                     # an LLM splits: overwrites the main collection
    uv run python -m implementation.ingest --strategy fixed    # equal sizes, for experiment R02; main one untouched
"""

import argparse
import re
from pathlib import Path
from openai import OpenAI
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from chromadb import PersistentClient
from tqdm import tqdm
from litellm import completion
from multiprocessing import Pool

from implementation import usage
from implementation.retrying import retry_api


load_dotenv(override=True)

MODEL = "openai/gpt-5.4-nano"

DB_NAME = str(Path(__file__).parent.parent / "preprocessed_db")
COLLECTIONS = {"llm": "docs", "fixed": "docs_fixed"}  # one collection per way of splitting
embedding_model = "text-embedding-3-large"
KNOWLEDGE_BASE_PATH = Path(__file__).parent.parent / "knowledge-base"
AVERAGE_CHUNK_SIZE = 450
FIXED_OVERLAP = 75  # about 17%, the same share the LLM is asked for


WORKERS = 3

openai = OpenAI()


class Result(BaseModel):
    page_content: str
    metadata: dict


class Chunk(BaseModel):
    headline: str = Field(
        description="A brief heading for this chunk, typically a few words, that is most likely to be surfaced in a query",
    )
    summary: str = Field(
        description="A few sentences summarizing the content of this chunk to answer common questions"
    )
    original_text: str = Field(
        description="The original text of this chunk from the provided document, exactly as is, not changed in any way"
    )

    def as_result(self, document):
        metadata = {"source": document["source"], "type": document["type"], "date": document["date"]}
        return Result(
            page_content=self.headline + "\n\n" + self.summary + "\n\n" + self.original_text,
            metadata=metadata,
        )


class Chunks(BaseModel):
    chunks: list[Chunk]


def read_date(text):
    """Return the date from the document's front matter, e.g. "2069-01-15"."""
    return re.search(r"^date: (\S+)", text, re.MULTILINE).group(1)


def fetch_documents():
    """A homemade version of the LangChain DirectoryLoader"""

    documents = []

    for folder in KNOWLEDGE_BASE_PATH.iterdir():
        doc_type = folder.name
        for file in folder.rglob("*.md"):
            with open(file, "r", encoding="utf-8") as f:
                text = f.read()
            documents.append(
                {"type": doc_type, "source": file.as_posix(), "date": read_date(text), "text": text}
            )

    print(f"Loaded {len(documents)} documents")
    return documents


def make_prompt(document):
    how_many = (len(document["text"]) // AVERAGE_CHUNK_SIZE) + 1
    return f"""
You take a document and you split the document into overlapping chunks for a KnowledgeBase.

The document is from the shared drive of a company called Lagrange Logistics.
The document is of type: {document["type"]}
The document has been retrieved from: {document["source"]}

A chatbot will use these chunks to answer questions about the company.
You should divide up the document as you see fit, being sure that the entire document is returned across the chunks - don't leave anything out.
This document should probably be split into around {how_many} chunks, but you can have more or less as appropriate, ensuring that there are individual chunks to answer specific questions.
There should be overlap between the chunks as appropriate; typically about 15-20% overlap (a sentence or two) when then there are multiple chunks, so you have the same text in multiple chunks for best retrieval results.

For each chunk, you should provide a headline, a summary, and the original text of the chunk.
Together your chunks should represent the entire document with overlap.

Here is the document:

{document["text"]}

Respond with the chunks.
"""


def make_messages(document):
    return [
        {"role": "user", "content": make_prompt(document)},
    ]


@retry_api
def process_document(document):
    messages = make_messages(document)
    response = completion(model=MODEL, messages=messages, response_format=Chunks)
    usage.track("chunking", MODEL, response)
    reply = response.choices[0].message.content
    doc_as_chunks = Chunks.model_validate_json(reply).chunks
    # Workers are separate processes, so each one hands its usage back to the main process
    return [chunk.as_result(document) for chunk in doc_as_chunks], usage.take()


def create_chunks(documents):
    """
    Create chunks using a number of workers in parallel.
    If you get a rate limit error, set the WORKERS to 1.
    """
    chunks = []
    with Pool(processes=WORKERS) as pool:
        for result, worker_usage in tqdm(pool.imap_unordered(process_document, documents), total=len(documents)):
            chunks.extend(result)
            usage.calls.extend(worker_usage)
    return chunks


def split_fixed(text):
    """Cut the text every AVERAGE_CHUNK_SIZE characters, moved back to a space so that no word is split."""
    pieces = []
    start = 0
    while len(text) - start > AVERAGE_CHUNK_SIZE:
        end = start + text[start : start + AVERAGE_CHUNK_SIZE].replace("\n", " ").rindex(" ")
        pieces.append(text[start:end].strip())
        # Step back for the overlap, then forward to the beginning of a word
        start = end - FIXED_OVERLAP
        start += text[start:end].replace("\n", " ").find(" ") + 1
    pieces.append(text[start:].strip())
    return pieces


def create_fixed_chunks(documents):
    """The simple baseline: only the document's own text, no headline or summary, no LLM calls."""
    return [
        Result(page_content=piece, metadata={name: document[name] for name in ("source", "type", "date")})
        for document in documents
        for piece in split_fixed(document["text"])
    ]


def create_embeddings(chunks, collection_name):
    chroma = PersistentClient(path=DB_NAME)
    if collection_name in [c.name for c in chroma.list_collections()]:
        chroma.delete_collection(collection_name)

    texts = [chunk.page_content for chunk in chunks]
    response = openai.embeddings.create(model=embedding_model, input=texts)
    usage.track("embedding", embedding_model, response)
    vectors = [e.embedding for e in response.data]

    collection = chroma.get_or_create_collection(collection_name)

    ids = [str(i) for i in range(len(chunks))]
    metas = [chunk.metadata for chunk in chunks]

    collection.add(ids=ids, embeddings=vectors, documents=texts, metadatas=metas)
    print(f"Vectorstore created with {collection.count()} documents")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Split the knowledge base and store the chunks")
    parser.add_argument("--strategy", choices=COLLECTIONS, default="llm")
    strategy = parser.parse_args().strategy

    documents = fetch_documents()
    chunks = create_chunks(documents) if strategy == "llm" else create_fixed_chunks(documents)
    create_embeddings(chunks, COLLECTIONS[strategy])
    print("Ingestion complete")
    usage.print_summary()