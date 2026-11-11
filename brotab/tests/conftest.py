import pytest

from brotab.mediator import audit


@pytest.fixture(autouse=True)
def private_audit_log(tmp_path, monkeypatch):
    """Mediators started by the tests write their audit log to a temporary
    directory, never to the real ~/.local/state/brotab/audit.jsonl."""
    monkeypatch.setattr(audit, 'AUDIT_PATH', str(tmp_path / 'audit-state' / 'audit.jsonl'))
    monkeypatch.setattr(audit, 'CONFIG_PATH', str(tmp_path / 'audit-config.json'))
