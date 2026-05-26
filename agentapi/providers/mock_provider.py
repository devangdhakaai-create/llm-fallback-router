# mock_providers.py
# Yeh fake providers hain — real API call nahi karte
# Production mein: OpenAI, Anthropic, Gemini ke actual providers use karo

from dataclasses import dataclass  # Simple data container banane ke liye
from typing import Any, AsyncIterator  # Type hinting imports


@dataclass
class MockResponse:
    """
    Fake response object.
    
    Real LLM/API response ko simulate karne ke liye use hota hai.
    """

    # Main text response
    content: str

    # Optional tool calls list
    tool_calls: list = None

    # Raw API response data
    raw_message: dict = None

    def __post_init__(self):
        """
        Dataclass initialization ke baad automatically run hota hai.
        
        Yahan None values ko safe defaults me convert kar rahe hain.
        """

        # Agar tool_calls None hai → empty list use karo
        self.tool_calls = self.tool_calls or []

        # Agar raw_message None hai → empty dict use karo
        self.raw_message = self.raw_message or {}


class FailingProvider:
    """
    Primary provider simulation.
    
    Ye intentionally fail karta hai
    taaki fallback system test ho sake.
    """

    def __init__(
        self,
        name: str,
        error: str = "429 rate limit exceeded"
    ):
        # Provider ka display name
        self.name = name

        # Simulated error message
        self._error = error

    def __class_getitem__(cls, item):
        """
        Generic typing compatibility ke liye dummy method.
        
        Example:
        Provider[str]
        """
        pass

    @property
    def __class__(self):
        """
        Fake __class__ property.

        Logger me readable provider name dikhane ke liye.
        """

        class _Named:
            __name__ = self.name

        return _Named

    async def chat(
        self,
        messages,
        tools=None,
        tool_calling=None
    ):
        """
        Simulated chat request.
        
        Hamesha fail karega.
        """

        # Failure print
        print(f"  ❌ {self.name}: Failed — {self._error}")

        # Exception raise karo
        raise Exception(self._error)

    async def stream(
        self,
        messages,
        tools=None,
        tool_calling=None
    ):
        """
        Simulated streaming request.
        
        Hamesha fail karega.
        """

        # Stream error raise karo
        raise Exception(self._error)

        # Async generator banane ke liye kam se kam ek yield hona zaroori hai
        yield


class WorkingProvider:
    """
    Working fallback provider.

    Ye successful response return karta hai.
    """

    def __init__(self, name: str, response: str):

        # Provider name
        self.name = name

        # Response text jo return hoga
        self._response = response

    @property
    def __class__(self):
        """
        Fake class object logger readability ke liye.
        """

        class _Named:
            __name__ = self.name

        return _Named

    async def chat(
        self,
        messages,
        tools=None,
        tool_calling=None
    ):
        """
        Successful chat response simulate karta hai.
        """

        # Success print
        print(f"  ✅ {self.name}: Success!")

        # MockResponse object return karo
        return MockResponse(content=self._response)

    async def stream(
        self,
        messages,
        tools=None,
        tool_calling=None
    ):
        """
        Streaming response simulate karta hai.
        
        Response ko token/word by word stream karega.
        """

        # Streaming start message
        print(f"  ✅ {self.name}: Streaming...")

        # Response ko words me split karo
        for word in self._response.split():

            # Har word ko stream token ki tarah bhejo
            yield word + " "