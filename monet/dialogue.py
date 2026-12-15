"""Compile actor, shared and scene text into the server-only agent contract."""
from __future__ import annotations

import json
from importlib.resources import files
from typing import Any

from .delivery import BOUNDARY_LINES, COMMON_HUMAN_CHINESE_RULES, SURFACE_EXAMPLES
from .errors import GraphVerificationError
from .personas import PersonaSpec
from .stage_cards import (
    CAST_STAGE_CARDS,
    COMPOSER_STAGE_CARDS,
    MONET_STAGE_CARDS,
    QBOX_STAGE_CARDS,
    SHARED_CORE_PREFIX,
    resolve_composer_card_key,
    resolve_qbox_card_key,
    resolve_stage_card_key,
)

CARD_GROUPS = {
    "cast": ("persona", "her", "crowd", "npc", "regs"),
    "shared": ("world", "rules", "setting"),
    "scene": ("examples", "callback", "kind_gift", "kind_qbox", "kind_chat", "kind_extra", "kind_ambient", "kind_npc"),
}
SCENE_KEYS = {
    "chat", "first", "must", "words", "goodbye", "qbox", "gift", "npc",
    "npc_welcome", "extra", "ambient", "npc_react", "reply",
}


def compile_dialogue() -> dict[str, Any]:
    cards = files("monet.catalog.momo").joinpath("cards")
    prompts = {}
    for group, stems in CARD_GROUPS.items():
        for stem in stems:
            path = cards.joinpath(group, f"{stem}.md")
            if not path.is_file() or not (prompt := path.read_text(encoding="utf-8").strip()):
                raise GraphVerificationError(f"Missing dialogue card {group}/{stem}")
            prompts[stem] = prompt
    keys = json.loads(cards.joinpath("scene", "keys.json").read_text(encoding="utf-8"))
    for key in SCENE_KEYS:
        if not keys.get(key, "").strip():
            raise GraphVerificationError(f"Missing scene instructions for {key}")
    room_text = json.loads(cards.joinpath("scene", "room.json").read_text(encoding="utf-8"))
    room_text["BOUNDARY_LINES"] = dict(BOUNDARY_LINES)
    for key in ("STAGE_TONE", "SCENE", "AT_VOICE", "AT_MOOD", "FIRE_GIST", "FIRE_EX", "BOUNDARY_LINES"):
        if not room_text.get(key):
            raise GraphVerificationError(f"Missing live-room instructions for {key}")
    return {
        "room_text": room_text,
        "prompts": prompts,
        "scene_keys": keys,
        "human_rules": COMMON_HUMAN_CHINESE_RULES,
        "surface_examples": dict(SURFACE_EXAMPLES),
    }


def check_dialogue(personas: dict[str, PersonaSpec]) -> None:
    from .catalog.momo.actors import ACT_NOTES

    compile_dialogue()
    if not SHARED_CORE_PREFIX.strip() or not COMMON_HUMAN_CHINESE_RULES.strip():
        raise GraphVerificationError("Missing shared dialogue instructions")
    for actor in ("寞寞", "芝士焗饭", "小满", "夜航", "27", "死号残响"):
        if actor not in personas:
            raise GraphVerificationError(f"Missing persona {actor}")
        if actor not in ACT_NOTES or len(ACT_NOTES[actor]) != 5 or not all(note.strip() for note in ACT_NOTES[actor]):
            raise GraphVerificationError(f"Missing per-act direction for {actor}")
        card = personas[actor]
        for field in ("display_name", "public_identity", "core_drive", "hidden_truth", "leverage_point"):
            if not getattr(card, field).strip():
                raise GraphVerificationError(f"Missing {actor}.{field}")
        if not card.epistemic_channels or not card.blindspots or not card.dispositions:
            raise GraphVerificationError(f"Missing knowledge boundaries for {actor}")
        if not card.voice.stress_shift_rule.strip() or card.voice.max_chars <= 0:
            raise GraphVerificationError(f"Missing voice contract for {actor}")
        if not SURFACE_EXAMPLES.get(actor, "").strip():
            raise GraphVerificationError(f"Missing speech examples for {actor}")
        if card.role_kind == "living_regular" and not CAST_STAGE_CARDS.get(actor, "").strip():
            raise GraphVerificationError(f"Missing stage card for {actor}")
    for group, resolver in (
        (MONET_STAGE_CARDS, resolve_stage_card_key),
        (QBOX_STAGE_CARDS, resolve_qbox_card_key),
        (COMPOSER_STAGE_CARDS, resolve_composer_card_key),
    ):
        required = {resolver(act=act) for act in range(6)}
        if group is MONET_STAGE_CARDS:
            required.add(resolve_stage_card_key(act=1, window_tag="egg_window"))
        missing = required - group.keys()
        if missing:
            raise GraphVerificationError(f"Missing stage cards {sorted(missing)}")
        for key, stage in group.items():
            if stage.card_key != key or not stage.card_body.strip():
                raise GraphVerificationError(f"Invalid stage card {key}")
