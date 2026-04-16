from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from json import JSONDecodeError
from pathlib import Path
from typing import Optional


@dataclass(slots=True)
class ThreadBindingRecord:
    thread_id: str
    parent_channel_id: str
    project_key: str
    project_dir: str
    task_title: str
    session_key: Optional[str] = None


class BindingStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def load_all(self) -> dict[str, ThreadBindingRecord]:
        if not self.path.exists():
            return {}

        raw_payload = self.path.read_text(encoding='utf-8').strip()
        if not raw_payload:
            return {}

        try:
            data = json.loads(raw_payload)
        except JSONDecodeError as exc:
            raise ValueError(f'Binding store at {self.path} contains invalid JSON') from exc

        if not isinstance(data, dict):
            raise ValueError(f'Binding store at {self.path} must contain a JSON object')

        return {k: ThreadBindingRecord(**v) for k, v in data.items()}

    def save_all(self, records: dict[str, ThreadBindingRecord]) -> None:
        payload = {k: asdict(v) for k, v in records.items()}
        self.path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')

    def get(self, thread_id: str) -> Optional[ThreadBindingRecord]:
        return self.load_all().get(str(thread_id))

    def put(self, record: ThreadBindingRecord) -> None:
        records = self.load_all()
        records[str(record.thread_id)] = record
        self.save_all(records)
