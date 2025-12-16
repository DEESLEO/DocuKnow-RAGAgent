# tools.py
from typing import List
from langchain.tools import tool
from langchain_community.vectorstores import FAISS

from .google_client import create_doc, append_to_doc, delete_doc

# We will inject this from main.py
VECTOR_STORE: FAISS = None

def set_vector_store(store: FAISS):
    global VECTOR_STORE
    VECTOR_STORE = store

@tool
def retrieve_knowledge(query: str) -> str:
    """Search the Google Docs knowledge base and return relevant text."""
    if VECTOR_STORE is None:
        return "Vector store is not initialized."
    docs = VECTOR_STORE.similarity_search(query, k=4)
    chunks = []
    for d in docs:
        title = d.metadata.get("title", "Unknown")
        doc_id = d.metadata.get("doc_id", "Unknown")
        chunks.append(f"[Doc: {title} ({doc_id})]\n{d.page_content}")
    return "\n\n---\n\n".join(chunks)

@tool
def create_google_doc(input_text: str) -> str:
    """Create a new Google Doc. Input format: 'Title: <title> || Content: <content>'."""
    try:
        parts = input_text.split("||")
        title = parts[0].replace("Title:", "").strip()
        content = parts[1].replace("Content:", "").strip()
    except Exception:
        return "Invalid format. Use: 'Title: <title> || Content: <content>'"

    if not title or not content:
        return "Title and content cannot be empty. Use: 'Title: <title> || Content: <content>'."

    doc_id = create_doc(title, content)
    return f"Created doc with id={doc_id} and title='{title}'."

@tool
def update_google_doc(input_text: str) -> str:
    """Append text to an existing Google Doc. Format: 'DocID: <doc_id> || Content: <content>'."""
    try:
        parts = input_text.split("||")
        doc_id = parts[0].replace("DocID:", "").strip()
        content = parts[1].replace("Content:", "").strip()
    except Exception:
        return "Invalid format. Use: 'DocID: <doc_id> || Content: <content>'"

    append_to_doc(doc_id, content)
    return f"Appended content to doc {doc_id}."

@tool
def delete_google_doc(doc_id: str) -> str:
    """Soft delete (trash) a Google Doc by id."""
    delete_doc(doc_id.strip())
    return f"Moved doc {doc_id} to trash."
