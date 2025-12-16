# api.py
from fastapi import FastAPI
from pydantic import BaseModel

from docu_rag_agent.agent_factory import create_agent

app = FastAPI(title="DocuRagAgent API")


class ChatRequest(BaseModel):
    session_id: str
    message: str


class ChatResponse(BaseModel):
    reply: str


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    # Get an agent bound to this session_id
    agent_executor = create_agent(req.session_id)

    # Use the stored memory
    memory = agent_executor.memory

    # Build full input with memory, if you want to inject history into the prompt
    # Simplest: just let tools + RAG handle knowledge; memory is mostly for the LLM.
    memory.chat_memory.add_user_message(req.message)

    result = agent_executor.invoke({"input": req.message})
    reply = result["output"]

    memory.chat_memory.add_ai_message(reply)

    return ChatResponse(reply=reply)
