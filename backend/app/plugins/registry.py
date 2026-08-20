import json
from pathlib import Path

ALLOWED_CAPABILITIES = {"DISCOVERY", "BREACH", "REMOVAL", "MONITORING", "ACCOUNT"}
ALLOWED_PERMISSIONS = {"READ_CLIENT", "RUN_SCAN", "VIEW_EVIDENCE", "REQUEST_REMOVAL"}


def load_plugins(root: Path) -> list[dict]:
    folder = root / "plugins"
    if not folder.exists():
        return []
    loaded = []
    for manifest in folder.glob("*/manifest.json"):
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
            capabilities = set(data.get("capabilities", []))
            permissions = set(data.get("permissions", []))
            valid = capabilities <= ALLOWED_CAPABILITIES and permissions <= ALLOWED_PERMISSIONS
            loaded.append({"manifest": str(manifest.relative_to(root)), "name": data.get("name", manifest.parent.name), "version": data.get("version", "0.0.0"), "author": data.get("author", ""), "capabilities": sorted(capabilities), "permissions": sorted(permissions), "status": "AVAILABLE" if valid else "REQUIRES_REVIEW", "reason": "" if valid else "Manifesto contém capability ou permissão não permitida."})
        except (OSError, ValueError) as error:
            loaded.append({"manifest": str(manifest.relative_to(root)), "name": manifest.parent.name, "status": "REQUIRES_REVIEW", "reason": f"Manifesto inválido: {type(error).__name__}"})
    return loaded
