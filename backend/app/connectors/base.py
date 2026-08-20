from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(frozen=True)
class ConnectorResult:
    source_slug: str
    records: list[dict[str, Any]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    evidence: list[dict[str, Any]] = field(default_factory=list)


class PrivacyConnector(Protocol):
    name: str
    version: str
    capabilities: frozenset[str]

    async def discover(self, query: str, **kwargs: Any) -> ConnectorResult: ...
    async def verify(self, record: dict[str, Any], **kwargs: Any) -> ConnectorResult: ...
    async def get_evidence(self, record: dict[str, Any], **kwargs: Any) -> ConnectorResult: ...
    async def request_removal(self, record: dict[str, Any], **kwargs: Any) -> ConnectorResult: ...
    async def check_removal_status(self, record: dict[str, Any], **kwargs: Any) -> ConnectorResult: ...
