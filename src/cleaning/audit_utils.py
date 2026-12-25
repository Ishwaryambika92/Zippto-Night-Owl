"""Read-only raw data loading, file integrity hashing, and audit lineage utilities."""

import hashlib
import json
from pathlib import Path
import pandas as pd


RAW_FILES_TO_HASH = [
    "orders.csv",
    "customers.csv",
    "stores.csv",
    "riders.csv",
    "experiment_assignment.csv",
    "cost_rider_by_hour.csv",
    "cost_sheet.json",
    "README.md",
    "questions.md",
]


def compute_file_sha256(path: Path) -> str:
    """Compute SHA-256 checksum of a file in chunks without modifying it."""
    hasher = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def snapshot_raw_fingerprints(raw_dir: Path) -> dict[str, dict[str, object]]:
    """Capture size, modified timestamp, and SHA-256 hash for every file in data/raw."""
    fingerprints: dict[str, dict[str, object]] = {}
    for fname in RAW_FILES_TO_HASH:
        fpath = raw_dir / fname
        if not fpath.exists():
            raise FileNotFoundError(f"Expected raw file missing: {fpath}")
        stat = fpath.stat()
        fingerprints[fname] = {
            "size_bytes": stat.st_size,
            "mtime_ns": stat.st_mtime_ns,
            "sha256": compute_file_sha256(fpath),
        }
    return fingerprints


def load_raw_datasets(raw_dir: Path) -> dict[str, object]:
    """Load all raw CSV datasets and cost_sheet.json in read-only mode."""
    datasets: dict[str, object] = {
        "orders": pd.read_csv(raw_dir / "orders.csv"),
        "customers": pd.read_csv(raw_dir / "customers.csv"),
        "stores": pd.read_csv(raw_dir / "stores.csv"),
        "riders": pd.read_csv(raw_dir / "riders.csv"),
        "experiment_assignment": pd.read_csv(raw_dir / "experiment_assignment.csv"),
        "cost_rider_by_hour": pd.read_csv(raw_dir / "cost_rider_by_hour.csv"),
    }
    with (raw_dir / "cost_sheet.json").open("r", encoding="utf-8") as f:
        datasets["cost_sheet"] = json.load(f)
    return datasets


def attach_raw_lineage(orders_raw: pd.DataFrame) -> pd.DataFrame:
    """Copy orders and preserve original row index, city, timestamp, and UTC flag."""
    df = orders_raw.copy()
    df["source_row_index"] = df.index.astype("int64")
    df["city_raw"] = df["city"]
    df["created_at_raw"] = df["created_at"]
    df["is_utc_raw"] = df["source_system"].eq("legacy_pos")
    return df
