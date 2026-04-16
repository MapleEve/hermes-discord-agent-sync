from __future__ import annotations

from pathlib import Path

from hermes_discord_agent_sync.env_tools import load_dotenv_file, merge_env, resolve_state_dir


def test_load_dotenv_file_parses_key_values(tmp_path: Path) -> None:
    env_file = tmp_path / '.env.local'
    env_file.write_text(
        '# comment\nDISCORD_BOT_TOKEN=test-token\nDISPATCH_CHANNEL_ID=123\nQUOTED="hello"\n',
        encoding='utf-8',
    )

    loaded = load_dotenv_file(env_file)

    assert loaded == {
        'DISCORD_BOT_TOKEN': 'test-token',
        'DISPATCH_CHANNEL_ID': '123',
        'QUOTED': 'hello',
    }


def test_merge_env_prefers_later_non_empty_values() -> None:
    merged = merge_env({'A': '1', 'B': ''}, {'B': '2', 'C': '3'})
    assert merged == {'A': '1', 'B': '2', 'C': '3'}


def test_resolve_state_dir_uses_env_value() -> None:
    state_dir = resolve_state_dir({'HDS_STATE_DIR': '.tmp/state'})
    assert state_dir == Path('.tmp/state')
