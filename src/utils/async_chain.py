import asyncio
from typing import Any


class AsyncChain:
    """A thin async wrapper around synchronous chain-like objects.

    It runs blocking `.invoke()` calls in a threadpool via `asyncio.to_thread` so
    higher-level code can `await chain.invoke(params)` without requiring full
    upstream async support.
    """

    def __init__(self, chain: Any):
        self._chain = chain

    async def invoke(self, params: dict) -> Any:
        def _call():
            return self._chain.invoke(params)

        return await asyncio.to_thread(_call)

    # Provide a synchronous fallback in case some code still calls .invoke()
    def __getattr__(self, name: str):
        return getattr(self._chain, name)
