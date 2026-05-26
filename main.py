# main.py — FastAPI app
# Run: uvicorn main:app --reload
# Test: http://localhost:8000/docs

import asyncio
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from agentapi.providers.fallback_router import chat_with_fallback, stream_with_fallback
from agentapi.providers.mock_providers import FailingProvider, WorkingProvider

app = FastAPI(title="LLM Fallback Demo")

# ── Provider chain setup
# Real mein: OpenAIProvider, AnthropicProvider, GeminiProvider
primary   = FailingProvider("Grok-Primary", error="429 rate limit exceeded")
fallback1 = FailingProvider("Gemini-Fallback1", error="503 server overloaded")

PROVIDERS = [primary, fallback1, fallback2]


class ChatRequest(BaseModel):
    message: str
    max_retries: int = 1  # kitni baar same provider retry kare


@app.post("/chat")
async def chat(req: ChatRequest):
    """
    POST /chat
    Primary provider fail hoga → fallback1 fail hoga → fallback2 success!
    """
    messages = [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user",   "content": req.message},
    ]

    print(f"\n[Request] '{req.message}'")
    print("[Trying providers in order...]")

    response = await chat_with_fallback(
        providers=PROVIDERS,
        messages=messages,
        tools=None,
        tool_calling=None,
        max_retries=req.max_retries,
    )

    return {
        "response": response.content,
        "note": "Primary failed → fallback2 responded ✅"
    }


@app.post("/chat/stream")
async def chat_stream(req: ChatRequest):
    """
    POST /chat/stream
    SSE streaming with fallback — token by token response
    """
    messages = [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user",   "content": req.message},
    ]

    async def sse_generator():
        async for token in stream_with_fallback(
            providers=PROVIDERS,
            messages=messages,
            tools=None,
            tool_calling=None,
        ):
            yield f"data: {token}\n\n"

    return StreamingResponse(sse_generator(), media_type="text/event-stream")


@app.get("/")
def root():
    return {
        "endpoints": {
            "POST /chat": "Chat with fallback routing",
            "POST /chat/stream": "Streaming with fallback",
            "GET /docs": "Swagger UI"
        },
        "provider_chain": ["OpenAI (fails)", "Anthropic (fails)", "Gemini (success)"]
    }