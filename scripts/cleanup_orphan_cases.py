import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from sqlalchemy import select
from app.database import SessionLocal
from app.models import Case, Client

with SessionLocal() as db:
    orphans = db.scalars(select(Case).outerjoin(Client, Case.client_id == Client.id).where(Client.id.is_(None))).all()
    keys = [case.case_key for case in orphans]
    for case in orphans:
        db.delete(case)
    db.commit()
print(f"Cases órfãos removidos: {len(keys)}")
if keys:
    print("; ".join(keys))
