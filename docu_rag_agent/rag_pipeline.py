# rag_pipeline.py
import os
from typing import List
from dotenv import load_dotenv

from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

from .google_client import list_docs_in_folder, get_doc_content

load_dotenv()


def build_vector_store() -> FAISS:
    """
    Build a FAISS vector store from all Google Docs in the folder
    specified by GOOGLE_DRIVE_FOLDER_ID.

    Raises a clear error if:
    - The folder has no docs.
    - Docs have no text.
    """
    folder_id = os.getenv("GOOGLE_DRIVE_FOLDER_ID")
    if not folder_id:
        raise ValueError(
            "GOOGLE_DRIVE_FOLDER_ID is not set in your .env file. "
            "Set it to a Google Drive folder that contains Google Docs."
        )

    embedding_model = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")

    # 1. List docs in folder
    docs_meta = list_docs_in_folder(folder_id)
    print(f"[RAG] Found {len(docs_meta)} Google Docs in folder {folder_id}")

    if not docs_meta:
        raise RuntimeError(
            "No Google Docs found in the folder. "
            "Add at least one Google Doc with some text and try again."
        )

    # 2. Fetch content and build raw Document objects
    raw_docs: List[Document] = []
    for doc_id, name in docs_meta:
        text = get_doc_content(doc_id) or ""
        text = text.strip()
        print(f"[RAG] Doc '{name}' ({doc_id}) length: {len(text)} characters")

        if not text:
            # Skip completely empty docs
            continue

        raw_docs.append(
            Document(
                page_content=text,
                metadata={"doc_id": doc_id, "title": name},
            )
        )

    print(f"[RAG] Built {len(raw_docs)} non-empty raw_docs")

    if not raw_docs:
        raise RuntimeError(
            "All Google Docs in the folder are empty (no text extracted). "
            "Add some text to your docs or check get_doc_content()."
        )

    # 3. Split into chunks
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
    )
    split_docs = splitter.split_documents(raw_docs)
    print(f"[RAG] After splitting, {len(split_docs)} chunks")

    if not split_docs:
        raise RuntimeError(
            "No chunks were created from the documents. "
            "This usually means the docs only contained whitespace "
            "or get_doc_content() did not return text correctly."
        )

    # 4. Create embeddings and FAISS vector store
    embeddings = OpenAIEmbeddings(model=embedding_model)
    vector_store = FAISS.from_documents(split_docs, embeddings)

    print("[RAG] Vector store built successfully.")
    return vector_store
