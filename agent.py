import re

import python314_compat

import chromadb
from chromadb.utils import embedding_functions

from analysis import analyze_documents

ef = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="paraphrase-multilingual-mpnet-base-v2"
)
db = chromadb.PersistentClient(path="./db").get_or_create_collection(
    "fisca", embedding_function=ef
)

def search(question, n=8):
    collection_size = db.count()
    if collection_size == 0:
        return []
    result = db.query(
        query_texts=[question],
        n_results=min(n, collection_size),
        include=["documents", "metadatas", "distances"],
    )
    documents = (result.get("documents") or [[]])[0]
    metadatas = (result.get("metadatas") or [[]])[0]
    distances = (result.get("distances") or [[]])[0]
    hits = []
    for document, metadata, distance in zip(documents, metadatas, distances):
        if not document or not isinstance(metadata, dict):
            continue
        hits.append((
            document.strip(),
            str(metadata.get("source") or "Source inconnue"),
            str(metadata.get("page") or "unknown"),
            distance,
        ))
    return hits


def ask(question, n=4):
    return "\n\n".join(
        f"--- {source}, p. {page} ---\n{text}"
        for text, source, page, _ in search(question, n)
    )


def analyze(question, n=8):
    terms = re.findall(r"[^\W_]+", question, flags=re.UNICODE)
    return analyze_documents(question, search(question, n), terms, language="fr")


if __name__ == "__main__":
    while True:
        q = input("\nQuestion (ou 'q' pour quitter): ")
        if q.strip().lower() == "q":
            break
        try:
            print("\n" + analyze(q))
        except RuntimeError as exc:
            print(f"\nErreur : {exc}")