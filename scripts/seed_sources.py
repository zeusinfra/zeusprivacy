import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.database import Base, SessionLocal, engine
from app.main import migrate_sources_schema
from app.models import Source
from app.source_catalog import seed_sources

Base.metadata.create_all(bind=engine)
migrate_sources_schema()
with SessionLocal() as db:
    created = seed_sources(db)
    total = db.query(Source).count()
print(f"Catálogo de fontes processado: {created} novas; {total} no total.")
