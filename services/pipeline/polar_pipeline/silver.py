from __future__ import annotations

import json
import os
import tempfile
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path

from .nsidc import Observation, RejectedRow


@dataclass(frozen=True)
class SilverObservation:
    source_slug: str
    source_version: str
    artifact_sha256: str
    entity_key: str
    metric: str
    observed_at: date
    value: float | None
    unit: str
    original_value: float | None
    original_unit: str
    quality_flag: str
    source_row: int


@dataclass(frozen=True)
class QuarantinedRow:
    source_row: int
    reason_code: str
    values: dict[str, str]


@dataclass(frozen=True)
class SilverBatch:
    observations: list[SilverObservation]
    quarantine: list[QuarantinedRow]


def build_silver(
    observations: list[Observation],
    rejected: list[RejectedRow],
    *,
    source_slug: str,
    source_version: str,
    artifact_sha256: str,
) -> SilverBatch:
    """Normalize accepted rows into Silver and quarantine non-publishable rows.

    The natural key is entity, metric, and observation date. Identical repeats
    are quarantined as duplicates; conflicting repeats are quarantined with a
    separate reason so they cannot silently overwrite scientific data.
    """
    quarantine = [
        QuarantinedRow(item.row_number, item.reason_code, item.values)
        for item in rejected
    ]
    by_key: dict[tuple[str, str, date], SilverObservation] = {}
    accepted: list[SilverObservation] = []
    for item in observations:
        key = (item.entity_key, item.metric, item.observed_at)
        candidate = SilverObservation(
            source_slug=source_slug,
            source_version=source_version,
            artifact_sha256=artifact_sha256,
            entity_key=item.entity_key,
            metric=item.metric,
            observed_at=item.observed_at,
            value=item.value,
            unit=item.unit,
            original_value=item.original_value,
            original_unit=item.original_unit,
            quality_flag=item.quality_flag,
            source_row=item.row_number,
        )
        previous = by_key.get(key)
        if previous is None:
            by_key[key] = candidate
            accepted.append(candidate)
            continue
        reason = "duplicate_exact" if _same_measurement(candidate, previous) else "duplicate_conflict"
        quarantine.append(QuarantinedRow(item.row_number, reason, _observation_values(item)))
    return SilverBatch(accepted, quarantine)


def write_silver(batch: SilverBatch, output_dir: Path) -> dict[str, Path]:
    """Write deterministic JSONL Silver and quarantine artifacts atomically.

    JSONL is the dependency-free interchange format for this development slice.
    Parquet remains a separate adapter once the project pins PyArrow and its
    reproducibility policy.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    observations_path = output_dir / "observations.jsonl"
    quarantine_path = output_dir / "quarantine.jsonl"
    manifest_path = output_dir / "manifest.json"
    _atomic_write_jsonl(observations_path, [_json_ready(asdict(item)) for item in batch.observations])
    _atomic_write_jsonl(quarantine_path, [_json_ready(asdict(item)) for item in batch.quarantine])
    manifest = {
        "format": "jsonl",
        "observations_path": str(observations_path),
        "quarantine_path": str(quarantine_path),
        "accepted_count": len(batch.observations),
        "quarantined_count": len(batch.quarantine),
        "parquet_status": "pending_pinned_dependency",
    }
    _atomic_write_text(manifest_path, json.dumps(manifest, indent=2) + "\n")
    return {"observations": observations_path, "quarantine": quarantine_path, "manifest": manifest_path}


def write_parquet(batch: SilverBatch, output_path: Path) -> Path:
    """Write accepted Silver observations to a typed Parquet file.

    PyArrow is intentionally optional so parser and quarantine tests remain
    runnable without native data tooling.
    """
    try:
        import pyarrow as pa
        import pyarrow.parquet as parquet
    except ImportError as error:
        raise RuntimeError("Parquet output requires the pipeline parquet extra (PyArrow)") from error

    schema = pa.schema(
        [
            pa.field("source_slug", pa.string(), nullable=False),
            pa.field("source_version", pa.string(), nullable=False),
            pa.field("artifact_sha256", pa.string(), nullable=False),
            pa.field("entity_key", pa.string(), nullable=False),
            pa.field("metric", pa.string(), nullable=False),
            pa.field("observed_at", pa.date32(), nullable=False),
            pa.field("value", pa.float64(), nullable=True),
            pa.field("unit", pa.string(), nullable=False),
            pa.field("original_value", pa.float64(), nullable=True),
            pa.field("original_unit", pa.string(), nullable=False),
            pa.field("quality_flag", pa.string(), nullable=False),
            pa.field("source_row", pa.int64(), nullable=False),
        ]
    )
    records = [asdict(item) for item in batch.observations]
    table = pa.Table.from_pylist(records, schema=schema)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    parquet.write_table(table, output_path, compression="zstd", version="2.6")
    return output_path


def _observation_values(item: Observation) -> dict[str, str]:
    return {
        "entity_key": item.entity_key,
        "metric": item.metric,
        "observed_at": item.observed_at.isoformat(),
        "value": "" if item.value is None else str(item.value),
        "quality_flag": item.quality_flag,
    }


def _same_measurement(left: SilverObservation, right: SilverObservation) -> bool:
    return (
        left.source_slug == right.source_slug
        and left.source_version == right.source_version
        and left.artifact_sha256 == right.artifact_sha256
        and left.entity_key == right.entity_key
        and left.metric == right.metric
        and left.observed_at == right.observed_at
        and left.value == right.value
        and left.unit == right.unit
        and left.original_value == right.original_value
        and left.original_unit == right.original_unit
        and left.quality_flag == right.quality_flag
    )


def _json_ready(value: object) -> object:
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, dict):
        return {key: _json_ready(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_ready(item) for item in value]
    return value


def _atomic_write_jsonl(path: Path, records: list[object]) -> None:
    content = "".join(json.dumps(record, sort_keys=True) + "\n" for record in records)
    _atomic_write_text(path, content)


def _atomic_write_text(path: Path, content: str) -> None:
    fd, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary_name, path)
    except BaseException:
        os.unlink(temporary_name)
        raise
