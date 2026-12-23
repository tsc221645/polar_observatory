from __future__ import annotations

import argparse
from pathlib import Path

from .bronze import stage_bronze
from .nsidc import parse_nsidc_file
from .silver import build_silver, write_parquet, write_silver


def main() -> int:
    parser = argparse.ArgumentParser(prog="polar-pipeline")
    subparsers = parser.add_subparsers(dest="command", required=True)
    bronze_parser = subparsers.add_parser("stage-bronze", help="copy an artifact and write its manifest")
    bronze_parser.add_argument("input", type=Path)
    bronze_parser.add_argument("--output", type=Path, required=True)
    bronze_parser.add_argument("--source", default="nsidc")
    bronze_parser.add_argument("--version", default="4")
    bronze_parser.add_argument("--synthetic", action="store_true")
    parse_parser = subparsers.add_parser("parse-nsidc", help="validate an NSIDC CSV and print counts")
    parse_parser.add_argument("input", type=Path)
    silver_parser = subparsers.add_parser("build-silver", help="normalize an NSIDC CSV into Silver JSONL")
    silver_parser.add_argument("input", type=Path)
    silver_parser.add_argument("--output", type=Path, required=True)
    silver_parser.add_argument("--source", default="nsidc")
    silver_parser.add_argument("--version", default="4")
    silver_parser.add_argument("--artifact-sha256", required=True)
    silver_parser.add_argument("--parquet-output", type=Path)
    args = parser.parse_args()

    if args.command == "stage-bronze":
        print(stage_bronze(args.input, args.output, source_slug=args.source, source_version=args.version, synthetic=args.synthetic))
        return 0
    accepted, rejected = parse_nsidc_file(args.input)
    if args.command == "build-silver":
        batch = build_silver(
            accepted,
            rejected,
            source_slug=args.source,
            source_version=args.version,
            artifact_sha256=args.artifact_sha256,
        )
        paths = write_silver(batch, args.output)
        parquet_path = write_parquet(batch, args.parquet_output) if args.parquet_output else None
        suffix = f" parquet={parquet_path}" if parquet_path else ""
        print(f"accepted={len(batch.observations)} quarantined={len(batch.quarantine)} output={paths['manifest']}{suffix}")
        return 0
    print(f"accepted={len(accepted)} rejected={len(rejected)}")
    return 1 if rejected else 0


if __name__ == "__main__":
    raise SystemExit(main())
