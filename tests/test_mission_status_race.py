import pytest

from hermes_cli.missions import MissionBudget, MissionStore


def test_stale_resume_cannot_overwrite_cancellation(tmp_path, monkeypatch):
    path = tmp_path / 'missions.db'
    store = MissionStore(path)
    peer = MissionStore(path)
    mission = store.create_mission(direction='sample', cadence='30m', budget=MissionBudget(max_ticks=1))
    read = store.get_mission

    def cancel_after_read(key):
        snapshot = read(key)
        monkeypatch.setattr(store, 'get_mission', read)
        peer.set_status(key, 'cancelled')
        return snapshot

    monkeypatch.setattr(store, 'get_mission', cancel_after_read)
    with pytest.raises(ValueError, match='status changed'):
        store.set_status(mission.mission_id, 'active')
    reopened = MissionStore(path)
    saved = reopened.get_mission(mission.mission_id)
    assert saved is not None and saved.status == 'cancelled'
    events = reopened.list_events(mission.mission_id)
    assert not any(e['event_type'] == 'mission_resumed' for e in events)
