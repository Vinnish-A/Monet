"""Server-side history. Never hydrate a State from disk."""

import json
import os
import re
import time
from dataclasses import asdict
from copy import deepcopy
from pathlib import Path
from tempfile import NamedTemporaryFile

from .context import context, validate_line
from .runtime import initial, step, available, vocabulary, grace
from .schema import ID, Model, Text, canonical, digest, unique
from .validate import require, validate


class Line(Model):
    channel: ID
    text: Text
    actor: ID | None = None
    facts: list[ID] = []
    example: int | None = None


def fingerprint(w):
    data = asdict(w)
    for key, value in data.items():
        if isinstance(value, set):
            data[key] = sorted(value)
    return digest(data)


class Session:
    def __init__(self, script, seed=0):
        require(type(seed) is int, "invalid seed")
        self.script = validate(script)
        self.seed = seed
        self.version = digest(script.model_dump())
        self.state, self.path = initial(script)
        self.start = digest([seed, self.path, fingerprint(self.state)])
        self.records = []
        self.dialogue = []
        self.checkpoints = [
            dict(
                at=0,
                node=self.state.node,
                op="start",
                crossings=[],
                summaries=deepcopy(self.state.summaries),
            )
        ]
        self.stopped = None

    def stage(self):
        """Trusted server view after the last command."""
        w = self.state
        n = self.script.beats[w.node]
        paused = w.away or (w.active and w.active[0] == "crisis")
        fallback = None
        if self.records and self.records[-1]["command"]["op"] == "fault":
            fallback = w.faults[-1]["fallback"]
        return dict(
            node=w.node,
            act=n.act,
            ending=n.ending,
            events=vocabulary(self.script, w),
            active=w.active,
            away=w.away,
            critical=n.critical,
            fallback=fallback,
            method=None if paused or n.wait == "action_settled" else n.method,
            choices=[]
            if paused
            else [k for k, c in n.choices.items() if available(self.script, w, c)],
            timeout=n.timeout.seconds if n.timeout else None,
            grace=grace(self.script, w),
        )

    def report(self, event, line=None):
        """Only this event input is exposed to the recognizer."""
        if line is not None:
            require(Line.model_validate(line).actor is None, "expected player source")
        if event is None:
            return self.apply(None, line)
        return self.apply({"op": "report", "event": event}, line)

    def apply(self, cmd, line=None):
        if cmd is None and line is None:
            return False
        w = self.state
        text = None
        if line is not None:
            item = Line.model_validate(line)
            require(set(item.facts) <= self.script.facts.keys(), "unknown facts")
            if item.actor:
                ctx = context(self, item.actor, item.channel, history_limit=0)
                require(set(item.facts) <= ctx["facts"].keys(), "line leak")
                if item.example is not None:
                    validate_line(ctx, item.example, item.text, item.facts)
            else:
                require(item.example is None, "player example")
            text = item.model_dump(exclude_none=True)
        if cmd is None:
            cmd = {"op": "chat"}
        if cmd == {"op": "chat"}:
            require(text, "empty chat")
            new, path, crossings = w, [], []
        else:
            new, path, crossings = step(self.script, w, cmd)
            if new is w:
                return False
            if cmd["op"] == "display":
                x = self.script.beats[w.node].examples[cmd["index"]]
                if text is None:
                    text = dict(
                        actor=x.actor,
                        channel=x.channel,
                        text=x.text,
                        facts=list(x.facts),
                    )
                require(
                    (text.get("actor"), text["channel"]) == (x.actor, x.channel),
                    "wrong QA",
                )
                ctx = context(self, x.actor, x.channel, history_limit=0)
                index = ctx["examples"].index(x.model_dump(exclude={"when"}))
                validate_line(ctx, index, text["text"], text["facts"])
                new.qa[x.qa] = text["text"]
        at = len(self.records) + 1
        if text:
            self.dialogue.append(dict(at=at, line=text))
        self.records.append(
            dict(
                command=json.loads(canonical(cmd)),
                after=fingerprint(new),
                line=digest(text),
                path=path,
                summaries=deepcopy(
                    {a: r for a, r in new.summaries.items() if a not in w.summaries}
                ),
                crossings=crossings,
            )
        )
        self.path.extend(path)
        self.state = new
        if cmd["op"] not in ("chat", "fault"):
            self.checkpoints.append(
                dict(
                    at=at,
                    node=new.node,
                    op=cmd["op"],
                    crossings=crossings,
                    summaries=deepcopy(new.summaries),
                )
            )
        return True

    def export(self):
        return json.loads(
            canonical(
                dict(
                    decisions=dict(
                        script=self.version,
                        seed=self.seed,
                        start=self.start,
                        records=self.records,
                    ),
                    dialogue=self.dialogue,
                )
            )
        )

    def restore_checkpoint(self, at):
        require(
            type(at) is int and any(x["at"] == at for x in self.checkpoints),
            "unknown checkpoint",
        )
        data = self.export()
        data["decisions"]["records"] = self.records[:at]
        data["dialogue"] = [x for x in self.dialogue if x["at"] <= at]
        return replay(self.script, data)


def replay(script, data, debug=False):
    try:
        d = data["decisions"]
        session = Session(script, d["seed"])
        require(debug or session.version == d["script"], "script mismatch")
        require(
            set(data) == {"decisions", "dialogue"}
            and set(d) == {"script", "seed", "start", "records"}
            and isinstance(d["records"], list),
            "bad save",
        )
        lines = {}
        for x in data["dialogue"]:
            require(
                set(x) == {"at", "line"}
                and type(x["at"]) is int
                and 0 < x["at"] <= len(d["records"])
                and x["at"] not in lines,
                "bad dialogue",
            )
            lines[x["at"]] = x["line"]
        if d["start"] != session.start:
            if debug:
                session.stopped = 0
                return session
            raise ValueError("start mismatch")
        for at, record in enumerate(d["records"], 1):
            try:
                require(
                    record["line"] == digest(lines.get(at))
                    and session.apply(record["command"], lines.get(at))
                    and canonical(record) == canonical(session.records[-1]),
                    f"diverged at {at}",
                )
            except (ValueError, KeyError, TypeError, IndexError, AttributeError):
                if not debug:
                    raise
                previous = Session(script, d["seed"])
                for i, row in enumerate(d["records"][: at - 1], 1):
                    previous.apply(row["command"], lines.get(i))
                previous.stopped = at
                return previous
        require(
            canonical(session.dialogue) == canonical(data["dialogue"]),
            "dialogue mismatch",
        )
        return session
    except (KeyError, TypeError, IndexError, AttributeError) as exc:
        raise ValueError("invalid save") from exc


def jump(script, report, node, *, seed=0, before=None):
    require(node in report["witnesses"], "no proven witness")
    session = Session(script, seed)
    for cmd in report["witnesses"][node]:
        if before:
            before(session, cmd)
        session.apply(cmd)
    require(node in session.path, "bad witness")
    return session


class Store:
    def __init__(self, root, session_id):
        require(re.fullmatch(r"[A-Za-z0-9_-]{1,128}", session_id), "invalid session")
        self.root = Path(root) / session_id
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.meta = self.root / "session.json"

    def write(self, path, obj):
        with NamedTemporaryFile(
            dir=self.root, mode="w", encoding="utf8", delete=False
        ) as tmp:
            tmp.write(canonical(obj))
        os.replace(tmp.name, path)

    def enter(self):
        """Start the entrance clock. True only the first time; reloads and restores keep it."""
        if self.meta.exists():
            return False
        self.write(self.meta, {"started": time.time_ns()})
        return True

    @property
    def started(self):
        """Before the player enters, the clock still reads zero."""
        if not self.meta.exists():
            return time.time_ns()
        return json.loads(self.meta.read_text())["started"]

    def slot(self, index):
        require(type(index) is int and 1 <= index <= 6, "invalid slot")
        return self.root / f"{index}.json"

    def save(self, index, session):
        self.write(self.slot(index), session.export())

    def load(self, index, script, debug=False):
        return replay(
            script,
            json.loads(
                self.slot(index).read_text(encoding="utf8"), object_pairs_hook=unique
            ),
            debug,
        )

    def delete(self, index):
        self.slot(index).unlink(missing_ok=True)
