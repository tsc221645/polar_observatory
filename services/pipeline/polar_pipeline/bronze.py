from __future__ import annotations

import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path


def stage_bronze(
    source_path: Path,
    bronze_root: Path,
    *,
    source_slug: str,
    source_version: str,
    synthetic: bool = False,
) -> Path:
    """Copy an input artifact immutably and write its reproducibility manifest."""
    if not source_path.is_file():
        raise FileNotFoundError(source_path)
    digest, size = _sha256(source_path)
    destination_dir = bronze_root / source_slug / source_version / digest
    destination_dir.mkdir(parents=True, exist_ok=True)
    destination = destination_dir / source_path.name
    if destination.exists():
        existing_digest, _ = _sha256(destination)
        if existing_digest != digest:
            raise RuntimeError("existing Bronze artifact checksum differs")
    else:
        shutil.copyfile(source_path, destination)

    manifest = {
        "artifact": {
            "source_slug": source_slug,
            "source_version": source_version,
            "original_filename": source_path.name,
            "path": str(destination),
            "sha256": digest,
            "bytes": size,
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
        },
        "synthetic": synthetic,
    }
    manifest_path = destination_dir / "manifest.json"
    if manifest_path.exists():
        existing = json.loads(manifest_path.read_text(encoding="utf-8"))
        existing_artifact = existing.get("artifact", {})
        if existing_artifact.get("sha256") != digest or existing_artifact.get("bytes") != size:
            raise RuntimeError("existing Bronze manifest does not match artifact")
        return manifest_path
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest_path


def _sha256(path: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size
