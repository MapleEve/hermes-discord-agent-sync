from __future__ import annotations

import json
from pathlib import Path

import pytest

try:
    from hermes_discord_agent_sync.binding_store import BindingStore, ThreadBindingRecord
except ImportError:  # pragma: no cover - compatibility fallback during package transition
    from src.binding_store import BindingStore, ThreadBindingRecord


def make_record(thread_id: str, *, task_title: str = 'Initial task') -> ThreadBindingRecord:
    return ThreadBindingRecord(
        thread_id=thread_id,
        parent_channel_id='parent-1',
        project_key='alpha',
        project_dir='/tmp/alpha',
        task_title=task_title,
        session_key='session-1',
    )


def test_binding_store_returns_empty_state_for_missing_file(tmp_path: Path) -> None:
    store = BindingStore(tmp_path / 'state' / 'bindings.json')

    assert store.load_all() == {}
    assert store.get('missing-thread') is None


def test_binding_store_returns_empty_state_for_empty_file(tmp_path: Path) -> None:
    path = tmp_path / 'bindings.json'
    path.write_text('', encoding='utf-8')
    store = BindingStore(path)

    assert store.load_all() == {}


def test_binding_store_put_and_get_round_trip(tmp_path: Path) -> None:
    path = tmp_path / 'bindings.json'
    store = BindingStore(path)
    record = make_record('thread-123')

    store.put(record)

    assert store.get('thread-123') == record
    assert store.load_all() == {'thread-123': record}

    payload = json.loads(path.read_text(encoding='utf-8'))
    assert payload == {
        'thread-123': {
            'thread_id': 'thread-123',
            'parent_channel_id': 'parent-1',
            'project_key': 'alpha',
            'project_dir': '/tmp/alpha',
            'task_title': 'Initial task',
            'session_key': 'session-1',
        }
    }


def test_binding_store_put_overwrites_existing_record(tmp_path: Path) -> None:
    store = BindingStore(tmp_path / 'bindings.json')

    store.put(make_record('thread-123', task_title='Initial task'))
    updated_record = make_record('thread-123', task_title='Updated task')

    store.put(updated_record)

    assert store.load_all() == {'thread-123': updated_record}
    assert store.get('thread-123') == updated_record


def test_binding_store_save_all_replaces_existing_contents(tmp_path: Path) -> None:
    store = BindingStore(tmp_path / 'bindings.json')
    first_record = make_record('thread-123')
    second_record = make_record('thread-456', task_title='Follow-up task')

    store.save_all({'thread-123': first_record})
    store.save_all({'thread-456': second_record})

    assert store.load_all() == {'thread-456': second_record}
    assert store.get('thread-123') is None
    assert store.get('thread-456') == second_record


def test_binding_store_raises_for_invalid_json(tmp_path: Path) -> None:
    path = tmp_path / 'bindings.json'
    path.write_text('{not valid json', encoding='utf-8')
    store = BindingStore(path)

    with pytest.raises(ValueError, match='contains invalid JSON'):
        store.load_all()


def test_binding_store_raises_for_non_object_json(tmp_path: Path) -> None:
    path = tmp_path / 'bindings.json'
    path.write_text(json.dumps(['not', 'an', 'object']), encoding='utf-8')
    store = BindingStore(path)

    with pytest.raises(ValueError, match='must contain a JSON object'):
        store.load_all()