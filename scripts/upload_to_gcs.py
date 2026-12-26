"""Upload local NASA C-MAPSS FD001 raw files to Google Cloud Storage."""

from __future__ import annotations

import argparse
from pathlib import Path
from google.cloud import storage


UPLOAD_MAP = {
    "train_FD001.txt": "raw/train/train_FD001.txt",
    "test_FD001.txt": "raw/test/test_FD001.txt",
    "RUL_FD001.txt": "raw/test_rul/RUL_FD001.txt",
}


def upload_files(data_dir: Path, bucket_name: str, project_id: str | None = None) -> None:
    client = storage.Client(project=project_id)
    bucket = client.bucket(bucket_name)

    for filename, blob_path in UPLOAD_MAP.items():
        local_path = data_dir / filename
        if not local_path.exists():
            print(f"[SKIP] Missing local file: {local_path}")
            continue
        blob = bucket.blob(blob_path)
        blob.upload_from_filename(str(local_path))
        print(f"[UPLOADED] {local_path} -> gs://{bucket_name}/{blob_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Upload FD001 files to GCS.")
    parser.add_argument("--data-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--bucket", required=True)
    parser.add_argument("--project", default=None)
    args = parser.parse_args()
    upload_files(args.data_dir, args.bucket, args.project)
