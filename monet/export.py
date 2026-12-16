from .validate import targets


def design(s, report):
    return dict(
        script=s.model_dump(),
        stats={k: v for k, v in report.items() if k != "witnesses"},
        nodes=len(s.beats),
        edges=sum(len(list(targets(n))) for n in s.beats.values()),
    )


def ring(session):
    return dict(
        nodes=[
            dict(
                id=k,
                act=n.act,
                title=n.title,
                ending=n.ending,
                to=sorted(set(targets(n))),
            )
            for k, n in session.script.beats.items()
        ],
        path=list(session.path),
        checkpoints=[dict(node=c["node"], at=c["at"]) for c in session.checkpoints],
    )


def settlement(session):
    w = session.state
    reasons = {}
    for key, reason in w.broken.items():
        private = session.script.actors[key].private
        last = next(
            (
                row["line"]["text"]
                for row in reversed(session.dialogue)
                if row["line"].get("actor") == key and row["line"]["channel"] == private
            ),
            None,
        )
        reasons[key] = dict(**reason, last=last)
    return dict(online=w.snapshot, broken=reasons)
