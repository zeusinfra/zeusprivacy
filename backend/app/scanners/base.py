from dataclasses import dataclass
from typing import Protocol

@dataclass
class SearchHit:
    url: str
    title: str
    description: str
    confidence: float

class ScannerConnector(Protocol):
    async def search(self, identifier: str) -> list[SearchHit]: ...
    async def inspect(self, result: SearchHit) -> SearchHit: ...
    async def verify(self, result: SearchHit) -> SearchHit: ...
