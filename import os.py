import os
import pymupdf4llm
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

DOSSIER_PDF = "fisca"
DOSSIER_INDEX = "index"

documents = []
for nom in sorted(os.listdir(DOSSIER_PDF)):
    if not nom.lower().endswith(".pdf"):
        continue
    texte = pymupdf4llm.to_markdown(os.path.join(DOSSIER_PDF, nom))
    print(f"{nom} : {len(texte)} caractères")
    documents.append(Document(page_content=texte, metadata={"source": nom}))

decoupeur = RecursiveCharacterTextSplitter(
    chunk_size=500, chunk_overlap=80,
    separators=["\nArticle", "\n## ", "\n\n", "\n", " "],
)
chunks = decoupeur.split_documents(documents)
print(f"{len(chunks)} morceaux créés")

modele = HuggingFaceEmbeddings(model_name="paraphrase-multilingual-MiniLM-L12-v2")
FAISS.from_documents(chunks, modele).save_local(DOSSIER_INDEX)
print("Index sauvegardé dans le dossier 'index'")