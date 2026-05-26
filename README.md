# LLM Fallback Demo — Micro Project

**Stack:** FastAPI + Python  
**Concept:** Issue #105 — LLM Provider Fallback Routing

## What it does
Primary provider (Groq) fail hoga → Fallback2 (Gemini) succeed karega ✅

## Run karo
```bash
pip install fastapi uvicorn
uvicorn main:app --reload
# http://localhost:8000/docs
```

## Test karo
```bash
# Chat with fallback
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello!", "max_retries": 1}'

# Stream with fallback  
curl -X POST http://localhost:8000/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello!"}'
```

## Files
| File | Kya karta hai |
|------|--------------|
| `main.py` | FastAPI app — /chat aur /chat/stream endpoints |
| `agentapi/providers/fallback_router.py` | Core fallback logic |
| `agentapi/providers/mock_providers.py` | Fake providers for testing |

## Real providers mein use karo
```python
from agentapi.providers.fallback_router import chat_with_fallback

providers = [openai_provider, anthropic_provider, gemini_provider]
response = await chat_with_fallback(providers, messages, tools, tool_calling, max_retries=2)
```
