from datetime import datetime, timedelta, timezone
from pathlib import Path
import asyncio
import hashlib
import os
import shutil
import csv
import io
import json
import uuid
import httpx
from PIL import Image, ImageOps, UnidentifiedImageError
from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy import func, inspect, select, text
from sqlalchemy.orm import Session, joinedload

from .database import Base, engine, get_db
from .models import AuditLog, Case, CaseEvent, Client, Evidence, Finding, FindingOccurrence, ForensicScan, Identity, IdentityEdge, IdentityNode, ImageAsset, ImageSearchRun, PaymentOrder, PrivacyScoreSnapshot, RemovalRequest, RiskScore, Scan, Source, now_utc
from .schemas import CandidateReviewUpdate, CaseCreate, CaseStatusUpdate, ClientCreate, EvidenceCreate, FindingOut, ForensicScanCreate, HIBPCheckCreate, IdentityCreate, IdentityOut, ImageAssetOut, ImageSearchCreate, ImageSearchRunOut, MonitoringRunCreate, PaymentOrderCreate, RemovalCreate, ScanCreate, SourceCreate, StatusUpdate
from .scanners.http_search import ConfiguredHttpSearchConnector
from .connectors.hibp import HIBPApiError, HIBPConfigurationError, check_email_breach
from .connectors.public_apis import OfficialApiConfigurationError, OfficialApiError, search_github, search_reddit, search_x, search_youtube
from .connectors.image_search import ImageSearchConfigurationError, ImageSearchHit, search_faceseek_public_url, search_google_vision
from .source_catalog import seed_sources
from .engines.evidence import sha256_file, write_evidence
from .engines.graph import build_identity_graph
from .engines.correlation import build_correlation, explain_finding_confidence
from .engines.risk import attack_surface, calculate_risk
from .plugins.registry import load_plugins
from .services.privacy import calculate_privacy_score, normalize_identifier, risk_summary
from .services.image_hashes import calculate_hashes, calculate_region_hashes, hamming_distance
from .services.payment_monitor import monitor_pending_payments
from .services.premium import PaymentVerificationError, create_payment_order, enforce_client_limit, enforce_scan_limit, license_payload, order_payload, payment_config, require_premium, verify_order
from .services.forensic import ForensicAdapterError, ForensicPolicyError, get_spiderfoot_events, get_spiderfoot_scan_status, prepare_target, spiderfoot_base_url, start_spiderfoot_scan
from .reporting import build_privacy_report

app = FastAPI(title="ZEUS Privacy API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173", "http://127.0.0.1:8081", "http://localhost:8081"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type"],
)

ROOT = Path(__file__).resolve().parents[2]
REPORT_DIR = ROOT / "data" / "reports"
EXPORT_DIR = ROOT / "data" / "exports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)
EXPORT_DIR.mkdir(parents=True, exist_ok=True)
IMAGE_DIR = ROOT / "data" / "images"
IMAGE_DIR.mkdir(parents=True, exist_ok=True)
IMAGE_UPLOAD_MAX_BYTES = int(os.getenv("ZEUS_IMAGE_MAX_BYTES", str(10 * 1024 * 1024)))
ALLOWED_IMAGE_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}

payment_monitor_stop = asyncio.Event()
payment_monitor_task: asyncio.Task | None = None

@app.on_event("startup")
async def startup():
    # O sistema inicia vazio. Clientes, fontes e auditorias são sempre cadastrados pelo operador.
    Base.metadata.create_all(bind=engine)
    migrate_sources_schema()
    with Session(engine) as db:
        seed_sources(db)
    global payment_monitor_task
    payment_monitor_task = asyncio.create_task(monitor_pending_payments(payment_monitor_stop))

@app.on_event("shutdown")
async def shutdown():
    payment_monitor_stop.set()
    if payment_monitor_task:
        await payment_monitor_task


def migrate_sources_schema():
    columns = {column["name"] for column in inspect(engine).get_columns("sources")}
    additions = {
        "slug": "VARCHAR(160)", "official_url": "VARCHAR(500)", "source_type": "VARCHAR(120)", "description": "TEXT",
        "breach_check_supported": "BOOLEAN", "profile_check_supported": "BOOLEAN", "api_available": "VARCHAR(20)",
        "api_type": "VARCHAR(40)", "api_documentation_url": "VARCHAR(500)", "search_url": "VARCHAR(500)",
        "privacy_url": "VARCHAR(500)", "account_deletion_url": "VARCHAR(500)", "terms_url": "VARCHAR(500)",
        "automation_policy": "TEXT", "requires_login": "BOOLEAN", "requires_email": "BOOLEAN", "requires_phone": "BOOLEAN",
        "requires_identity_verification": "BOOLEAN", "requires_manual_confirmation": "BOOLEAN", "data_types": "TEXT",
        "risk_level": "VARCHAR(20)", "status": "VARCHAR(30)", "last_verified_at": "DATETIME", "verification_notes": "TEXT",
        "created_at": "DATETIME", "updated_at": "DATETIME", "search_url_template": "VARCHAR(700)", "removal_method": "VARCHAR(40)",
    }
    with engine.begin() as connection:
        for name, sql_type in additions.items():
            if name not in columns:
                connection.execute(text(f"ALTER TABLE sources ADD COLUMN {name} {sql_type}"))
        table_additions = {
            "identities": {"confidence": "FLOAT", "source": "VARCHAR(120)", "updated_at": "DATETIME"},
            "scans": {"case_id": "INTEGER"},
            "findings": {"case_id": "INTEGER", "review_decision": "VARCHAR(20)", "review_note": "TEXT", "reviewed_at": "DATETIME", "image_asset_id": "INTEGER", "match_type": "VARCHAR(40)"},
            "image_assets": {"corpus_role": "VARCHAR(20)", "source_url": "VARCHAR(700)", "source_title": "VARCHAR(240)", "phash": "VARCHAR(128)", "dhash": "VARCHAR(128)", "whash": "VARCHAR(128)", "colorhash": "VARCHAR(128)"},
        }
        for table, table_columns in table_additions.items():
            existing = {column["name"] for column in inspect(engine).get_columns(table)}
            for name, sql_type in table_columns.items():
                if name not in existing:
                    connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {sql_type}"))
        connection.execute(text("UPDATE image_assets SET corpus_role = 'QUERY' WHERE corpus_role IS NULL"))
        # Registros criados antes da V3 podem ter recebido as colunas novas como NULL.
        # Preenche apenas valores ausentes, sem alterar dados informados pelo operador.
        connection.execute(text("UPDATE identities SET confidence = 1.0 WHERE confidence IS NULL"))
        connection.execute(text("UPDATE identities SET source = 'OPERATOR' WHERE source IS NULL"))
        # Atualiza apenas fontes legadas ainda sem template; configurações do operador prevalecem.
        connection.execute(text("UPDATE sources SET search_supported = 1, search_url_template = 'https://www.google.com/search?q={query}', automation_supported = 'restricted', status = 'REQUIRES_REVIEW' WHERE slug = 'google-search' AND (search_url_template IS NULL OR search_url_template = '')"))
        connection.execute(text("UPDATE sources SET search_supported = 1, search_url_template = 'https://www.bing.com/search?q={query}', automation_supported = 'restricted', status = 'REQUIRES_REVIEW' WHERE slug = 'bing' AND (search_url_template IS NULL OR search_url_template = '')"))
        connection.execute(text("UPDATE sources SET api_available = 'true', api_type = 'REST', api_documentation_url = 'https://docs.github.com/en/rest/search/search#search-users', search_supported = 1, automation_supported = 'restricted', requires_login = 0, manual_action_required = 0, status = 'ACTIVE', verification_notes = 'REST API oficial permite pesquisa de usuários publicamente visíveis; token opcional para recursos públicos.' WHERE slug = 'github' AND search_supported = 0 AND (api_available IS NULL OR api_available = 'unknown')"))
        connection.execute(text("UPDATE sources SET api_available = 'true', api_type = 'REST', api_documentation_url = 'https://developers.google.com/youtube/v3/docs/search/list', search_supported = 1, automation_supported = 'restricted', requires_login = 0, manual_action_required = 0, status = 'REQUIRES_CONFIGURATION', verification_notes = 'YouTube Data API oficial; exige YOUTUBE_API_KEY e quota configurada. Sem scraping.' WHERE slug = 'youtube' AND search_supported = 0 AND (api_available IS NULL OR api_available = 'unknown')"))
        connection.execute(text("UPDATE sources SET api_available = 'true', api_type = 'REST', api_documentation_url = 'https://docs.x.com/x-api/users/lookup-by-username', search_supported = 1, automation_supported = 'restricted', requires_login = 0, manual_action_required = 0, status = 'REQUIRES_CONFIGURATION', verification_notes = 'API X por username; exige X_BEARER_TOKEN e limites do plano.' WHERE slug = 'x' AND search_supported = 0 AND (api_available IS NULL OR api_available = 'unknown')"))
        connection.execute(text("UPDATE sources SET api_available = 'true', api_type = 'REST/OAUTH', api_documentation_url = 'https://support.reddithelp.com/hc/en-us/articles/16160319875092-Reddit-Data-API-Wiki', search_supported = 1, automation_supported = 'restricted', requires_login = 0, manual_action_required = 0, status = 'REQUIRES_CONFIGURATION', verification_notes = 'Reddit Data API exige OAuth, User-Agent e respeito aos termos e limites.' WHERE slug = 'reddit' AND search_supported = 0 AND (api_available IS NULL OR api_available = 'unknown')"))

def identity_payload(identity: Identity):
    return {
        "id": identity.id,
        "client_id": identity.client_id,
        "kind": identity.kind,
        "value": identity.value,
        "confidence": identity.confidence if identity.confidence is not None else 1.0,
        "source": identity.source or "OPERATOR",
        "normalized_value": identity.normalized_value,
        "created_at": identity.created_at,
    }

def log(db: Session, action: str, entity: str, entity_id: int | None = None, message: str = ""):
    db.add(AuditLog(action=action, entity=entity, entity_id=entity_id, message=message))


def _safe_image_bytes(raw: bytes, content_type: str) -> tuple[bytes, str, int, int]:
    if not raw or len(raw) > IMAGE_UPLOAD_MAX_BYTES:
        raise HTTPException(413, "A imagem excede o limite local permitido ou está vazia")
    if content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(415, "Formato não permitido; use JPEG, PNG ou WebP")
    try:
        with Image.open(io.BytesIO(raw)) as image:
            image = ImageOps.exif_transpose(image)
            width, height = image.size
            if width < 32 or height < 32 or width > 12000 or height > 12000:
                raise HTTPException(400, "Dimensões de imagem fora do intervalo permitido")
            normalized = image.convert("RGB") if content_type == "image/jpeg" else image.copy()
            output = io.BytesIO()
            normalized.save(output, format="JPEG" if content_type == "image/jpeg" else image.format or "PNG", optimize=True)
            cleaned = output.getvalue()
    except UnidentifiedImageError as error:
        raise HTTPException(400, "O arquivo não é uma imagem válida") from error
    if len(cleaned) > IMAGE_UPLOAD_MAX_BYTES:
        raise HTTPException(413, "A imagem normalizada excede o limite local permitido")
    return cleaned, "image/jpeg" if content_type == "image/jpeg" else content_type, width, height


def _image_hashes(raw: bytes) -> dict[str, str]:
    return calculate_hashes(raw)


def _hash_distance(left: str | None, right: str | None) -> int | None:
    if not left or not right:
        return None
    try:
        return hamming_distance(left, right)
    except (TypeError, ValueError):
        return None


def _image_asset_payload(db: Session, asset: ImageAsset):
    return {
        "id": asset.id,
        "client_id": asset.client_id,
        "case_id": asset.case_id,
        "original_name": asset.original_name,
        "mime_type": asset.mime_type,
        "file_size": asset.file_size,
        "sha256": asset.sha256,
        "consent_confirmed": asset.consent_confirmed,
        "retention_until": asset.retention_until,
        "corpus_role": asset.corpus_role or "QUERY",
        "source_url": asset.source_url,
        "source_title": asset.source_title,
        "phash": asset.phash,
        "dhash": asset.dhash,
        "whash": asset.whash,
        "colorhash": asset.colorhash,
        "created_at": asset.created_at,
        "searches_count": db.scalar(select(func.count(ImageSearchRun.id)).where(ImageSearchRun.image_asset_id == asset.id)) or 0,
    }


@app.get("/api/health")
def health():
    return {"status": "ok", "mode": "local-first", "database": "SQLite"}

@app.get("/api/health/deep")
def deep_health(db: Session = Depends(get_db)):
    storage_paths = [ROOT / "data", ROOT / "data" / "database"]
    storage_ok = all(path.exists() and path.is_dir() for path in storage_paths)
    browser_roots = [Path(os.getenv("PLAYWRIGHT_BROWSERS_PATH", "")), Path.home() / "AppData" / "Local" / "ms-playwright"]
    browser_ok = bool(shutil.which("chromium") or shutil.which("chrome") or shutil.which("msedge") or any(root.exists() and any(root.glob("chromium-*")) for root in browser_roots if str(root)))
    connectors = {"have_i_been_pwned": "CONFIGURED" if os.getenv("HIBP_API_KEY") else "REQUIRES_API_KEY", "google_cloud_vision_web": "CONFIGURED" if (os.getenv("GOOGLE_VISION_API_KEY") or os.getenv("GOOGLE_VISION_ACCESS_TOKEN")) else "REQUIRES_CONFIGURATION", "http_search": "CONFIGURABLE"}
    ai = "CONFIGURED" if os.getenv("OLLAMA_BASE_URL") else "OPTIONAL_NOT_CONFIGURED"
    return {"status": "ok", "database": "SQLite", "filesystem": "OK" if storage_ok else "DEGRADED", "browser": "AVAILABLE" if browser_ok else "NOT_DETECTED", "connectors": connectors, "ai": ai, "storage": "LOCAL"}

@app.get("/api/plugins")
def list_plugins():
    return load_plugins(ROOT)

@app.get("/api/dashboard")
def dashboard(db: Session = Depends(get_db)):
    findings = list(db.scalars(select(Finding)).all())
    clients = db.scalar(select(func.count(Client.id))) or 0
    audits = db.scalar(select(func.count(Scan.id))) or 0
    removals_pending = db.scalar(select(func.count(RemovalRequest.id)).where(RemovalRequest.status.in_(["PENDING", "PENDING_HUMAN_ACTION", "IN_PROGRESS"]))) or 0
    removed = sum(1 for f in findings if f.status == "REMOVED")
    score, explanation = calculate_privacy_score(findings)
    removal_total = db.scalar(select(func.count(RemovalRequest.id))) or 0
    return {"clients": clients, "cases": db.scalar(select(func.count(Case.id))) or 0, "audits": audits, "exposures": len(findings), "critical": sum(1 for f in findings if f.risk == "CRITICAL"), "high_risk": sum(1 for f in findings if f.risk in {"CRITICAL", "HIGH"}), "pending_removals": removals_pending, "removals": removal_total, "removal_success_rate": round((removed / len(findings)) * 100, 1) if findings else 0, "removed": removed, "privacy_score": score, "score_explanation": explanation, "attack_surface": attack_surface(findings), "risk_summary": risk_summary(findings), "recent_findings": [finding_payload(db, f) for f in sorted(findings, key=lambda x: x.last_checked_at, reverse=True)[:6]]}

def client_payload(db: Session, client: Client):
    return {"id": client.id, "name": client.name, "notes": client.notes or "", "status": client.status, "created_at": client.created_at, "identities_count": db.scalar(select(func.count(Identity.id)).where(Identity.client_id == client.id)) or 0, "findings_count": db.scalar(select(func.count(Finding.id)).where(Finding.client_id == client.id)) or 0}

def case_payload(case: Case, include_timeline: bool = False):
    payload = {"id": case.id, "case_key": case.case_key, "client_id": case.client_id, "title": case.title, "description": case.description or "", "status": case.status, "priority": case.priority, "created_at": case.created_at, "updated_at": case.updated_at, "closed_at": case.closed_at}
    if include_timeline:
        payload["timeline"] = [{"id": event.id, "event_type": event.event_type, "message": event.message, "created_at": event.created_at} for event in sorted(case.events, key=lambda item: item.created_at)]
    return payload

@app.get("/api/cases")
def list_cases(client_id: int | None = None, status: str | None = None, db: Session = Depends(get_db)):
    stmt = select(Case).order_by(Case.updated_at.desc())
    if client_id: stmt = stmt.where(Case.client_id == client_id)
    if status: stmt = stmt.where(Case.status == status.upper())
    return [case_payload(case) for case in db.scalars(stmt).all()]

@app.post("/api/clients/{client_id}/cases", status_code=201)
def create_case(client_id: int, payload: CaseCreate, db: Session = Depends(get_db)):
    if not db.get(Client, client_id): raise HTTPException(404, "Cliente não encontrado")
    case = Case(client_id=client_id, case_key=f"CASE-{datetime.now().year}-{int(now_utc().timestamp() * 1000)}", title=payload.title.strip(), description=payload.description, priority=payload.priority.upper())
    db.add(case); db.flush(); db.add(CaseEvent(case_id=case.id, event_type="CASE_CREATED", message="Case criado pelo operador")); log(db, "CASE_CREATED", "case", case.id, case.title); db.commit(); db.refresh(case)
    return case_payload(case, True)

@app.get("/api/cases/{case_id}")
def get_case(case_id: int, db: Session = Depends(get_db)):
    case = db.get(Case, case_id)
    if not case: raise HTTPException(404, "Case não encontrado")
    return case_payload(case, True)

@app.patch("/api/cases/{case_id}")
def update_case(case_id: int, payload: CaseStatusUpdate, db: Session = Depends(get_db)):
    case = db.get(Case, case_id)
    if not case: raise HTTPException(404, "Case não encontrado")
    allowed = {"OPEN", "IN_PROGRESS", "MONITORING", "RESOLVED", "ARCHIVED"}
    if payload.status.upper() not in allowed: raise HTTPException(400, "Status de Case inválido")
    case.status = payload.status.upper()
    if payload.priority: case.priority = payload.priority.upper()
    if case.status in {"RESOLVED", "ARCHIVED"}: case.closed_at = now_utc()
    db.add(CaseEvent(case_id=case.id, event_type="CASE_STATUS_UPDATED", message=payload.notes or f"Status alterado para {case.status}")); log(db, "CASE_UPDATED", "case", case.id, f"Status {case.status}"); db.commit(); db.refresh(case)
    return case_payload(case, True)

@app.get("/api/clients")
def list_clients(db: Session = Depends(get_db)):
    return [client_payload(db, c) for c in db.scalars(select(Client).order_by(Client.created_at.desc())).all()]

@app.post("/api/clients", status_code=201)
def create_client(payload: ClientCreate, db: Session = Depends(get_db)):
    try:
        enforce_client_limit(db)
    except PaymentVerificationError as error:
        raise HTTPException(402, str(error)) from error
    client = Client(name=payload.name.strip(), notes=payload.notes)
    db.add(client); db.flush(); log(db, "CLIENT_CREATED", "client", client.id, client.name); db.commit(); db.refresh(client)
    return client_payload(db, client)

@app.get("/api/clients/{client_id}")
def get_client(client_id: int, db: Session = Depends(get_db)):
    client = db.get(Client, client_id)
    if not client: raise HTTPException(404, "Cliente não encontrado")
    return {**client_payload(db, client), "identities": [IdentityOut.model_validate(i).model_dump() for i in client.identities]}

@app.delete("/api/clients/{client_id}")
def delete_client(client_id: int, db: Session = Depends(get_db)):
    client = db.get(Client, client_id)
    if not client: raise HTTPException(404, "Cliente não encontrado")
    name = client.name
    for case in db.scalars(select(Case).where(Case.client_id == client_id)).all():
        db.delete(case)
    for asset in db.scalars(select(ImageAsset).where(ImageAsset.client_id == client_id)).all():
        try:
            Path(asset.stored_path).unlink(missing_ok=True)
        except OSError:
            pass
    db.delete(client); log(db, "CLIENT_DELETED", "client", client_id, f"Cliente excluído: {name}"); db.commit()
    return {"ok": True}

@app.get("/api/clients/{client_id}/identities")
def list_identities(client_id: int, db: Session = Depends(get_db)):
    if not db.get(Client, client_id): raise HTTPException(404, "Cliente não encontrado")
    return [IdentityOut.model_validate(identity_payload(i)) for i in db.scalars(select(Identity).where(Identity.client_id == client_id).order_by(Identity.id)).all()]

@app.post("/api/clients/{client_id}/identities", status_code=201)
def create_identity(client_id: int, payload: IdentityCreate, db: Session = Depends(get_db)):
    if not db.get(Client, client_id): raise HTTPException(404, "Cliente não encontrado")
    kind = payload.kind.upper()
    identity = Identity(client_id=client_id, kind=kind, value=payload.value.strip(), normalized_value=normalize_identifier(kind, payload.value), confidence=payload.confidence, source=payload.source)
    db.add(identity); log(db, "IDENTITY_CREATED", "identity", None, f"Identificador {kind} criado para cliente {client_id}"); db.commit(); db.refresh(identity)
    return IdentityOut.model_validate(identity_payload(identity))

@app.delete("/api/identities/{identity_id}")
def delete_identity(identity_id: int, db: Session = Depends(get_db)):
    identity = db.get(Identity, identity_id)
    if not identity: raise HTTPException(404, "Identificador não encontrado")
    db.delete(identity); db.commit(); return {"ok": True}

def finding_payload(db: Session, finding: Finding):
    source_name = finding.source.name if finding.source else "Fonte local"
    client_name = finding.client.name if finding.client else ""
    official_removal_url = None
    if finding.source:
        official_removal_url = finding.source.removal_url or finding.source.account_deletion_url or finding.source.privacy_url or finding.source.official_url
    return {"id": finding.id, "client_id": finding.client_id, "client_name": client_name, "source_id": finding.source_id, "source_name": source_name, "scan_id": finding.scan_id, "identity_id": finding.identity_id, "image_asset_id": finding.image_asset_id, "match_type": finding.match_type, "url": finding.url, "title": finding.title, "description": finding.description, "related_identifier": finding.related_identifier, "category": finding.category, "risk": finding.risk, "confidence": finding.confidence, "status": finding.status, "review_decision": finding.review_decision, "review_note": finding.review_note or "", "reviewed_at": finding.reviewed_at, "official_removal_url": official_removal_url, "source_manual_action_required": bool(finding.source.manual_action_required) if finding.source else True, "confidence_explanation": explain_finding_confidence(finding, finding.source), "notes": finding.notes or "", "first_seen_at": finding.first_seen_at, "last_checked_at": finding.last_checked_at}

@app.get("/api/findings")
def list_findings(client_id: int | None = None, risk: str | None = None, status: str | None = None, db: Session = Depends(get_db)):
    stmt = select(Finding).options(joinedload(Finding.source), joinedload(Finding.client)).order_by(Finding.last_checked_at.desc())
    if client_id: stmt = stmt.where(Finding.client_id == client_id)
    if risk: stmt = stmt.where(Finding.risk == risk.upper())
    if status: stmt = stmt.where(Finding.status == status.upper())
    return [finding_payload(db, f) for f in db.scalars(stmt).all()]

@app.patch("/api/findings/{finding_id}")
def update_finding(finding_id: int, payload: StatusUpdate, db: Session = Depends(get_db)):
    finding = db.get(Finding, finding_id)
    if not finding: raise HTTPException(404, "Exposição não encontrada")
    allowed = {"NEW", "REQUIRES_REVIEW", "REVIEWED", "REMOVAL_AVAILABLE", "REMOVAL_REQUESTED", "REMOVED", "NOT_REMOVABLE", "FALSE_POSITIVE", "PERSISTENT"}
    if payload.status not in allowed: raise HTTPException(400, "Status inválido")
    finding.status = payload.status; finding.notes = payload.notes or finding.notes; finding.last_checked_at = now_utc()
    log(db, "FINDING_UPDATED", "finding", finding.id, f"Status alterado para {finding.status}"); db.commit(); db.refresh(finding)
    return finding_payload(db, finding)

@app.patch("/api/findings/{finding_id}/review")
def review_candidate(finding_id: int, payload: CandidateReviewUpdate, db: Session = Depends(get_db)):
    finding = db.scalar(select(Finding).options(joinedload(Finding.source), joinedload(Finding.client)).where(Finding.id == finding_id))
    if not finding: raise HTTPException(404, "Candidato não encontrado")
    finding.review_decision = payload.decision
    finding.review_note = payload.note.strip()
    finding.reviewed_at = now_utc()
    # A decisão humana não promove o resultado automaticamente a confirmado ou removido.
    finding.status = "REQUIRES_REVIEW"
    finding.last_checked_at = now_utc()
    log(db, "CANDIDATE_REVIEWED", "finding", finding.id, f"Candidato revisado com decisão {payload.decision}")
    db.commit(); db.refresh(finding)
    return finding_payload(db, finding)

@app.get("/api/clients/{client_id}/candidate-report")
def candidate_report(client_id: int, db: Session = Depends(get_db)):
    client = db.get(Client, client_id)
    if not client: raise HTTPException(404, "Cliente não encontrado")
    identities = list(db.scalars(select(Identity).where(Identity.client_id == client_id).order_by(Identity.id)).all())
    findings = list(db.scalars(select(Finding).options(joinedload(Finding.source), joinedload(Finding.client)).where(Finding.client_id == client_id).order_by(Finding.last_checked_at.desc())).all())
    candidates = []
    for finding in findings:
        source = finding.source
        source_category = source.category if source else "OTHER"
        # Exclui metadados de breach do relatório de perfis; não são perfis públicos.
        if finding.category == "BREACH":
            continue
        item = finding_payload(db, finding)
        item["candidate_status"] = "PENDING_REVIEW" if not finding.review_decision else finding.review_decision
        item["source_category"] = source_category
        item["review_url"] = finding.url
        candidates.append(item)
    return {"client_id": client.id, "client_name": client.name, "identifiers_count": len(identities), "identifier_kinds": sorted({identity.kind for identity in identities}), "ready_for_discovery": bool(identities), "candidates": candidates}

@app.get("/api/findings/{finding_id}/evidence")
def list_evidence(finding_id: int, db: Session = Depends(get_db)):
    if not db.get(Finding, finding_id): raise HTTPException(404, "Exposição não encontrada")
    return [{"id": item.id, "finding_id": item.finding_id, "source_id": item.source_id, "url": item.url, "title": item.title, "captured_at": item.captured_at, "screenshot_path": item.screenshot_path, "html_snapshot_path": item.html_snapshot_path, "content_excerpt": item.content_excerpt, "sha256": item.sha256, "metadata": json.loads(item.metadata_json or "{}")} for item in db.scalars(select(Evidence).where(Evidence.finding_id == finding_id).order_by(Evidence.captured_at.desc())).all()]

@app.post("/api/evidence", status_code=201)
def create_evidence(payload: EvidenceCreate, db: Session = Depends(get_db)):
    finding = db.get(Finding, payload.finding_id)
    if not finding: raise HTTPException(404, "Exposição não encontrada")
    path, digest = write_evidence(ROOT, finding.id, payload.content, payload.metadata)
    relative_path = str(path.relative_to(ROOT))
    evidence = Evidence(finding_id=finding.id, source_id=finding.source_id, url=payload.url or finding.url, title=payload.title or finding.title, content_excerpt=payload.content[:1000], sha256=digest, html_snapshot_path=relative_path, metadata_json=json.dumps(payload.metadata, ensure_ascii=False))
    db.add(evidence); db.flush(); log(db, "EVIDENCE_CAPTURED", "evidence", evidence.id, f"Evidência local criada para finding {finding.id}"); db.commit(); db.refresh(evidence)
    return {"id": evidence.id, "finding_id": evidence.finding_id, "sha256": evidence.sha256, "path": relative_path, "captured_at": evidence.captured_at}

@app.post("/api/evidence/{evidence_id}/verify")
def verify_evidence(evidence_id: int, db: Session = Depends(get_db)):
    evidence = db.get(Evidence, evidence_id)
    if not evidence: raise HTTPException(404, "Evidência não encontrada")
    path = (ROOT / (evidence.html_snapshot_path or "")).resolve()
    if not path.is_relative_to(ROOT.resolve()) or not path.exists(): return {"id": evidence.id, "valid": False, "reason": "Arquivo de evidência ausente ou caminho inválido"}
    current = sha256_file(path)
    return {"id": evidence.id, "valid": current == evidence.sha256, "stored_sha256": evidence.sha256, "current_sha256": current}

@app.get("/api/clients/{client_id}/identity-graph")
def identity_graph(client_id: int, db: Session = Depends(get_db)):
    client = db.get(Client, client_id)
    if not client: raise HTTPException(404, "Cliente não encontrado")
    identities = list(db.scalars(select(Identity).where(Identity.client_id == client_id)).all())
    findings = list(db.scalars(select(Finding).where(Finding.client_id == client_id)).all())
    return build_identity_graph(client_id, identities, findings)

@app.get("/api/clients/{client_id}/correlation")
def client_correlation(client_id: int, db: Session = Depends(get_db)):
    client = db.get(Client, client_id)
    if not client: raise HTTPException(404, "Cliente não encontrado")
    identities = list(db.scalars(select(Identity).where(Identity.client_id == client_id)).all())
    findings = list(db.scalars(select(Finding).options(joinedload(Finding.source)).where(Finding.client_id == client_id).order_by(Finding.last_checked_at.desc())).all())
    result = build_correlation(identities, findings)
    result["client_id"] = client_id
    result["client_name"] = client.name
    return result

@app.post("/api/clients/{client_id}/risk-score")
def calculate_client_risk(client_id: int, case_id: int | None = None, db: Session = Depends(get_db)):
    if not db.get(Client, client_id): raise HTTPException(404, "Cliente não encontrado")
    findings = list(db.scalars(select(Finding).where(Finding.client_id == client_id)).all())
    result = calculate_risk(findings)
    item = RiskScore(client_id=client_id, case_id=case_id, score=result["score"], level=result["level"], explanation=result["explanation"])
    db.add(item); log(db, "RISK_CALCULATED", "risk_score", client_id, f"Risk {result['score']} ({result['level']})"); db.commit(); db.refresh(item)
    return {"id": item.id, "client_id": client_id, **result, "created_at": item.created_at}

@app.get("/api/clients/{client_id}/risk-score")
def get_client_risk(client_id: int, db: Session = Depends(get_db)):
    item = db.scalar(select(RiskScore).where(RiskScore.client_id == client_id).order_by(RiskScore.created_at.desc()))
    if not item: return {"client_id": client_id, "score": 0, "level": "LOW", "explanation": "Nenhum cálculo registrado."}
    return {"id": item.id, "client_id": item.client_id, "case_id": item.case_id, "score": item.score, "level": item.level, "explanation": item.explanation, "created_at": item.created_at}

@app.post("/api/clients/{client_id}/privacy-score")
def calculate_client_privacy_score(client_id: int, db: Session = Depends(get_db)):
    if not db.get(Client, client_id): raise HTTPException(404, "Cliente não encontrado")
    findings = list(db.scalars(select(Finding).where(Finding.client_id == client_id)).all())
    score, explanation = calculate_privacy_score(findings)
    previous = db.scalar(select(PrivacyScoreSnapshot).where(PrivacyScoreSnapshot.client_id == client_id).order_by(PrivacyScoreSnapshot.created_at.desc()))
    previous_value = previous.score if previous else None
    change = score - previous_value if previous_value is not None else 0
    trend = "UP" if change > 0 else "DOWN" if change < 0 else "STABLE"
    item = PrivacyScoreSnapshot(client_id=client_id, score=score, previous_score=previous_value, change=change, trend=trend, attack_surface=json.dumps(attack_surface(findings), ensure_ascii=False))
    db.add(item); db.commit(); db.refresh(item)
    return {"id": item.id, "client_id": client_id, "score": score, "previous_score": previous_value, "change": change, "trend": trend, "explanation": explanation, "attack_surface": attack_surface(findings), "created_at": item.created_at}

@app.get("/api/clients/{client_id}/privacy-score")
def get_client_privacy_score(client_id: int, db: Session = Depends(get_db)):
    items = db.scalars(select(PrivacyScoreSnapshot).where(PrivacyScoreSnapshot.client_id == client_id).order_by(PrivacyScoreSnapshot.created_at.desc()).limit(30)).all()
    if not items: return {"client_id": client_id, "current_score": 100, "previous_score": None, "change": 0, "trend": "STABLE", "history": []}
    current = items[0]
    return {"client_id": client_id, "current_score": current.score, "previous_score": current.previous_score, "change": current.change, "trend": current.trend, "attack_surface": json.loads(current.attack_surface or "{}"), "history": [{"score": item.score, "change": item.change, "trend": item.trend, "created_at": item.created_at} for item in items]}

@app.post("/api/monitoring/run")
def run_monitoring(payload: MonitoringRunCreate, db: Session = Depends(get_db)):
    result = create_scan(ScanCreate(client_id=payload.client_id, source_ids=payload.source_ids), db)
    findings = list(db.scalars(select(Finding).where(Finding.client_id == payload.client_id)).all())
    return {"mode": "ONE_TIME", "scan": result, "comparison": {"new": len([item for item in findings if item.status == "NEW"]), "persistent": len([item for item in findings if item.status == "PERSISTENT"]), "removed": len([item for item in findings if item.status == "REMOVED"])}}

def source_payload(source: Source):
    return {"id": source.id, "name": source.name, "slug": source.slug, "domain": source.domain, "official_url": source.official_url, "category": source.category, "source_type": source.source_type, "description": source.description or "", "enabled": source.enabled, "search_supported": source.search_supported, "breach_check_supported": source.breach_check_supported, "profile_check_supported": source.profile_check_supported, "removal_supported": source.removal_supported, "api_available": source.api_available, "api_type": source.api_type, "api_documentation_url": source.api_documentation_url, "search_url": source.search_url, "search_url_template": source.search_url_template, "privacy_url": source.privacy_url, "removal_url": source.removal_url, "account_deletion_url": source.account_deletion_url, "terms_url": source.terms_url, "automation_supported": source.automation_supported, "automation_policy": source.automation_policy, "requires_login": source.requires_login, "requires_email": source.requires_email, "requires_phone": source.requires_phone, "requires_identity_verification": source.requires_identity_verification, "requires_manual_confirmation": source.requires_manual_confirmation, "manual_action_required": source.manual_action_required, "data_types": source.data_types, "removal_method": source.removal_method, "risk_level": source.risk_level, "status": source.status, "last_verified_at": source.last_verified_at, "verification_notes": source.verification_notes or "", "documentation_url": source.documentation_url, "notes": source.notes or ""}

@app.get("/api/sources")
def list_sources(category: str | None = None, source_type: str | None = None, api_available: str | None = None, removal_supported: bool | None = None, automation_supported: str | None = None, status: str | None = None, enabled: bool | None = None, search: str | None = None, db: Session = Depends(get_db)):
    stmt = select(Source).order_by(Source.name)
    if category: stmt = stmt.where(Source.category == category.upper())
    if source_type: stmt = stmt.where(Source.source_type.ilike(f"%{source_type.strip()}%"))
    if api_available: stmt = stmt.where(Source.api_available == api_available.lower())
    if removal_supported is not None: stmt = stmt.where(Source.removal_supported == removal_supported)
    if automation_supported: stmt = stmt.where(Source.automation_supported == automation_supported.lower())
    if status: stmt = stmt.where(Source.status == status.upper())
    if enabled is not None: stmt = stmt.where(Source.enabled == enabled)
    sources = list(db.scalars(stmt).all())
    if search:
        needle = search.casefold()
        sources = [s for s in sources if needle in s.name.casefold() or needle in s.domain.casefold()]
    return [source_payload(s) for s in sources]

@app.get("/api/sources/{source_id}")
def get_source(source_id: int, db: Session = Depends(get_db)):
    source = db.get(Source, source_id)
    if not source: raise HTTPException(404, "Fonte não encontrada")
    return source_payload(source)

@app.post("/api/sources", status_code=201)
def create_source(payload: SourceCreate, db: Session = Depends(get_db)):
    data = payload.model_dump()
    data["slug"] = data.get("slug") or data["name"].strip().casefold().replace(" ", "-")
    source = Source(**data)
    db.add(source); db.flush(); log(db, "SOURCE_CREATED", "source", source.id, f"Fonte cadastrada pelo operador: {source.name}"); db.commit(); db.refresh(source)
    return source_payload(source)

@app.put("/api/sources/{source_id}")
def update_source(source_id: int, payload: SourceCreate, db: Session = Depends(get_db)):
    source = db.get(Source, source_id)
    if not source: raise HTTPException(404, "Fonte não encontrada")
    for key, value in payload.model_dump().items(): setattr(source, key, value)
    source.updated_at = now_utc(); log(db, "SOURCE_UPDATED", "source", source.id, f"Fonte atualizada: {source.name}"); db.commit(); db.refresh(source)
    return source_payload(source)

@app.delete("/api/sources/{source_id}")
def delete_source(source_id: int, db: Session = Depends(get_db)):
    source = db.get(Source, source_id)
    if not source: raise HTTPException(404, "Fonte não encontrada")
    source.enabled = False; source.status = "INACTIVE"; source.updated_at = now_utc(); log(db, "SOURCE_DISABLED", "source", source.id, f"Fonte desativada: {source.name}"); db.commit()
    return {"ok": True, "status": source.status}

@app.post("/api/sources/seed")
def seed_sources_endpoint(db: Session = Depends(get_db)):
    created = seed_sources(db)
    log(db, "SOURCES_SEEDED", "source", None, f"Catálogo inicial processado; {created} fontes novas")
    db.commit()
    return {"created": created, "total": db.scalar(select(func.count(Source.id))) or 0}

@app.post("/api/sources/{source_id}/verify")
def verify_source(source_id: int, db: Session = Depends(get_db)):
    source = db.get(Source, source_id)
    if not source: raise HTTPException(404, "Fonte não encontrada")
    urls = {"official_url": source.official_url, "privacy_url": source.privacy_url, "removal_url": source.removal_url, "account_deletion_url": source.account_deletion_url, "terms_url": source.terms_url, "api_documentation_url": source.api_documentation_url}
    checks = {}
    for key, url in urls.items():
        if not url: checks[key] = {"status": "unknown", "url": None}; continue
        try:
            response = httpx.head(url, follow_redirects=True, timeout=12, headers={"User-Agent": "ZEUS-Privacy/1.0 source verification"})
            checks[key] = {"status": "ok" if response.status_code < 400 else "review", "http_status": response.status_code, "url": str(response.url)}
        except httpx.HTTPError as error:
            checks[key] = {"status": "unavailable", "url": url, "error": type(error).__name__}
    bad = [key for key, result in checks.items() if result["status"] in {"review", "unavailable"}]
    source.status = "REQUIRES_REVIEW" if bad else "ACTIVE"
    source.last_verified_at = now_utc(); source.verification_notes = json.dumps(checks, ensure_ascii=False)
    log(db, "SOURCE_VERIFIED", "source", source.id, f"Fonte verificada; status {source.status}"); db.commit(); db.refresh(source)
    return {"source": source_payload(source), "checks": checks}

@app.post("/api/connectors/hibp/check-email")
def hibp_check_email(payload: HIBPCheckCreate, db: Session = Depends(get_db)):
    client = db.get(Client, payload.client_id)
    identity = db.get(Identity, payload.identity_id)
    if not client or not identity or identity.client_id != client.id: raise HTTPException(404, "Cliente ou identificador não encontrado")
    if identity.kind != "EMAIL": raise HTTPException(400, "O connector HIBP exige um identificador do tipo EMAIL")
    source = db.scalar(select(Source).where(Source.slug == "have-i-been-pwned"))
    if not source: raise HTTPException(404, "Fonte Have I Been Pwned não cadastrada; execute o seed de fontes")
    api_key = os.getenv("HIBP_API_KEY", "")
    try:
        breaches = asyncio.run(check_email_breach(identity.value, api_key))
    except HIBPConfigurationError as error:
        raise HTTPException(503, str(error))
    except HIBPApiError as error:
        raise HTTPException(502, str(error))
    created = []
    for breach in breaches:
        classes = ", ".join(breach.get("data_classes") or [])
        finding = Finding(client_id=client.id, source_id=source.id, identity_id=identity.id, url=source.official_url or "https://haveibeenpwned.com", title=f"Exposição: {breach.get('breach_name') or 'Breach'}", description=f"Metadados retornados pela API oficial HIBP. Classes: {classes or 'não informadas'}.", related_identifier=identity.value, category="BREACH", risk="HIGH", confidence=0.95 if breach.get("verified") else 0.80, status="NEW", notes="Não contém dump, senha ou credencial; somente metadados da API oficial.")
        db.add(finding); db.flush(); created.append({"finding_id": finding.id, **breach})
    log(db, "HIBP_EMAIL_CHECKED", "connector", source.id, f"HIBP consultado para cliente {client.id}; {len(created)} metadados retornados"); db.commit()
    return {"source": source.name, "identity_id": identity.id, "breaches": created, "count": len(created)}

@app.post("/api/clients/{client_id}/image-assets", status_code=201)
async def upload_image_asset(
    client_id: int,
    file: UploadFile = File(...),
    case_id: int | None = Form(default=None),
    consent_confirmed: bool = Form(default=False),
    corpus_role: str = Form(default="QUERY"),
    source_url: str | None = Form(default=None),
    source_title: str | None = Form(default=None),
    db: Session = Depends(get_db),
):
    client = db.get(Client, client_id)
    if not client:
        raise HTTPException(404, "Cliente não encontrado")
    if not consent_confirmed:
        raise HTTPException(400, "Confirmação explícita da titular é necessária para usar a imagem")
    corpus_role = corpus_role.upper().strip()
    if corpus_role not in {"QUERY", "REFERENCE"}:
        raise HTTPException(400, "corpus_role deve ser QUERY ou REFERENCE")
    if corpus_role == "REFERENCE" and source_url and not (source_url.startswith("https://") or source_url.startswith("http://")):
        raise HTTPException(400, "source_url deve ser uma URL HTTP/HTTPS")
    if case_id:
        case = db.get(Case, case_id)
        if not case or case.client_id != client_id:
            raise HTTPException(400, "Case inválido para este cliente")
    content_type = (file.content_type or "").lower()
    raw = await file.read()
    cleaned, stored_type, _, _ = _safe_image_bytes(raw, content_type)
    digest = hashlib.sha256(cleaned).hexdigest()
    hashes = _image_hashes(cleaned)
    suffix = ALLOWED_IMAGE_TYPES[content_type]
    stored_path = IMAGE_DIR / f"{uuid.uuid4().hex}{suffix}"
    stored_path.write_bytes(cleaned)
    retention_days = max(1, int(os.getenv("ZEUS_IMAGE_RETENTION_DAYS", "30")))
    asset = ImageAsset(client_id=client_id, case_id=case_id, original_name=(file.filename or "upload")[:240], mime_type=stored_type, file_size=len(cleaned), sha256=digest, stored_path=str(stored_path), consent_confirmed=True, retention_until=now_utc() + timedelta(days=retention_days), corpus_role=corpus_role, source_url=(source_url or "")[:700] or None, source_title=(source_title or "")[:240] or None, **hashes)
    db.add(asset)
    db.flush()
    log(db, "IMAGE_UPLOADED", "image_asset", asset.id, "Imagem autorizada armazenada localmente após remoção de metadados")
    db.commit()
    db.refresh(asset)
    return _image_asset_payload(db, asset)


@app.get("/api/clients/{client_id}/image-assets")
def list_image_assets(client_id: int, db: Session = Depends(get_db)):
    if not db.get(Client, client_id):
        raise HTTPException(404, "Cliente não encontrado")
    assets = db.scalars(select(ImageAsset).where(ImageAsset.client_id == client_id).order_by(ImageAsset.created_at.desc())).all()
    return [_image_asset_payload(db, asset) for asset in assets]


@app.post("/api/image-assets/{asset_id}/search", status_code=201)
async def search_image_asset(asset_id: int, payload: ImageSearchCreate, db: Session = Depends(get_db)):
    asset = db.get(ImageAsset, asset_id)
    if not asset:
        raise HTTPException(404, "Imagem não encontrada")
    if not asset.consent_confirmed:
        raise HTTPException(403, "A imagem não possui confirmação de uso autorizada")
    if not payload.confirm_public_search:
        raise HTTPException(400, "Confirmação explícita necessária antes de consultar fontes externas")
    available = db.scalars(select(Source).where(Source.enabled == True)).all()
    sources = [source for source in available if source.slug in {"google-cloud-vision-web", "google-lens", "pimeyes", "clientsosint", "faceseek-face-search"}]
    if payload.source_ids:
        sources = [source for source in sources if source.id in payload.source_ids]
    if not sources:
        raise HTTPException(400, "Selecione pelo menos uma fonte de imagem")
    faceseek_selected = any(source.slug == "faceseek-face-search" for source in sources)
    if faceseek_selected and not payload.confirm_external_biometric_transfer:
        raise HTTPException(400, "Confirme explicitamente o envio da URL pública da imagem ao FaceSeek, um provedor externo de busca facial")
    if faceseek_selected and not asset.source_url:
        raise HTTPException(400, "FaceSeek aceita somente imagem com URL HTTPS pública autorizada; imagens locais não são transferidas ao provedor")
    try:
        image_bytes = Path(asset.stored_path).read_bytes()
    except OSError as error:
        raise HTTPException(500, "Arquivo local da imagem não está disponível") from error

    runs = []
    for source in sources:
        run = ImageSearchRun(image_asset_id=asset.id, source_id=source.id, provider=source.slug, status="RUNNING")
        db.add(run)
        db.flush()
        hits: list[ImageSearchHit] = []
        error_message = ""
        try:
            if source.slug == "google-cloud-vision-web":
                hits = await search_google_vision(image_bytes, os.getenv("GOOGLE_VISION_API_KEY", ""), os.getenv("GOOGLE_VISION_ACCESS_TOKEN", ""))
            elif source.slug == "faceseek-face-search":
                hits = await search_faceseek_public_url(asset.source_url or "", os.getenv("FACESEEK_API_KEY", ""), os.getenv("FACESEEK_API_HOST", ""))
                log(db, "FACESEEK_PUBLIC_URL_SEARCH", "image_search_run", run.id, "Consulta externa confirmada para URL pública autorizada; resultados mantidos em revisão")
            else:
                run.status = "MANUAL_REQUIRED"
                error_message = "Fonte sem API oficial validada; execute o procedimento manual no site oficial."
        except (ImageSearchConfigurationError, httpx.HTTPError, ValueError, KeyError) as error:
            run.status = "REQUIRES_CONFIGURATION" if isinstance(error, ImageSearchConfigurationError) else "COMPLETED_WITH_WARNINGS"
            error_message = str(error)[:500]
        for hit in hits:
            risk = "LOW" if hit.match_type == "VISUALMENTE SEMELHANTE" else "MEDIUM"
            db.add(Finding(client_id=asset.client_id, case_id=asset.case_id, source_id=source.id, image_asset_id=asset.id, match_type=hit.match_type, url=hit.url, title=hit.title, description=hit.description, related_identifier="IMAGE", category="IMAGE_SEARCH", risk=risk, confidence=hit.confidence, status="REQUIRES_REVIEW", notes="Correspondência de imagem não confirma identidade; exige revisão humana e não autoriza remoção automática."))
        run.findings_count = len(hits)
        if run.status == "RUNNING":
            run.status = "COMPLETED"
        run.error_message = error_message
        run.completed_at = now_utc()
        log(db, "IMAGE_SEARCH_COMPLETED", "image_search_run", run.id, f"Fonte {source.slug}; {len(hits)} candidatos públicos retornados")
        runs.append({"id": run.id, "source_id": source.id, "source_name": source.name, "provider": run.provider, "status": run.status, "findings_count": len(hits), "error_message": error_message})
    db.commit()
    return {"asset_id": asset.id, "runs": runs, "findings_count": sum(item["findings_count"] for item in runs), "message": "Resultados registrados como candidatos; nenhuma identidade foi confirmada."}


@app.get("/api/image-assets/{asset_id}/searches")
def list_image_searches(asset_id: int, db: Session = Depends(get_db)):
    if not db.get(ImageAsset, asset_id):
        raise HTTPException(404, "Imagem não encontrada")
    runs = db.scalars(select(ImageSearchRun).options(joinedload(ImageSearchRun.source)).where(ImageSearchRun.image_asset_id == asset_id).order_by(ImageSearchRun.requested_at.desc())).all()
    return [{"id": run.id, "image_asset_id": run.image_asset_id, "source_id": run.source_id, "source_name": run.source.name if run.source else "Fonte", "provider": run.provider, "status": run.status, "findings_count": run.findings_count, "error_message": run.error_message, "requested_at": run.requested_at, "completed_at": run.completed_at} for run in runs]


@app.get("/api/image-assets/{asset_id}/findings")
def list_image_findings(asset_id: int, db: Session = Depends(get_db)):
    if not db.get(ImageAsset, asset_id):
        raise HTTPException(404, "Imagem não encontrada")
    findings = db.scalars(select(Finding).options(joinedload(Finding.source), joinedload(Finding.client)).where(Finding.image_asset_id == asset_id).order_by(Finding.first_seen_at.desc())).all()
    return [finding_payload(db, finding) for finding in findings]


@app.get("/api/image-assets/{asset_id}/local-matches")
def local_image_matches(asset_id: int, limit: int = Query(default=20, ge=1, le=100), db: Session = Depends(get_db)):
    asset = db.get(ImageAsset, asset_id)
    if not asset:
        raise HTTPException(404, "Imagem não encontrada")
    if not asset.consent_confirmed:
        raise HTTPException(403, "A imagem não possui confirmação de uso autorizada")
    try:
        query_raw = Path(asset.stored_path).read_bytes()
        query_regions = calculate_region_hashes(query_raw)
    except (OSError, UnidentifiedImageError):
        raise HTTPException(500, "O arquivo local da imagem não está disponível")
    candidates = db.scalars(select(ImageAsset).where(ImageAsset.client_id == asset.client_id, ImageAsset.id != asset.id, ImageAsset.consent_confirmed == True)).all()
    matches = []
    for candidate in candidates:
        try:
            candidate_raw = Path(candidate.stored_path).read_bytes()
            candidate_hashes = calculate_hashes(candidate_raw)
            candidate_regions = calculate_region_hashes(candidate_raw)
        except (OSError, UnidentifiedImageError):
            continue
        if asset.sha256 == candidate.sha256:
            similarity = 1.0
            classification = "EXACT_DUPLICATE"
            distances = {"phash": 0, "dhash": 0, "whash": 0, "colorhash": 0}
            region_similarity = 1.0
        else:
            distances = {name: _hash_distance(query_hashes.get(name), candidate_hashes.get(name)) for name in ("phash", "dhash", "whash", "colorhash")}
            global_scores = [1 - min(1, distance / 64) for distance in distances.values() if distance is not None]
            region_scores = []
            for region_name, query_hashes_for_region in query_regions.items():
                candidate_region = candidate_regions.get(region_name, {})
                region_distances = [_hash_distance(query_hashes_for_region.get(name), candidate_region.get(name)) for name in ("phash", "dhash", "whash", "colorhash")]
                values = [1 - min(1, distance / 64) for distance in region_distances if distance is not None]
                if values:
                    region_scores.append(sum(values) / len(values))
            region_similarity = sum(region_scores) / len(region_scores) if region_scores else 0.0
            phash_distance = distances.get("phash")
            phash_score = 1 - min(1, (phash_distance if phash_distance is not None else 64) / 64)
            shape_scores = [1 - min(1, distances[name] / 64) for name in ("dhash", "whash") if distances.get(name) is not None]
            shape_score = sum(shape_scores) / len(shape_scores) if shape_scores else 0.0
            color_distance = distances.get("colorhash")
            color_score = 1 - min(1, (color_distance if color_distance is not None else 64) / 64)
            similarity = round(0.30 * phash_score + 0.30 * region_similarity + 0.20 * shape_score + 0.10 * color_score + 0.10 * max(global_scores or [0.0]), 4)
            classification = "HIGH_TECHNICAL_SIMILARITY" if similarity >= 0.85 else "POSSIBLE_SIMILARITY" if similarity >= 0.62 else "LOW_SIMILARITY"
        matches.append({"asset_id": candidate.id, "original_name": candidate.original_name, "corpus_role": candidate.corpus_role or "QUERY", "source_url": candidate.source_url, "source_title": candidate.source_title, "created_at": candidate.created_at, "similarity": similarity, "similarity_percent": round(similarity * 100, 2), "classification": classification, "distances": distances, "region_similarity": round(region_similarity, 4), "score_breakdown": {"global_perceptual": "30%", "regions": "30%", "shape": "20%", "color": "10%", "consistency": "10%"}, "message": "Semelhança técnica; não confirma identidade nem autoriza remoção."})
    matches.sort(key=lambda item: item["similarity"], reverse=True)
    return {"query_asset_id": asset.id, "corpus_size": len(candidates), "matches": matches[:limit], "message": "Comparação multimodal local restrita ao corpus autorizado; resultados exigem revisão humana."}


@app.get("/api/scans")
def list_scans(db: Session = Depends(get_db)):
    scans = db.scalars(select(Scan).options(joinedload(Scan.client)).order_by(Scan.started_at.desc())).all()
    return [{"id": s.id, "client_id": s.client_id, "case_id": s.case_id, "client_name": s.client.name if s.client else "", "status": s.status, "identifiers_count": s.identifiers_count, "findings_count": s.findings_count, "started_at": s.started_at, "completed_at": s.completed_at} for s in scans]


def _forensic_payload(run: ForensicScan) -> dict:
    return {
        "id": run.id,
        "scan_id": run.scan_id,
        "identity_id": run.identity_id,
        "external_scan_id": run.external_scan_id,
        "target_type": run.target_type,
        "modules": json.loads(run.modules_json or "[]"),
        "status": run.status,
        "findings_ingested": run.findings_ingested,
        "error_message": run.error_message or "",
        "created_at": run.created_at,
        "updated_at": run.updated_at,
        "completed_at": run.completed_at,
        "review_required": True,
        "retention": "METADATA_ONLY",
    }


def _forensic_scan_status(status: str) -> str:
    return "COMPLETED" if status == "FINISHED" else "COMPLETED_WITH_WARNINGS" if status in {"ABORTED", "ERROR-FAILED"} else "RUNNING"


def _ingest_forensic_events(db: Session, run: ForensicScan, source: Source) -> int:
    events = asyncio.run(get_spiderfoot_events(run.external_scan_id))
    scan = db.get(Scan, run.scan_id)
    if not scan:
        raise ForensicAdapterError("A auditoria ZEUS vinculada à varredura forense não está disponível")
    created = 0
    for event in events:
        event_hash = event["event_hash"] or event["raw_data_sha256"]
        dedupe_token = f"FORENSIC_EVENT:{run.external_scan_id}:{event_hash}"
        if db.scalar(select(Finding.id).where(Finding.scan_id == run.scan_id, Finding.notes == dedupe_token)):
            continue
        title = f"SpiderFoot: {event['event_label']}"[:240]
        finding = Finding(
            client_id=scan.client_id,
            case_id=scan.case_id,
            source_id=source.id,
            scan_id=run.scan_id,
            identity_id=run.identity_id,
            url=event["source_url"] or f"{spiderfoot_base_url()}/scaninfo?id={run.external_scan_id}",
            title=title,
            description=f"Metadado público observado pelo módulo {event['module_name']}. O conteúdo bruto não foi retido.",
            related_identifier=run.identity.value,
            category="FORENSIC_OSINT",
            risk=event["risk"],
            confidence=event["confidence"],
            status="REQUIRES_REVIEW",
            notes=dedupe_token,
        )
        db.add(finding)
        db.flush()
        confidence_explanation = "Pontuação produzida pelo SpiderFoot; representa sinal técnico e não confirma identidade. Revisão humana obrigatória."
        evidence_metadata = {
            "adapter": "SPIDERFOOT_LOCAL",
            "external_scan_id": run.external_scan_id,
            "event_hash": event_hash,
            "raw_data_sha256": event["raw_data_sha256"],
            "source_data_sha256": event["source_data_sha256"],
            "source_url": event["source_url"],
            "module_name": event["module_name"],
            "observed_at": event["observed_at"],
            "confidence_explanation": confidence_explanation,
            "retention": "METADATA_ONLY",
        }
        path, digest = write_evidence(
            ROOT,
            finding.id,
            "Metadados forenses ZEUS; conteúdo bruto do SpiderFoot não retido por política local.",
            evidence_metadata,
        )
        db.add(Evidence(
            finding_id=finding.id,
            source_id=source.id,
            url=event["source_url"],
            title=title,
            content_excerpt="Metadados forenses; conteúdo bruto não retido.",
            sha256=digest,
            html_snapshot_path=str(path.relative_to(ROOT)),
            metadata_json=json.dumps(evidence_metadata, ensure_ascii=False),
        ))
        created += 1
    return created


def _refresh_forensic_scan(db: Session, run: ForensicScan, source: Source) -> None:
    status = asyncio.run(get_spiderfoot_scan_status(run.external_scan_id))
    scan = db.get(Scan, run.scan_id)
    if not scan:
        raise ForensicAdapterError("A auditoria ZEUS vinculada à varredura forense não está disponível")
    run.status = status["status"]
    scan.status = _forensic_scan_status(run.status)
    if run.status in {"FINISHED", "ABORTED", "ERROR-FAILED"}:
        if run.status == "FINISHED":
            run.findings_ingested += _ingest_forensic_events(db, run, source)
        run.completed_at = now_utc()
        scan.completed_at = now_utc()
        scan.findings_count = db.scalar(select(func.count(Finding.id)).where(Finding.scan_id == run.scan_id)) or 0


@app.post("/api/forensic/scan", status_code=201)
def create_forensic_scan(payload: ForensicScanCreate, db: Session = Depends(get_db)):
    if not payload.confirm_authorized:
        raise HTTPException(400, "Confirme que o identificador pertence ao escopo autorizado antes de iniciar a varredura")
    try:
        enforce_scan_limit(db)
    except PaymentVerificationError as error:
        raise HTTPException(402, str(error)) from error
    client = db.get(Client, payload.client_id)
    identity = db.get(Identity, payload.identity_id)
    if not client or not identity or identity.client_id != client.id:
        raise HTTPException(404, "Cliente ou identificador autorizado não encontrado")
    if payload.case_id:
        case = db.get(Case, payload.case_id)
        if not case or case.client_id != client.id:
            raise HTTPException(400, "Case inválido para este cliente")
    try:
        requested_target, _ = prepare_target(identity.kind, payload.target)
        authorized_target, _ = prepare_target(identity.kind, identity.value)
    except ForensicPolicyError as error:
        raise HTTPException(400, str(error)) from error
    if requested_target != authorized_target:
        raise HTTPException(403, "O alvo precisa corresponder exatamente a um identificador autorizado do cliente")
    source = db.scalar(select(Source).where(Source.slug == "spiderfoot-local"))
    if not source:
        raise HTTPException(503, "Fonte SpiderFoot Local ausente; reinicie o backend para carregar o catálogo")

    scan = Scan(client_id=client.id, case_id=payload.case_id, status="STARTING", identifiers_count=1)
    db.add(scan)
    db.flush()
    try:
        started = asyncio.run(start_spiderfoot_scan(f"ZEUS-FORENSIC-{scan.id}", identity.kind, identity.value))
    except (ForensicPolicyError, ForensicAdapterError) as error:
        scan.status = "COMPLETED_WITH_WARNINGS"
        scan.completed_at = now_utc()
        log(db, "FORENSIC_SCAN_BLOCKED", "scan", scan.id, f"Varredura forense bloqueada/indisponível para tipo {identity.kind}")
        db.commit()
        raise HTTPException(503 if isinstance(error, ForensicAdapterError) else 400, str(error)) from error

    run = ForensicScan(
        scan_id=scan.id,
        identity_id=identity.id,
        external_scan_id=started["external_scan_id"],
        target_type=started["target_type"],
        modules_json=json.dumps(started["modules"]),
        status="STARTING",
    )
    db.add(run)
    db.flush()
    try:
        _refresh_forensic_scan(db, run, source)
    except ForensicAdapterError as error:
        run.error_message = str(error)
        scan.status = "RUNNING"
    log(db, "FORENSIC_SCAN_STARTED", "forensic_scan", run.id, f"Varredura SpiderFoot iniciada para identificador {identity.id}; módulos em allowlist")
    db.commit()
    db.refresh(run)
    return _forensic_payload(run)


@app.get("/api/forensic/scans")
def list_forensic_scans(client_id: int | None = None, db: Session = Depends(get_db)):
    stmt = select(ForensicScan).join(Scan).order_by(ForensicScan.updated_at.desc())
    if client_id:
        stmt = stmt.where(Scan.client_id == client_id)
    return [_forensic_payload(run) for run in db.scalars(stmt).all()]


@app.get("/api/forensic/scans/{forensic_scan_id}")
def get_forensic_scan(forensic_scan_id: int, db: Session = Depends(get_db)):
    run = db.get(ForensicScan, forensic_scan_id)
    if not run:
        raise HTTPException(404, "Varredura forense não encontrada")
    source = db.scalar(select(Source).where(Source.slug == "spiderfoot-local"))
    if not source:
        raise HTTPException(503, "Fonte SpiderFoot Local ausente")
    if run.status not in {"FINISHED", "ABORTED", "ERROR-FAILED"}:
        try:
            _refresh_forensic_scan(db, run, source)
            run.error_message = ""
        except ForensicAdapterError as error:
            run.error_message = str(error)
    db.commit()
    db.refresh(run)
    return _forensic_payload(run)


@app.get("/api/forensic/evidence/{finding_id}")
def get_forensic_evidence(finding_id: int, db: Session = Depends(get_db)):
    finding = db.scalar(select(Finding).options(joinedload(Finding.source)).where(Finding.id == finding_id))
    if not finding:
        raise HTTPException(404, "Exposição não encontrada")
    if not finding.source or finding.source.slug != "spiderfoot-local":
        raise HTTPException(404, "A exposição não possui evidência SpiderFoot")
    evidence = db.scalars(select(Evidence).where(Evidence.finding_id == finding_id).order_by(Evidence.captured_at.desc())).all()
    return {
        "finding_id": finding_id,
        "retention": "METADATA_ONLY",
        "review_required": True,
        "evidence": [
            {
                "id": item.id,
                "sha256": item.sha256,
                "source_url": item.url,
                "captured_at": item.captured_at,
                "metadata": json.loads(item.metadata_json or "{}"),
            }
            for item in evidence
        ],
    }

@app.post("/api/scans", status_code=201)
def create_scan(payload: ScanCreate, db: Session = Depends(get_db)):
    try:
        enforce_scan_limit(db)
    except PaymentVerificationError as error:
        raise HTTPException(402, str(error)) from error
    client = db.get(Client, payload.client_id)
    if not client: raise HTTPException(404, "Cliente não encontrado")
    if payload.case_id:
        case = db.get(Case, payload.case_id)
        if not case or case.client_id != client.id: raise HTTPException(400, "Case inválido para este cliente")
    identities = db.scalars(select(Identity).where(Identity.client_id == client.id)).all()
    if payload.identity_ids: identities = [i for i in identities if i.id in payload.identity_ids]
    sources = db.scalars(select(Source).where(Source.enabled == True)).all()
    if payload.source_ids: sources = [s for s in sources if s.id in payload.source_ids]
    if not identities or not sources: raise HTTPException(400, "Selecione pelo menos um identificador e uma fonte")
    scan = Scan(client_id=client.id, case_id=payload.case_id, status="RUNNING", identifiers_count=len(identities)); db.add(scan); db.flush()
    findings_count = 0
    errors = []
    for source in sources:
        for identity in identities:
            try:
                if source.slug == "have-i-been-pwned" and source.breach_check_supported and identity.kind == "EMAIL":
                    api_key = os.getenv("HIBP_API_KEY", "")
                    if not api_key:
                        errors.append(f"{source.name}: HIBP_API_KEY não configurada; ação manual/configuração necessária")
                        continue
                    breaches = asyncio.run(check_email_breach(identity.value, api_key))
                    for breach in breaches:
                        classes = ", ".join(breach.get("data_classes") or [])
                        db.add(Finding(client_id=client.id, case_id=payload.case_id, source_id=source.id, scan_id=scan.id, identity_id=identity.id, url=source.official_url or "https://haveibeenpwned.com", title=f"Exposição: {breach.get('breach_name') or 'Breach'}", description=f"Metadados retornados pela API oficial HIBP. Classes: {classes or 'não informadas'}.", related_identifier=identity.value, category="BREACH", risk="HIGH", confidence=0.95 if breach.get("verified") else 0.80, status="REQUIRES_REVIEW", notes="Metadados mínimos; sem dump, senha ou credencial."))
                        findings_count += 1
                    continue
                if source.slug == "github" and source.search_supported:
                    hits = asyncio.run(search_github(identity.value, identity.kind, os.getenv("GITHUB_TOKEN", "")))
                elif source.slug == "youtube" and source.search_supported:
                    api_key = os.getenv("YOUTUBE_API_KEY", "")
                    if not api_key:
                        errors.append(f"{source.name}: YOUTUBE_API_KEY não configurada; fonte não consultada")
                        continue
                    hits = asyncio.run(search_youtube(identity.value, api_key))
                elif source.slug == "x" and source.search_supported:
                    hits = asyncio.run(search_x(identity.value, identity.kind, os.getenv("X_BEARER_TOKEN", "")))
                elif source.slug == "reddit" and source.search_supported:
                    hits = asyncio.run(search_reddit(identity.value, identity.kind, os.getenv("REDDIT_CLIENT_ID", ""), os.getenv("REDDIT_CLIENT_SECRET", ""), os.getenv("REDDIT_USER_AGENT", "")))
                else:
                    if not source.search_supported or not source.search_url_template:
                        errors.append(f"{source.name}: pesquisa não configurada; ação manual necessária")
                        continue
                    connector = ConfiguredHttpSearchConnector(source.search_url_template)
                    hits = asyncio.run(connector.search(identity.value))
                for hit in hits:
                    risk = {"EMAIL": "HIGH", "PHONE": "HIGH", "NAME": "MEDIUM", "USERNAME": "MEDIUM", "URL": "LOW"}.get(identity.kind, "LOW")
                    db.add(Finding(client_id=client.id, case_id=payload.case_id, source_id=source.id, scan_id=scan.id, identity_id=identity.id, url=hit.url, title=hit.title, description=hit.description, related_identifier=identity.value, category=source.category, risk=risk, confidence=hit.confidence, status="REQUIRES_REVIEW"))
                    findings_count += 1
            except (httpx.HTTPError, ValueError, KeyError, HIBPApiError, HIBPConfigurationError, OfficialApiError, OfficialApiConfigurationError) as error:
                errors.append(f"{source.name}: não foi possível consultar a fonte ({type(error).__name__})")
    scan.status = "COMPLETED" if not errors else "COMPLETED_WITH_WARNINGS"; scan.completed_at = now_utc(); scan.findings_count = findings_count
    message = f"Auditoria concluída para {client.name}: {findings_count} resultados reais encontrados"
    if errors: message += ". " + " | ".join(errors[:5])
    log(db, "SCAN_COMPLETED", "scan", scan.id, message); db.commit(); db.refresh(scan)
    return {"id": scan.id, "status": scan.status, "findings_count": findings_count, "warnings": errors}

@app.get("/api/removals")
def list_removals(db: Session = Depends(get_db)):
    items = db.scalars(select(RemovalRequest).options(joinedload(RemovalRequest.finding).joinedload(Finding.source), joinedload(RemovalRequest.finding).joinedload(Finding.client)).order_by(RemovalRequest.requested_at.desc())).all()
    return [{"id": r.id, "finding_id": r.finding_id, "method": r.method, "status": r.status, "reason": r.reason, "requested_at": r.requested_at, "completed_at": r.completed_at, "source_name": r.finding.source.name if r.finding and r.finding.source else "Fonte local", "client_name": r.finding.client.name if r.finding and r.finding.client else "", "title": r.finding.title if r.finding else "", "official_url": (r.finding.source.removal_url or r.finding.source.account_deletion_url or r.finding.source.privacy_url or r.finding.source.official_url) if r.finding and r.finding.source else None, "review_decision": r.finding.review_decision if r.finding else None} for r in items]

@app.post("/api/removals", status_code=201)
def create_removal(payload: RemovalCreate, db: Session = Depends(get_db)):
    finding = db.scalar(select(Finding).options(joinedload(Finding.source), joinedload(Finding.client)).where(Finding.id == payload.finding_id))
    if not finding: raise HTTPException(404, "Exposição não encontrada")
    if not payload.confirm: raise HTTPException(400, "Confirmação explícita necessária antes de registrar a remoção")
    if finding.review_decision != "MINE": raise HTTPException(400, "A cliente precisa confirmar que este candidato é dela antes da remoção")
    if finding.status in {"REMOVED", "FALSE_POSITIVE"}: raise HTTPException(400, "Esta exposição não pode receber uma solicitação")
    if finding.source and finding.source.category == "IMAGE_SEARCH" and not (finding.source.removal_url or finding.source.account_deletion_url):
        raise HTTPException(409, "A correspondência visual exige revisão da página original; a fonte de busca não possui remoção oficial do conteúdo externo")
    official_url = (finding.source.removal_url or finding.source.account_deletion_url or finding.source.privacy_url or finding.source.official_url) if finding.source else None
    if not official_url: raise HTTPException(409, "A fonte não possui URL oficial de remoção cadastrada")
    request = RemovalRequest(finding_id=finding.id, method=payload.method, status="PENDING_HUMAN_ACTION", reason=payload.reason)
    finding.status = "REMOVAL_REQUESTED"; db.add(request); db.flush(); log(db, "REMOVAL_REQUESTED", "removal", request.id, "Solicitação registrada após confirmação da titular; execução externa permanece manual"); db.commit(); db.refresh(request)
    return {"id": request.id, "status": request.status, "official_url": official_url, "message": "Solicitação registrada. Abra o canal oficial e conclua a ação com a titular; o ZEUS não executa login, CAPTCHA, 2FA ou verificação."}

@app.patch("/api/removals/{removal_id}")
def update_removal(removal_id: int, payload: StatusUpdate, db: Session = Depends(get_db)):
    request = db.get(RemovalRequest, removal_id)
    if not request: raise HTTPException(404, "Solicitação não encontrada")
    allowed = {"PENDING", "PENDING_HUMAN_ACTION", "IN_PROGRESS", "COMPLETED", "REJECTED", "MANUAL_REQUIRED"}
    if payload.status not in allowed: raise HTTPException(400, "Status inválido")
    request.status = payload.status
    if payload.status == "COMPLETED": request.completed_at = now_utc(); request.finding.status = "REMOVED"; log(db, "REMOVAL_COMPLETED", "removal", request.id, "Remoção marcada como concluída")
    db.commit(); return {"ok": True, "status": request.status}

@app.get("/api/logs")
def list_logs(db: Session = Depends(get_db)):
    return [{"id": l.id, "action": l.action, "entity": l.entity, "entity_id": l.entity_id, "message": l.message, "created_at": l.created_at} for l in db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(100)).all()]

@app.get("/api/export/findings.json")
def export_json(db: Session = Depends(get_db)):
    data = [finding_payload(db, f) for f in db.scalars(select(Finding).options(joinedload(Finding.source), joinedload(Finding.client))).all()]
    path = EXPORT_DIR / "findings.json"; path.write_text(json.dumps(data, default=str, ensure_ascii=False, indent=2), encoding="utf-8")
    return FileResponse(path, filename="zeus_findings.json", media_type="application/json")

@app.get("/api/export/findings.csv")
def export_csv(db: Session = Depends(get_db)):
    data = [finding_payload(db, f) for f in db.scalars(select(Finding).options(joinedload(Finding.source), joinedload(Finding.client))).all()]
    output = io.StringIO(); fields = ["id", "client_name", "source_name", "url", "category", "risk", "confidence", "status", "related_identifier", "first_seen_at", "last_checked_at"]
    writer = csv.DictWriter(output, fieldnames=fields); writer.writeheader(); writer.writerows({k: str(item.get(k, "")) for k in fields} for item in data)
    return StreamingResponse(iter([output.getvalue()]), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=zeus_findings.csv"})

@app.get("/api/reports/{client_id}")
def create_report(client_id: int, db: Session = Depends(get_db)):
    try:
        require_premium(db, "relatórios PDF")
    except PaymentVerificationError as error:
        raise HTTPException(402, str(error)) from error
    client = db.get(Client, client_id)
    if not client:
        raise HTTPException(404, "Cliente não encontrado")
    identities = list(db.scalars(select(Identity).where(Identity.client_id == client_id).order_by(Identity.id)).all())
    findings = list(db.scalars(select(Finding).where(Finding.client_id == client_id).options(joinedload(Finding.source)).order_by(Finding.last_checked_at.desc())).all())
    scans = list(db.scalars(select(Scan).where(Scan.client_id == client_id).order_by(Scan.started_at.desc())).all())
    cases = list(db.scalars(select(Case).where(Case.client_id == client_id).order_by(Case.created_at.desc())).all())
    removals = list(db.scalars(select(RemovalRequest).join(Finding, RemovalRequest.finding_id == Finding.id).where(Finding.client_id == client_id).order_by(RemovalRequest.requested_at.desc())).all())
    evidence_rows = db.execute(select(Evidence.finding_id).join(Finding, Evidence.finding_id == Finding.id).where(Finding.client_id == client_id)).all()
    evidence_counts = {}
    for row in evidence_rows:
        evidence_counts[row[0]] = evidence_counts.get(row[0], 0) + 1
    score, explanation = calculate_privacy_score(findings)
    path = REPORT_DIR / f"zeus_report_client_{client_id}.pdf"
    build_privacy_report(path, client, identities, findings, scans, cases, removals, evidence_counts, score, explanation, attack_surface(findings))
    log(db, "REPORT_CREATED", "report", client_id, f"Relatório detalhado criado para {client.name}; {len(findings)} achados e {len(scans)} auditorias")
    db.commit()
    return FileResponse(path, filename=path.name, media_type="application/pdf")

@app.get("/api/license")
def get_license(db: Session = Depends(get_db)):
    return license_payload(db)

@app.post("/api/payments/orders", status_code=201)
def create_payment(payload: PaymentOrderCreate, db: Session = Depends(get_db)):
    try:
        order = create_payment_order(db)
        log(db, "PAYMENT_ORDER_CREATED", "payment_order", order.id, "Pedido Premium Polygon criado; sem chave privada ou envio de transação")
        db.commit(); db.refresh(order)
        return order_payload(order, payment_config())
    except PaymentVerificationError as error:
        raise HTTPException(503, str(error)) from error

@app.get("/api/payments/orders/{order_id}")
def get_payment(order_id: int, db: Session = Depends(get_db)):
    order = db.get(PaymentOrder, order_id)
    if not order: raise HTTPException(404, "Pedido de pagamento não encontrado")
    try:
        order = verify_order(db, order)
    except PaymentVerificationError as error:
        raise HTTPException(503, str(error)) from error
    return order_payload(order, payment_config())
