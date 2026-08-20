from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class IdentityCreate(BaseModel):
    kind: str = Field(min_length=2, max_length=30)
    value: str = Field(min_length=1, max_length=320)
    confidence: float = Field(default=1.0, ge=0, le=1)
    source: str = Field(default="OPERATOR", max_length=120)

class IdentityOut(IdentityCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    client_id: int
    normalized_value: str
    created_at: datetime

class ClientCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    notes: str = Field(default="", max_length=2000)

class ClientOut(ClientCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    status: str
    created_at: datetime
    identities_count: int = 0
    findings_count: int = 0

class CaseCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    description: str = Field(default="", max_length=4000)
    priority: str = "NORMAL"

class CaseStatusUpdate(BaseModel):
    status: str
    priority: str | None = None
    notes: str = ""

class EvidenceCreate(BaseModel):
    finding_id: int
    content: str = Field(min_length=1, max_length=12000)
    url: str | None = Field(default=None, max_length=700)
    title: str = Field(default="", max_length=240)
    metadata: dict = {}

class FindingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    client_id: int
    source_id: int | None
    scan_id: int | None
    identity_id: int | None
    image_asset_id: int | None = None
    match_type: str | None = None
    url: str
    title: str
    description: str
    related_identifier: str
    category: str
    risk: str
    confidence: float
    status: str
    review_decision: str | None = None
    review_note: str = ""
    reviewed_at: datetime | None = None
    notes: str
    first_seen_at: datetime
    last_checked_at: datetime
    source_name: str = "Fonte local"
    client_name: str = ""

class SourceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=140)
    slug: str | None = Field(default=None, max_length=160)
    domain: str = Field(min_length=3, max_length=140)
    official_url: str | None = Field(default=None, max_length=500)
    category: str = "OTHER"
    source_type: str = "DISCOVERY"
    description: str = Field(default="", max_length=4000)
    search_supported: bool = False
    breach_check_supported: bool = False
    profile_check_supported: bool = False
    removal_supported: bool = False
    api_available: str = "unknown"
    api_type: str | None = Field(default=None, max_length=40)
    api_documentation_url: str | None = Field(default=None, max_length=500)
    search_url: str | None = Field(default=None, max_length=500)
    search_url_template: str | None = Field(default=None, max_length=700)
    privacy_url: str | None = Field(default=None, max_length=500)
    removal_url: str | None = Field(default=None, max_length=500)
    account_deletion_url: str | None = Field(default=None, max_length=500)
    terms_url: str | None = Field(default=None, max_length=500)
    automation_supported: str = "unknown"
    automation_policy: str = "unknown"
    requires_login: bool = False
    requires_email: bool = False
    requires_phone: bool = False
    requires_identity_verification: bool = False
    requires_manual_confirmation: bool = True
    manual_action_required: bool = True
    data_types: str = "OTHER"
    removal_method: str | None = Field(default=None, max_length=40)
    risk_level: str = "MEDIUM"
    status: str = "REQUIRES_REVIEW"
    last_verified_at: datetime | None = None
    verification_notes: str = ""
    documentation_url: str | None = Field(default=None, max_length=500)
    notes: str = Field(default="", max_length=4000)

class ScanCreate(BaseModel):
    client_id: int
    case_id: int | None = None
    identity_ids: list[int] = []
    source_ids: list[int] = []


class ForensicScanCreate(BaseModel):
    client_id: int
    case_id: int | None = None
    identity_id: int
    target: str = Field(min_length=1, max_length=320)
    scan_type: Literal["PASSIVE_PUBLIC"] = "PASSIVE_PUBLIC"
    confirm_authorized: bool = False

class HIBPCheckCreate(BaseModel):
    client_id: int
    identity_id: int

class MonitoringRunCreate(BaseModel):
    client_id: int
    source_ids: list[int] = []

class RemovalCreate(BaseModel):
    finding_id: int
    method: str = "MANUAL"
    reason: str = "Informação pessoal."
    confirm: bool = False

class CandidateReviewUpdate(BaseModel):
    decision: Literal["MINE", "NOT_MINE", "UNSURE"]
    note: str = Field(default="", max_length=1000)

class StatusUpdate(BaseModel):
    status: str
    notes: str = ""

class PaymentOrderCreate(BaseModel):
    plan: Literal["PREMIUM"] = "PREMIUM"


class ImageAssetOut(BaseModel):
    id: int
    client_id: int
    case_id: int | None = None
    original_name: str
    mime_type: str
    file_size: int
    sha256: str
    consent_confirmed: bool
    retention_until: datetime | None = None
    corpus_role: str = "QUERY"
    source_url: str | None = None
    source_title: str | None = None
    phash: str | None = None
    dhash: str | None = None
    whash: str | None = None
    colorhash: str | None = None
    created_at: datetime
    searches_count: int = 0


class ImageSearchCreate(BaseModel):
    source_ids: list[int] = []
    confirm_public_search: bool = False
    confirm_external_biometric_transfer: bool = False


class ImageSearchRunOut(BaseModel):
    id: int
    image_asset_id: int
    source_id: int
    source_name: str
    provider: str
    status: str
    findings_count: int
    error_message: str = ""
    requested_at: datetime
    completed_at: datetime | None = None
