"""Helpers shared by all v2 experiments: output folders, CSV writing, metadata."""
import csv
import json
import platform
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from client.sdk import BackendClient, SYSTEMS  # noqa: E402


def new_run_dir(experiment: str) -> Path:
    tag = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S') + '_' + uuid.uuid4().hex[:6]
    out = ROOT / 'results' / 'v2' / experiment / tag
    out.mkdir(parents=True, exist_ok=False)
    return out


def clients(names=None):
    """Return a BackendClient for each requested system that is reachable."""
    result = []
    for name in (names or SYSTEMS):
        c = BackendClient(name)
        h = c.health()
        if not h.ok:
            raise SystemExit(f'{name} at {c.base} is not healthy: {h.status} {h.error}. Start it first (scripts/start_all.sh).')
        result.append(c)
    return result


def write_csv(path: Path, rows):
    if not rows:
        return
    fields = list(dict.fromkeys(k for row in rows for k in row))  # union of keys, stable order
    with path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def write_metadata(out: Path, systems, **params):
    """Save the exact configuration of every backend (auth mode, audit mode, ...) next to the data."""
    meta = {
        'created_utc': datetime.now(timezone.utc).isoformat(),
        'python': platform.python_version(),
        'machine': platform.platform(),
        'params': params,
        'backends': {c.name: c.health().body for c in systems},
    }
    (out / 'metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
    return meta


def backend_mode(client):
    """Short label like 'signature/hashchain' used to tag every measurement row."""
    h = client.health().body
    return f"{h.get('auth_mode', 'none')}/{h.get('audit_mode', 'none')}"
