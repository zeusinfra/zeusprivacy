import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from sqlalchemy import inspect
from app.database import engine
inspector = inspect(engine)
for table in ["identities", "cases", "case_events", "scans", "findings"]:
    print(table, [column["name"] for column in inspector.get_columns(table)])
