"""OpenClone Data Engineering Engine: pluggable adapters, ETL/ELT, batch/streaming, quality & lineage."""
from __future__ import annotations

import json
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Callable, Dict, List


class DataStorageAdapter(ABC):
    """Pluggable storage interface decoupling pipelines from any single database."""

    @abstractmethod
    def read(self, dataset_name: str) -> List[Dict[str, Any]]:
        raise NotImplementedError

    @abstractmethod
    def write(self, dataset_name: str, rows: List[Dict[str, Any]]) -> int:
        raise NotImplementedError


class InMemoryDataAdapter(DataStorageAdapter):
    def __init__(self) -> None:
        self._store: Dict[str, List[Dict[str, Any]]] = {}

    def read(self, dataset_name: str) -> List[Dict[str, Any]]:
        return [dict(r) for r in self._store.get(dataset_name, [])]

    def write(self, dataset_name: str, rows: List[Dict[str, Any]]) -> int:
        self._store[dataset_name] = [dict(r) for r in rows]
        return len(rows)


class JSONLDataAdapter(DataStorageAdapter):
    def __init__(self, base_dir: Path) -> None:
        self.base_dir = Path(base_dir).resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def read(self, dataset_name: str) -> List[Dict[str, Any]]:
        p = self.base_dir / f"{dataset_name}.jsonl"
        if not p.is_file():
            return []
        return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]

    def write(self, dataset_name: str, rows: List[Dict[str, Any]]) -> int:
        p = self.base_dir / f"{dataset_name}.jsonl"
        p.write_text("\n".join(json.dumps(r) for r in rows) + ("\n" if rows else ""), encoding="utf-8")
        return len(rows)


class DataEngineeringEngine:
    """Orchestrates ingestion, ETL/ELT, batch/micro-batch streaming, quality checks, and lineage."""

    def __init__(self, adapter: DataStorageAdapter | None = None) -> None:
        self.adapter = adapter or InMemoryDataAdapter()
        self.lineage: List[Dict[str, Any]] = []

    def ingest(self, dataset_name: str, rows: List[Dict[str, Any]]) -> int:
        count = self.adapter.write(dataset_name, rows)
        self.lineage.append({"stage": "INGEST", "target": dataset_name, "rows": count, "timestamp": time.time()})
        return count

    def validate_quality(self, rows: List[Dict[str, Any]], required_fields: List[str], unique_key: str | None = None) -> Dict[str, Any]:
        missing_fields = sum(1 for r in rows if any(r.get(f) is None for f in required_fields))
        duplicates = 0
        if unique_key:
            vals = [r.get(unique_key) for r in rows]
            duplicates = len(vals) - len(set(vals))
        passed = missing_fields == 0 and duplicates == 0 and len(rows) > 0
        return {
            "passed": passed,
            "row_count": len(rows),
            "missing_field_rows": missing_fields,
            "duplicate_keys": duplicates,
        }

    def run_etl(
        self,
        source_dataset: str,
        target_dataset: str,
        transform_fn: Callable[[Dict[str, Any]], Dict[str, Any]],
        required_fields: List[str] | None = None,
    ) -> Dict[str, Any]:
        raw = self.adapter.read(source_dataset)
        transformed = [transform_fn(dict(r)) for r in raw]
        quality = self.validate_quality(transformed, required_fields or [])
        if not quality["passed"]:
            raise ValueError(f"Data quality gate failed for '{target_dataset}': {quality}")
        written = self.adapter.write(target_dataset, transformed)
        self.lineage.append({
            "stage": "ETL",
            "source": source_dataset,
            "target": target_dataset,
            "rows": written,
            "timestamp": time.time(),
        })
        return {"source": source_dataset, "target": target_dataset, "rows_written": written, "quality": quality}

    def run_micro_batch_stream(
        self,
        events: List[Dict[str, Any]],
        target_dataset: str,
        batch_size: int = 10,
        transform_fn: Callable[[Dict[str, Any]], Dict[str, Any]] | None = None,
    ) -> Dict[str, Any]:
        fn = transform_fn or (lambda x: x)
        processed: List[Dict[str, Any]] = []
        batches = 0
        for i in range(0, len(events), max(1, batch_size)):
            chunk = [fn(dict(e)) for e in events[i : i + max(1, batch_size)]]
            processed.extend(chunk)
            batches += 1
        existing = self.adapter.read(target_dataset)
        self.adapter.write(target_dataset, existing + processed)
        self.lineage.append({"stage": "STREAM", "target": target_dataset, "batches": batches, "rows": len(processed)})
        return {"batches_processed": batches, "events_processed": len(processed), "target": target_dataset}
