"""Closed JSON vocabulary. All IDs and content come from the supplied directory."""

import json
from hashlib import sha256
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

ID = Annotated[str, StringConstraints(min_length=1, pattern=r"^\S(?:[\s\S]*\S)?$")]
Text = Annotated[str, StringConstraints(pattern=r"\S")]
Value = int | ID
Guard = dict[ID, Annotated[list[Value], Field(min_length=1)]]


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Variable(Model):
    domain: Annotated[list[Value], Field(min_length=1)]
    initial: Value
    reset: bool = False


class Fact(Model):
    text: Text
    at: ID | None = None
    when: Guard = {}


class Card(Model):
    tier: ID
    text: Text
    when: Guard = {}
    knows: list[ID] = []
    may_hint: list[ID] = []
    must_not: list[ID] = []


class Band(Model):
    minimum: int
    tier: ID
    unlock: list[ID] = []


class Actor(Model):
    score_when: Guard = {}
    online: Guard = {}
    channels: list[ID]
    observe: list[ID] = []
    cards: list[Card]
    score: ID | None = None
    bands: list[Band] = []
    pact: int | None = None
    private: ID | None = None


class Example(Model):
    actor: ID
    channel: ID
    mode: Literal["literal", "meaning", "reference"]
    text: Text
    facts: list[ID] = []
    when: Guard = {}
    intent: ID | None = None
    qa: ID | None = None


class Meter(Model):
    key: ID
    delta: int
    empty: dict[ID, Value] = {}


class Event(Model):
    meter: Meter | None = None
    scope: Literal["local", "global"] | Annotated[list[ID], Field(min_length=1)] = (
        "local"
    )
    source: ID
    when: Guard = {}
    set: dict[ID, Value] = {}
    known: list[ID] = []
    points: int = 0
    score: ID | None = None
    affected: ID | None = None
    once: bool = False
    verify: ID | None = None
    record: ID | None = None
    count_limit: int = Field(default=1, ge=1)
    reactions: dict[ID, Annotated[list[ID], Field(min_length=1)]] = {}
    crisis: ID | None = None
    climbs: ID | None = None  # another event's ladder: counted there too, and its reaction plays
    floor: int = Field(default=1, ge=1)  # the rung the first one lands on
    spare: list[ID] = []  # acts where the very first one is let off
    urgent: bool = False  # breaks into the running action instead of queueing behind it


class Edge(Model):
    # Every group needs at least one matching alternative.
    each: list[Annotated[list[Guard], Field(min_length=1)]] = []
    to: ID
    when: Guard = {}
    set: dict[ID, Value] = {}
    known: list[ID] = []
    bind: ID | None = None
    requires: Guard = {}
    failure: ID | None = None


class Route(Model):
    set: dict[ID, Value] = {}
    award: dict[ID, int] = {}
    when: Guard | None = None  # omitted for final else
    to: ID


class Deadline(Model):
    seconds: int = Field(gt=0)
    to: ID


class Disconnect(Deadline):
    counter: ID
    reduced: int = Field(gt=0)


class Kick(Model):
    """Thrown out by the story, not by the network. Every cause shares one count."""

    insert: ID  # the performance that throws the player out
    causes: dict[ID, ID]  # events whose reaction may be that insert, by cause
    beats: dict[ID, ID] = {}  # beats that end with the player outside, by cause
    grace: list[int] = Field(min_length=1)  # seconds to come back, by time; past the list, none
    resume: dict[ID, Annotated[list[int], Field(min_length=1)]] = {}  # event counts after coming back
    to: ID


class Beat(Model):
    act: ID
    title: Text | None = None
    method: ID | None = None
    goals: list[ID] = []
    wait: ID | None = None
    routes: list[Route] = []
    choices: dict[ID, Edge] = {}
    timeout: Deadline | None = None
    leave: Deadline | None = None
    events: list[ID] = []
    ending: bool = False
    critical: bool = False
    fallback: ID = "retry"
    examples: list[Example] = []
    required: dict[ID, list[ID]] = {}
    snapshot: bool = False


class Result(Model):
    fields: dict[ID, Value]
    order: list[ID] = []


class Proof(Model):
    commands: list[dict]
    expect: Result


class Summary(Model):
    to: ID
    fields: dict[ID, ID] = Field(min_length=1)
    departed: dict[ID, Guard] = {}
    exclude: list[Guard] = []
    carry: list[ID] = []
    proofs: dict[ID, Proof] = {}


class Script(Model):
    disconnect: Disconnect | None = None
    kick: Kick | None = None
    summaries: dict[ID, Summary] = {}
    entry: ID
    variables: dict[ID, Variable] = {}
    facts: dict[ID, Fact] = {}
    actors: dict[ID, Actor] = {}
    events: dict[ID, Event] = {}
    affected: dict[ID, list[ID]] = {}
    tables: dict[ID, dict[ID, Text]] = {}
    beats: dict[ID, Beat]


def canonical(obj):
    return json.dumps(
        obj, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    )


def digest(obj):
    return sha256(canonical(obj).encode()).hexdigest()


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key {key}")
        result[key] = value
    return result


def load(directory):
    from .validate import validate

    path = Path(directory)

    def read(file):
        return json.loads(file.read_text(encoding="utf8"), object_pairs_hook=unique)

    beats = {}
    for file in sorted(path.glob("act-*.json")):
        data = read(file)
        if not isinstance(data, dict) or beats.keys() & data.keys():
            raise ValueError(f"invalid or duplicate beats in {file}")
        beats.update(data)
    header = read(path / "script.json")
    if not isinstance(header, dict) or "beats" in header:
        raise ValueError("expected script header")
    return validate(Script(**header, beats=beats))
