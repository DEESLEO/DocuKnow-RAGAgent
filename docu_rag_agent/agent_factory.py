# agent_factory.py
import os
from typing import Dict

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain_core.prompts import ChatPromptTemplate
from langchain.memory import ConversationBufferMemory

from .rag_pipeline import build_vector_store
from .tools import (
    set_vector_store,
    retrieve_knowledge,
    create_google_doc,
    update_google_doc,
    delete_google_doc,
)

load_dotenv()

# Keep one vector store for all users (docs KB is shared)
VECTOR_STORE = None

# Per-session memory: session_id -> ConversationBufferMemory
SESSION_MEMORIES: Dict[str, ConversationBufferMemory] = {}


def get_or_create_vector_store():
    global VECTOR_STORE
    if VECTOR_STORE is None:
        print("[AGENT] Building vector store (first time)...")
        VECTOR_STORE = build_vector_store()
        set_vector_store(VECTOR_STORE)
    return VECTOR_STORE


def get_or_create_memory(session_id: str) -> ConversationBufferMemory:
    if session_id not in SESSION_MEMORIES:
        SESSION_MEMORIES[session_id] = ConversationBufferMemory(
            memory_key="chat_history",
            return_messages=True,
        )
    return SESSION_MEMORIES[session_id]


def create_agent(session_id: str) -> AgentExecutor:
    get_or_create_vector_store()

    model_name = os.getenv("CHAT_MODEL", "gpt-4.1-mini")
    llm = ChatOpenAI(model=model_name, temperature=0)

    tools = [
        retrieve_knowledge,
        create_google_doc,
        update_google_doc,
        delete_google_doc,
    ]

    system_prompt = """
You are a helpful RAG agent over Google Docs.

You have tools to:
- retrieve_knowledge: search in the docs
- create_google_doc: create new docs
- update_google_doc: append text to docs
- delete_google_doc: soft delete docs

Always:
- Use retrieve_knowledge before answering questions about the docs.
- When user asks to create/update/delete, choose the right tool.
- Show doc IDs when useful.
"""

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", system_prompt),
            ("human", "{input}"),
            ("placeholder", "{agent_scratchpad}"),
        ]
    )

    agent = create_tool_calling_agent(llm, tools, prompt)
    memory = get_or_create_memory(session_id)

    # Wrap agent in AgentExecutor, but pass memory via config when invoked
    agent_executor = AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=True,
    )

    # Attach memory to executor via attribute for easy access
    agent_executor.memory = memory
    return agent_executor
