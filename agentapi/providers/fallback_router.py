# fallback_router.py
# Agar primary LLM fail ho (rate limit/server error) to next provider try karo

from __future__ import annotations  # Future Python compatibility ke liye (forward type hints support)

import logging  # Logging system import
from typing import Any, AsyncIterator  # Type hinting utilities

# Current file/module ke liye logger object create kar rahe hain
logger = logging.getLogger(__name__)


def _is_retriable(exc: Exception) -> bool:
    """
    Check karta hai ki error retry-worthy hai ya nahi.
    
    Agar error:
    - Rate limit (429)
    - Server issue (500+)
    - Timeout
    type ka ho, to retry allowed hoga.
    """

    # Exception ko lowercase string me convert karte hain
    msg = str(exc).lower()

    # Common retry keywords check karte hain
    return any(k in msg for k in [
        "429",                # HTTP 429 rate limit
        "rate limit",         # Generic rate limit
        "too many requests",  # Another rate limit message
        "500",                # Internal server error
        "502",                # Bad gateway
        "503",                # Service unavailable
        "overloaded",         # Server overloaded
        "timeout"             # Timeout error
    ])


async def chat_with_fallback(
    providers: list,          # Providers list: [primary, fallback1, fallback2]
    messages: list[dict],    # Chat messages
    tools: list | None,      # Optional tools list
    tool_calling: dict | None,  # Tool calling config
    max_retries: int = 1,    # Max retry count per provider
) -> Any:
    """
    Providers ko sequence me try karta hai.

    Flow:
    1. Primary provider try karo
    2. Agar retryable error aaye → retry karo
    3. Retry exhaust ho jaye → next provider pe switch
    4. Sab fail ho jaye → final exception raise
    """

    # Last exception ko store karenge debugging ke liye
    last_exc = None

    # Har provider ko ek-ek karke try karo
    for provider in providers:

        # Retry counter reset
        retries = 0

        # Current provider ka readable name
        provider_name = provider.__class__.__name__

        # Retry loop
        while retries <= max_retries:
            try:
                # Log current attempt
                logger.info(f"[Fallback] Trying {provider_name} (retry={retries})")

                # Actual LLM/API chat call
                return await provider.chat(
                    messages,
                    tools=tools,
                    tool_calling=tool_calling
                )

            except Exception as exc:

                # Exception save karo
                last_exc = exc

                # Agar retryable error hai aur retry attempts bache hain
                if _is_retriable(exc) and retries < max_retries:

                    # Retry count increase
                    retries += 1

                    # Retry warning log
                    logger.warning(
                        f"[Fallback] {provider_name} failed: {exc}. "
                        f"Retrying {retries}/{max_retries}..."
                    )

                else:
                    # Current provider abandon karke next provider pe switch
                    logger.warning(
                        f"[Fallback] {provider_name} exhausted. "
                        f"Trying next provider..."
                    )

                    # While loop break → next provider
                    break

    # Agar sab providers fail ho gaye
    raise Exception(f"All providers failed. Last error: {last_exc}")


async def stream_with_fallback(
    providers: list,          # Provider list
    messages: list[dict],     # Chat messages
    tools: list | None,       # Optional tools
    tool_calling: dict | None,  # Tool calling config
):
    """
    Streaming response handle karta hai.

    Agar primary provider stream fail kare:
    → Automatically next provider pe switch hota hai.

    Async generator use hua hai,
    isliye `yield` ke through token-by-token output milega.
    """

    # Last error track karenge
    last_exc = None

    # Providers ko sequence me try karo
    for provider in providers:

        # Current provider name
        provider_name = provider.__class__.__name__

        try:
            # Streaming start log
            logger.info(f"[Fallback] Streaming with {provider_name}")

            # Provider ke stream generator se tokens read karo
            async for token in provider.stream(
                messages,
                tools=tools,
                tool_calling=tool_calling
            ):

                # Har token caller ko bhejo
                yield token

            # Stream successful → function exit
            return

        except Exception as exc:

            # Error save karo
            last_exc = exc

            # Failure log
            logger.warning(
                f"[Fallback] Stream failed for {provider_name}: "
                f"{exc}. Trying next..."
            )

    # Agar saare providers fail ho gaye
    raise Exception(
        f"All providers failed during streaming. Last error: {last_exc}"
    )
