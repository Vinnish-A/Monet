import json
from pathlib import Path

from scripts.momo.knowledge import broadcast_data


def test_viewer_history():
    root = Path(__file__).parents[1] / 'scripts/momo'
    viewers = broadcast_data()['archive']['viewers']
    assert set(viewers) == set(json.loads((root/'quiet_viewers.json').read_text())['names'])
    occupied = {v['day'] for v in broadcast_data()['vods']}
    poses = set(broadcast_data()['archive']['rests'])
    for name, row in viewers.items():
        days = [day for day, line in row['visits'] if line.strip()]
        assert len(days) == 3 and 1 < days[0] < days[1] < days[2] < 1030
        assert row['pose'] in poses and 0 <= row['round'] < 6
        assert 0 < row['away'] < 240
        if 'next' in row:
            friend, reply = row['next']
            first, _, last = viewers[friend]['visits']
            assert first[0] < days[2]+1 < last[0] and name in reply
            days.append(days[2]+1)
        assert occupied.isdisjoint(days)
        occupied.update(days)


def test_profiles_stop_before_the_last_broadcast():
    root = Path(__file__).parents[1] / 'scripts/momo'
    profiles = json.loads((root/'quiet_profiles.json').read_text())
    viewers = broadcast_data()['archive']['viewers']
    assert profiles.keys() == viewers.keys()
    for name, profile in profiles.items():
        row = viewers[name]
        assert row['avatar'] == profile['avatar']
        assert profile['joined'] <= row['visits'][0][0]
        for item in [profile['live'], *profile['posts'], *profile['notes'], *profile['gifts']]:
            if not item:
                continue
            for user in (name, item.get('from'), item.get('to')):
                if user in viewers:
                    assert item['day'] < viewers[user]['visits'][-1][0], user
