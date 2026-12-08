"""Extract stage: deterministic CSV reader with encoding/BOM handling and line numbering."""

import csv
import io
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List


@dataclass
class ExtractedDataset:
    source_name: str
    headers: List[str]
    rows: List[Dict[str, str]]  # Includes '_row_num' metadata as str


def extract_csv_bytes(csv_bytes: bytes, source_name: str = "upload.csv") -> ExtractedDataset:
    """Decodes UTF-8/BOM bytes into normalized header and stripped string rows."""
    try:
        text_content = csv_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text_content = csv_bytes.decode("latin-1")

    reader = csv.DictReader(io.StringIO(text_content))
    raw_headers = reader.fieldnames or []
    headers = [h.strip() for h in raw_headers if h is not None and h.strip()]

    rows: List[Dict[str, str]] = []
    for line_idx, raw_row in enumerate(reader, start=2):
        # Skip completely empty trailing rows
        cleaned = {(k.strip() if k else ""): (v.strip() if v is not None else "") for k, v in raw_row.items() if k}
        if not any(cleaned.values()):
            continue
        cleaned["_row_num"] = str(line_idx)
        rows.append(cleaned)

    return ExtractedDataset(source_name=source_name, headers=headers, rows=rows)


def extract_csv_file(file_path: str | Path) -> ExtractedDataset:
    p = Path(file_path)
    return extract_csv_bytes(p.read_bytes(), source_name=p.name)
