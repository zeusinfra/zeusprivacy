from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base


def now_utc():
    return datetime.now(timezone.utc)

class Client(Base):
    __tablename__ = "clients"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(30), default="ACTIVE")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)
    identities: Mapped[list["Identity"]] = relationship(back_populates="client", cascade="all, delete-orphan")
    findings: Mapped[list["Finding"]] = relationship(back_populates="client", cascade="all, delete-orphan")
    scans: Mapped[list["Scan"]] = relationship(back_populates="client", cascade="all, delete-orphan")
    image_assets: Mapped[list["ImageAsset"]] = relationship(back_populates="client", cascade="all, delete-orphan")

class Case(Base):
    __tablename__ = "cases"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    case_key: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(30), default="OPEN")
    priority: Mapped[str] = mapped_column(String(20), default="NORMAL")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc, onupdate=now_utc)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    client: Mapped["Client"] = relationship()
    events: Mapped[list["CaseEvent"]] = relationship(back_populates="case", cascade="all, delete-orphan")

class CaseEvent(Base):
    __tablename__ = "case_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("cases.id", ondelete="CASCADE"), nullable=False)
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)
    message: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)
    case: Mapped["Case"] = relationship(back_populates="events")

class Identity(Base):
    __tablename__ = "identities"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    kind: Mapped[str] = mapped_column(String(30), nullable=False)
    value: Mapped[str] = mapped_column(String(320), nullable=False)
    normalized_value: Mapped[str] = mapped_column(String(320), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    source: Mapped[str] = mapped_column(String(120), default="OPERATOR")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc, onupdate=now_utc)
    client: Mapped[Client] = relationship(back_populates="identities")

class Source(Base):
    __tablename__ = "sources"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(140), nullable=False)
    slug: Mapped[str | None] = mapped_column(String(160), nullable=True, unique=True)
    domain: Mapped[str] = mapped_column(String(140), nullable=False)
    official_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    category: Mapped[str] = mapped_column(String(50), default="OTHER")
    source_type: Mapped[str] = mapped_column(String(120), default="DISCOVERY")
    description: Mapped[str] = mapped_column(Text, default="")
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    search_supported: Mapped[bool] = mapped_column(Boolean, default=False)
    breach_check_supported: Mapped[bool] = mapped_column(Boolean, default=False)
    profile_check_supported: Mapped[bool] = mapped_column(Boolean, default=False)
    removal_supported: Mapped[bool] = mapped_column(Boolean, default=False)
    api_available: Mapped[str] = mapped_column(String(20), default="unknown")
    api_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    api_documentation_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    search_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    search_url_template: Mapped[str | None] = mapped_column(String(700), nullable=True)
    privacy_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    removal_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    account_deletion_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    terms_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    automation_supported: Mapped[str] = mapped_column(String(20), default="unknown")
    automation_policy: Mapped[str] = mapped_column(Text, default="unknown")
    requires_login: Mapped[bool] = mapped_column(Boolean, default=False)
    requires_email: Mapped[bool] = mapped_column(Boolean, default=False)
    requires_phone: Mapped[bool] = mapped_column(Boolean, default=False)
    requires_identity_verification: Mapped[bool] = mapped_column(Boolean, default=False)
    requires_manual_confirmation: Mapped[bool] = mapped_column(Boolean, default=True)
    manual_action_required: Mapped[bool] = mapped_column(Boolean, default=True)
    data_types: Mapped[str] = mapped_column(Text, default="OTHER")
    removal_method: Mapped[str | None] = mapped_column(String(40), nullable=True)
    risk_level: Mapped[str] = mapped_column(String(20), default="MEDIUM")
    status: Mapped[str] = mapped_column(String(30), default="REQUIRES_REVIEW")
    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    verification_notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc, onupdate=now_utc)
    documentation_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, default="")

class IdentityNode(Base):
    __tablename__ = "identity_nodes"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    node_type: Mapped[str] = mapped_column(String(30), nullable=False)
    label: Mapped[str] = mapped_column(String(320), nullable=False)
    normalized_label: Mapped[str] = mapped_column(String(320), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)

class IdentityEdge(Base):
    __tablename__ = "identity_edges"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    from_node_id: Mapped[int] = mapped_column(ForeignKey("identity_nodes.id", ondelete="CASCADE"), nullable=False)
    to_node_id: Mapped[int] = mapped_column(ForeignKey("identity_nodes.id", ondelete="CASCADE"), nullable=False)
    relation: Mapped[str] = mapped_column(String(40), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    explanation: Mapped[str] = mapped_column(Text, default="")
    evidence_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)

class FindingOccurrence(Base):
    __tablename__ = "finding_occurrences"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    finding_id: Mapped[int] = mapped_column(ForeignKey("findings.id", ondelete="CASCADE"), nullable=False)
    url: Mapped[str] = mapped_column(String(700), nullable=False)
    title: Mapped[str] = mapped_column(String(240), default="")
    first_seen_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)

class Evidence(Base):
    __tablename__ = "evidence"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    finding_id: Mapped[int] = mapped_column(ForeignKey("findings.id", ondelete="CASCADE"), nullable=False)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("sources.id"), nullable=True)
    url: Mapped[str | None] = mapped_column(String(700), nullable=True)
    title: Mapped[str] = mapped_column(String(240), default="")
    captured_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)
    screenshot_path: Mapped[str | None] = mapped_column(String(700), nullable=True)
    html_snapshot_path: Mapped[str | None] = mapped_column(String(700), nullable=True)
    content_excerpt: Mapped[str] = mapped_column(Text, default="")
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    metadata_json: Mapped[str] = mapped_column("metadata", Text, default="{}")

class RiskScore(Base):
    __tablename__ = "risk_scores"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    case_id: Mapped[int | None] = mapped_column(ForeignKey("cases.id", ondelete="SET NULL"), nullable=True)
    score: Mapped[int] = mapped_column(Integer, default=0)
    level: Mapped[str] = mapped_column(String(20), default="LOW")
    explanation: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)

class PrivacyScoreSnapshot(Base):
    __tablename__ = "privacy_scores"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    score: Mapped[int] = mapped_column(Integer, default=100)
    previous_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    change: Mapped[int] = mapped_column(Integer, default=0)
    trend: Mapped[str] = mapped_column(String(20), default="STABLE")
    attack_surface: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)

class ImageAsset(Base):
    __tablename__ = "image_assets"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    case_id: Mapped[int | None] = mapped_column(ForeignKey("cases.id", ondelete="SET NULL"), nullable=True)
    original_name: Mapped[str] = mapped_column(String(240), default="upload")
    mime_type: Mapped[str] = mapped_column(String(80), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, default=0)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    stored_path: Mapped[str] = mapped_column(String(700), nullable=False)
    consent_confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    retention_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    corpus_role: Mapped[str] = mapped_column(String(20), default="QUERY")
    source_url: Mapped[str | None] = mapped_column(String(700), nullable=True)
    source_title: Mapped[str | None] = mapped_column(String(240), nullable=True)
    phash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    dhash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    whash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    colorhash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)
    client: Mapped[Client] = relationship(back_populates="image_assets")
    searches: Mapped[list["ImageSearchRun"]] = relationship(back_populates="image_asset", cascade="all, delete-orphan")


class ImageSearchRun(Base):
    __tablename__ = "image_search_runs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    image_asset_id: Mapped[int] = mapped_column(ForeignKey("image_assets.id", ondelete="CASCADE"), nullable=False)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="RUNNING")
    provider: Mapped[str] = mapped_column(String(80), default="")
    findings_count: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str] = mapped_column(String(500), default="")
    requested_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    image_asset: Mapped[ImageAsset] = relationship(back_populates="searches")
    source: Mapped[Source] = relationship()


class Scan(Base):
    __tablename__ = "scans"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    case_id: Mapped[int | None] = mapped_column(ForeignKey("cases.id", ondelete="SET NULL"), nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="COMPLETED")
    identifiers_count: Mapped[int] = mapped_column(Integer, default=0)
    findings_count: Mapped[int] = mapped_column(Integer, default=0)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    client: Mapped[Client] = relationship(back_populates="scans")
    findings: Mapped[list["Finding"]] = relationship(back_populates="scan")
    forensic_runs: Mapped[list["ForensicScan"]] = relationship(back_populates="scan", cascade="all, delete-orphan")


class ForensicScan(Base):
    __tablename__ = "forensic_scans"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    scan_id: Mapped[int] = mapped_column(ForeignKey("scans.id", ondelete="CASCADE"), nullable=False, unique=True)
    identity_id: Mapped[int] = mapped_column(ForeignKey("identities.id", ondelete="CASCADE"), nullable=False)
    external_scan_id: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    target_type: Mapped[str] = mapped_column(String(30), nullable=False)
    modules_json: Mapped[str] = mapped_column(Text, default="[]")
    status: Mapped[str] = mapped_column(String(40), default="STARTING")
    findings_ingested: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str] = mapped_column(String(500), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc, onupdate=now_utc)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    scan: Mapped["Scan"] = relationship(back_populates="forensic_runs")
    identity: Mapped["Identity"] = relationship()

class Finding(Base):
    __tablename__ = "findings"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    case_id: Mapped[int | None] = mapped_column(ForeignKey("cases.id", ondelete="SET NULL"), nullable=True)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("sources.id"), nullable=True)
    scan_id: Mapped[int | None] = mapped_column(ForeignKey("scans.id", ondelete="SET NULL"), nullable=True)
    identity_id: Mapped[int | None] = mapped_column(ForeignKey("identities.id", ondelete="SET NULL"), nullable=True)
    image_asset_id: Mapped[int | None] = mapped_column(ForeignKey("image_assets.id", ondelete="SET NULL"), nullable=True)
    match_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    url: Mapped[str] = mapped_column(String(700), nullable=False)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    related_identifier: Mapped[str] = mapped_column(String(320), default="")
    category: Mapped[str] = mapped_column(String(60), default="Other")
    risk: Mapped[str] = mapped_column(String(20), default="LOW")
    confidence: Mapped[float] = mapped_column(Float, default=0.75)
    status: Mapped[str] = mapped_column(String(30), default="NEW")
    review_decision: Mapped[str | None] = mapped_column(String(20), nullable=True)
    review_note: Mapped[str] = mapped_column(Text, default="")
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="")
    first_seen_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)
    last_checked_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)
    client: Mapped[Client] = relationship(back_populates="findings")
    source: Mapped[Source | None] = relationship()
    scan: Mapped[Scan | None] = relationship(back_populates="findings")
    identity: Mapped[Identity | None] = relationship()
    image_asset: Mapped[ImageAsset | None] = relationship()
    removals: Mapped[list["RemovalRequest"]] = relationship(back_populates="finding", cascade="all, delete-orphan")

class RemovalRequest(Base):
    __tablename__ = "removal_requests"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    finding_id: Mapped[int] = mapped_column(ForeignKey("findings.id", ondelete="CASCADE"), nullable=False)
    method: Mapped[str] = mapped_column(String(40), default="MANUAL")
    status: Mapped[str] = mapped_column(String(30), default="PENDING")
    reason: Mapped[str] = mapped_column(String(320), default="Informação pessoal.")
    notes: Mapped[str] = mapped_column(Text, default="")
    requested_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    finding: Mapped[Finding] = relationship(back_populates="removals")

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    action: Mapped[str] = mapped_column(String(60), nullable=False)
    entity: Mapped[str] = mapped_column(String(60), default="system")
    entity_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    message: Mapped[str] = mapped_column(String(500), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)

class PaymentOrder(Base):
    __tablename__ = "payment_orders"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    plan: Mapped[str] = mapped_column(String(30), default="PREMIUM")
    status: Mapped[str] = mapped_column(String(40), default="PENDING")
    chain_id: Mapped[int] = mapped_column(Integer, default=137)
    token_address: Mapped[str] = mapped_column(String(42), nullable=False)
    receiver_address: Mapped[str] = mapped_column(String(42), nullable=False)
    amount_atomic: Mapped[int] = mapped_column(Integer, nullable=False)
    required_confirmations: Mapped[int] = mapped_column(Integer, default=12)
    confirmations: Mapped[int] = mapped_column(Integer, default=0)
    created_block: Mapped[int] = mapped_column(Integer, nullable=False)
    last_checked_block: Mapped[int] = mapped_column(Integer, nullable=False)
    confirmed_block: Mapped[int | None] = mapped_column(Integer, nullable=True)
    transaction_hash: Mapped[str | None] = mapped_column(String(66), unique=True, nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    premium_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)
