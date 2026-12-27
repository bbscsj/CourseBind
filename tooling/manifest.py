"""Refresh reviewed files only. Never add local material by directory traversal."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
target = root / 'tooling/bundle.json'
manifest = json.loads(target.read_text(encoding='utf-8'))
for name in manifest['files']:
    path = root / name
    if not name.startswith(('tooling/runtime/', 'templates/')) or path.resolve() != path or '..' in path.parts:
        raise ValueError(name)
    manifest['files'][name] = hashlib.sha256(path.read_bytes()).hexdigest()
target.write_text(json.dumps(manifest, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
