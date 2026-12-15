"""Exercise the CLI including interpreter startup, validation and witness output."""

import json
import subprocess
import sys
from time import perf_counter


def test_scale(tmp_path):
    variables = {f"v{i}": dict(domain=[0, 1], initial=0, reset=True) for i in range(50)}
    (tmp_path / "script.json").write_text(
        json.dumps(dict(entry="n0", variables=variables))
    )
    for act in range(6):
        beats = {}
        for i in range(50):
            k = act * 50 + i
            var = f"v{i // 2 + 25 * (act % 2)}"
            nxt = f"n{k + 1}"
            if k == 299:
                beat = dict(ending=True)
            elif i % 2:
                beat = dict(
                    choices={str(v): dict(to=nxt, when={var: [v]}) for v in (0, 1)}
                )
            else:
                beat = dict(
                    choices={str(v): dict(to=nxt, set={var: v}) for v in (0, 1)}
                )
            beats[f"n{k}"] = dict(act=str(act), **beat)
        (tmp_path / f"act-{act}.json").write_text(json.dumps(beats))
    start = perf_counter()
    data = subprocess.check_output(
        [sys.executable, "-m", "monet", "check", str(tmp_path)]
    )
    elapsed = perf_counter() - start
    r = json.loads(data)
    print(f"300 beats, 50 variables, {r['states']} states, {elapsed:.3f}s")
    assert r["states"] == 449 and len(r["witnesses"]) == 300
    assert not r["unreachable_choices"] and r["endings"] == ["n299"]
    assert elapsed < 10
