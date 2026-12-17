"""Index text files from a CloudSync Lab 0.1.0 report with LangChain."""

import argparse
import hashlib
import json
from pathlib import Path

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_text_splitters import RecursiveCharacterTextSplitter
from sklearn.feature_extraction.text import HashingVectorizer

TEXT_SUFFIXES = {".txt", ".md", ".csv", ".tsv"}
TEXT_EXPORTS = {"text/plain", "text/markdown", "text/csv", "text/tab-separated-values"}


def load_documents(report: dict, *, source_scope: str, sync_cwd: Path) -> list[Document]:
    """Convert successful report rows into documents using the sync process's cwd."""
    if report.get("failures"):
        raise ValueError("Sync reported failures. Resolve them and rerun sync before indexing.")

    documents = []
    for row in report["decisions"]:
        if row["action"] not in {"download", "skip"}:
            continue
        representation = row["representation"]
        if representation == "original":
            supported = Path(row["name"]).suffix.lower() in TEXT_SUFFIXES
        else:
            supported = representation.split(";", 1)[0] in TEXT_EXPORTS
        if not supported:
            continue

        data = (sync_cwd / row["path"]).read_bytes()
        source_key = json.dumps([source_scope, row["id"], representation])
        documents.append(
            Document(
                id=source_key,
                page_content=data.decode("utf-8-sig"),
                metadata={
                    "source_key": source_key,
                    "drive_id": row["id"],
                    "name": row["name"],
                    "representation": representation,
                    "content_sha256": hashlib.sha256(data).hexdigest(),
                },
            )
        )
    return documents


class LocalEmbeddings(Embeddings):
    """Keyword-based vectors for a demo that needs no model or API key."""

    def __init__(self) -> None:
        self.vectorizer = HashingVectorizer(n_features=2048, alternate_sign=False)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self.vectorizer.transform(texts).toarray().tolist()

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--sample", action="store_true", help="Use the bundled offline fixture")
    source.add_argument("--report", type=Path, help="Read a real CloudSync Lab sync report")
    parser.add_argument("--sync-cwd", type=Path, default=Path.cwd())
    parser.add_argument("--source-scope", help="Stable name for the Drive account and folder")
    parser.add_argument("--query", default="How do I return unopened accessories?")
    args = parser.parse_args()

    if args.sample:
        sample = Path(__file__).resolve().with_name("sample-support-guide.md")
        report = {
            "decisions": [
                {
                    "id": "sample-support-guide",
                    "name": sample.name,
                    "representation": "original",
                    "path": str(sample),
                    "action": "download",
                }
            ],
            "failures": [],
        }
        scope = "offline-demo"
    else:
        if not args.source_scope:
            parser.error("--report requires --source-scope")
        report = json.loads(args.report.read_text(encoding="utf-8-sig"))
        scope = args.source_scope

    documents = load_documents(report, source_scope=scope, sync_cwd=args.sync_cwd)
    if not any(document.page_content.strip() for document in documents):
        parser.exit(1, "No supported, non-empty text documents found.\n")

    splitter = RecursiveCharacterTextSplitter(chunk_size=300, chunk_overlap=0)
    chunks = splitter.split_documents(documents)
    store = InMemoryVectorStore(LocalEmbeddings())
    store.add_documents(chunks)
    print(f"Indexed {len(chunks)} chunks from {len(documents)} documents.")
    for result in store.similarity_search(args.query, k=1):
        print(f"\nSource: {result.metadata['name']}\n\n{result.page_content}")


if __name__ == "__main__":
    main()
