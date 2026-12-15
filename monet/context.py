from .runtime import matches, tier, unlocked
from .validate import require


def build(s, w, actor, channel):
    a = s.actors[actor]
    require(channel in a.channels, "invisible channel")
    level = tier(s, w, actor)
    card = next((c for c in a.cards if c.tier == level and matches(s, w, c.when)), None)
    n = s.beats[w.node]
    examples = [
        x
        for x in n.examples
        if x.actor == actor and x.channel == channel and matches(s, w, x.when)
    ]
    knows = card.knows if card else []
    hints = card.may_hint if card else []
    facts = {k: s.facts[k].text for k in knows + hints}
    for key in facts:
        require(unlocked(s, w, key), f"card leak {w.node}/{actor}/{key}")
    for x in examples:
        require(
            card and set(x.facts) <= facts.keys(),
            f"example leak {w.node}/{actor}/{channel}",
        )
    require(
        examples or channel not in n.required.get(actor, []),
        f"missing example {w.node}/{actor}/{channel}",
    )
    return dict(
        node=w.node,
        channel=channel,
        actor=actor,
        tier=level,
        card=card.text if card else None,
        facts=facts,
        knows=list(knows),
        may_hint=list(hints),
        known=sorted(w.known & facts.keys()),
        examples=[x.model_dump(exclude={"when"}) for x in examples],
        intents=sorted({x.intent for x in examples if x.intent}),
    )


def context(session, actor, channel):
    return build(session.script, session.state, actor, channel)


def validate_line(ctx, index, text, facts):
    require(
        type(index) is int
        and 0 <= index < len(ctx["examples"])
        and isinstance(text, str)
        and text.strip(),
        "invalid line",
    )
    x = ctx["examples"][index]
    require(set(facts) <= ctx["facts"].keys(), "forbidden facts")
    if x["mode"] == "literal":
        require(text == x["text"], "literal mismatch")
    if x["mode"] != "reference":
        require(set(facts) == set(x["facts"]), "meaning mismatch")
