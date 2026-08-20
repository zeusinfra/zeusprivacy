import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_evidence(root: Path, finding_id: int, content: str, metadata: dict | None = None) -> tuple[Path, str]:
    evidence_dir = root / "data" / "evidence" / str(finding_id)
    evidence_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = evidence_dir / f"evidence_{stamp}.txt"
    path.write_text(content[:12000], encoding="utf-8")
    digest = sha256_file(path)
    if metadata is not None:
        (evidence_dir / f"evidence_{stamp}.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    return path, digest
