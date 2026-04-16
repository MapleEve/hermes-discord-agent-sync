from __future__ import annotations

import json
from dataclasses import asdict, dataclass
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
        data = json.loads(self.path.read_text(encoding='utf-8'))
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
