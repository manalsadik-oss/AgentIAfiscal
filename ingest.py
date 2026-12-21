import glob
import os
import re

import python314_compat

import chromadb
from chromadb.utils import embedding_functions
from pypdf import PdfReader

model_name="paraphrase-multilingual-mpnet-base-v2"
ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name=model_name)
db = chromadb.PersistentClient(path="./db").get_or_create_collection(
    "fisca", embedding_function=ef
)

def chunks(text, size=1500, overlap=300):
    for i in range(0, len(text), size - overlap):
        yield text[i:i + size]

pdf_paths = glob.glob("fisca/*.pdf")
if not pdf_paths:
    raise RuntimeError("Aucun PDF trouvé dans le dossier fisca/")

for path in pdf_paths:
    name = os.path.basename(path)
    docs, ids, metas = [], [], []
    for p, page in enumerate(PdfReader(path).pages):
        text = re.sub(r"\s+", " ", page.extract_text() or "").strip()
        if not text:
            continue
        for j, c in enumerate(chunks(text)):
            c = c.strip()
            if len(c) < 60:
                continue
            docs.append(c)
            ids.append(f"{name}-{p}-{j}")
            metas.append({
                "source": name,
                "page": p + 1,
                "document": name,
                "chunk": j,
            })
    existing_ids = db.get(
        where={"source": name},
        include=["metadatas"],
    )["ids"]
    if not docs:
        if existing_ids:
            db.delete(ids=existing_ids)
        print("Aucun texte extrait :", name)
        continue

    for k in range(0, len(docs), 64):
        db.upsert(documents=docs[k:k+64], ids=ids[k:k+64], metadatas=metas[k:k+64])
    stale_ids = set(existing_ids) - set(ids)
    if stale_ids:
        db.delete(ids=list(stale_ids))
    print("Indexé :", name)