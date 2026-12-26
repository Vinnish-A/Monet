"""Glory IF. The graph owns milestones; the ledger owns individual observations."""

from __future__ import annotations

import random
from pathlib import Path
from functools import lru_cache

from . import Session, context, load, glory_notes
from .glory_community import correspondence, in_box, typing_seconds
from .glory_social import GOALS, DRAFTS, LINES, DM_LINES
from .glory_inquiry import INDEX, REPLAYS, investigation, resident_plan
from .glory_evidence import (
    clip_actions,
    clip_text,
    cooperation,
    evidence,
    original,
    questions,
    renewed_offers,
)
from .glory_reactions import (
    answers,
    challenge_action,
    claim,
    gray_actions,
    host_memory,
    public_actions,
)

CAST = ("newcomer", "cheese", "27", "xiaoman", "night", "momo")
NAMES = dict(zip(CAST, ("新人", "芝士焗饭", "27", "小满", "夜航", "寞寞")))
VIEWERS = CAST[:-1]
RESIDENTS = VIEWERS[1:]
OPEN = {"public", "order", "reply", "question", "exit", "relogin", "kick", "reconnect"}


@lru_cache
def script():
    return load(Path(__file__).resolve().parents[1] / "scripts/glory")


def require(ok, why):
    if not ok:
        raise ValueError(why)


def action(kind, text="", target="", priority=1, **attrs):
    return dict(kind=kind, text=text, target=target, priority=priority, **attrs)


class Game:
    def __init__(self, seed):
        self.seed = seed
        self.session = Session(script(), seed)
        rng = random.Random(seed)
        self.room = rng.choice(
            [
                i * 100 + j
                for i in range(1, 7)
                for j in range(1, 19)
                if (i, j) != (3, 14)
            ]
        )
        self.ranking = rng.sample(
            ["在吗", "橘子汽水", "阿柚", "小林"] + [NAMES[a] for a in RESIDENTS], 8
        )
        self.password = "".join(
            str(1 + self.ranking.index(name))
            for name in ("在吗", "橘子汽水", "阿柚", "小林")
        )
        self.tick = 0
        self.acquired = None
        self.clues = {}
        self.notes = {a: {} for a in CAST}
        self.writing = {}
        self.paused_writing = {}
        self.events = []
        self.last = {}
        self.reports = {a: [] for a in RESIDENTS}
        self.unclassified = []
        self.box_intents = {}
        self.missed = {a: {} for a in RESIDENTS}
        self.focus = {a: "public" for a in CAST}
        self.unread = {a: [] for a in CAST}
        self.initiative = dict(zip(CAST, rng.sample(range(len(CAST)), len(CAST))))
        self.drafts = {}
        self.pending = {}
        self.facts = {a: set() for a in CAST}
        self.queue = []
        self.gone = []
        self.connected = False
        self.spilled = False
        self.credit = 200
        self.distortions = {}
        self.interruptions = dict.fromkeys(VIEWERS, 0)
        self.questions = []
        self.verify_until = 0
        self.considered = 0
        self.witnesses = []

        self.detour = 0
        self.knocks = 0
        self.disturbed = 0
        self.kicks = 0
        self.remaining = 0
        self.reason = ""
        self.route = ""
        self.steps = []
        self.profiles = {
            a: context(self.session, a, "open")["card"] for a in CAST if a != "newcomer"
        }

    @property
    def node(self):
        return self.session.state.node

    def choose(self, name):
        self.session.apply({"op": "choice", "name": name})
        self.steps.append(name)

    def save(self):
        return {
            k: (sorted_facts(v) if k == "facts" else v)
            for k, v in vars(self).items()
            if k not in ("session", "profiles")
        }

    @classmethod
    def restore(cls, data):
        game = cls(data["seed"])
        for name in data["steps"]:
            game.choose(name)
        for key in game.save():
            if key != "steps":
                setattr(game, key, data[key])
        game.facts = {a: set(v) for a, v in game.facts.items()}
        return game

    def emit(self, who, kind, text="", target="", *, answer=None):
        seen = set(CAST) if kind in OPEN else {who, target}
        if kind == "question":
            self.questions.append(len(self.events) + 1)
        seen -= set(self.queue + self.gone)
        if self.node == "G4b" and who != "newcomer":
            seen.discard("newcomer")
        # Incoming DMs and off-screen messages wait for the recipient's own focus.
        for a in tuple(seen):
            if (
                a not in CAST
                or who == a
                or kind in ("exit", "relogin", "kick", "reconnect")
            ):
                continue
            if (
                kind in ("public", "reply", "question", "order")
                and self.focus[a] != "public"
                and not (self.focus[a] == "box" and (kind == "question" or answer))
                or kind in ("dm", "promise")
                and self.focus[a] != who
            ):
                self.unread[a].append(len(self.events) + 1)
                seen.remove(a)
        self.events.append(
            dict(
                id=len(self.events) + 1,
                actor=who,
                kind=kind,
                target=target,
                text=text,
                tick=self.tick,
                seen=[a for a in CAST if a in seen],
                **({"answer": answer} if answer else {}),
            )
        )

    def read(self, actor, window):
        self.focus[actor] = window
        pending = []
        forwarded = []
        for ref in self.unread[actor]:
            e = self.events[ref - 1]
            source = "public" if e["kind"] in OPEN else e["actor"]
            if window == source or (window == "box" and in_box(e)):
                e["seen"].append(actor)
                forwarded.extend(e.get("sources", ()))
                if actor == "newcomer" and e.get("warning"):
                    self.facts[actor].add("warned")
                if e.get("pact") and source not in self.gone + self.queue:
                    self.facts[actor].add("offer")
                    self.facts[actor].discard("answered")
                if e.get("witness") and actor == "newcomer":
                    self.witnesses.append(e["actor"])
            else:
                pending.append(ref)
        self.unread[actor] = pending
        self._read_sources(actor, forwarded)

    def _read_sources(self, actor, sources):
        if not sources:
            return
        for ref in sources:
            event = self.events[ref - 1]
            if actor not in event["seen"]:
                event["seen"].append(actor)
        self.unread[actor] = [i for i in self.unread[actor] if i not in sources]

    def quote_sources(self, actor, option, ids):
        """Resolve the sender's local question numbers before their view can change."""
        if not ids:
            return []
        require(option["kind"] == "dm" and not option.get("fixed"), "not a free DM")
        rows = self.lookup(actor, "box", ids)
        require(all(row["answer"] is not None for row in rows), "not yet answered")
        originals = [e["id"] for e in self.events if actor in e["seen"]]
        questions = {originals[i - 1] for i in ids}
        return [
            e["id"]
            for e in self.events
            if actor in e["seen"]
            and (e["id"] in questions or e.get("answer") in questions)
        ]

    def cooperation(self, actor):
        """Backend only. Agents never receive points or the main script."""
        return cooperation(
            actor, NAMES[actor], self.perceived(actor), self.reports[actor]
        )

    def forwarded_admission(self, line):
        return any(
            self.events[i - 1].get("answer")
            and self.events[i - 1]["actor"] == "momo"
            and self.events[i - 1]["text"] == original().tables["found_out"]["qbox"]
            for i in line.get("sources", [])
        )

    def reviewable(self):
        for ref in tuple(self.unclassified):
            line = self.events[ref - 1]
            actor = line["target"]
            if actor in line["seen"] and actor not in self.gone + self.queue:
                yield actor, ref, line["text"]

    def resolve_dm(self, actor, ref, invitation, kind):
        require(ref in self.unclassified, "already handled")
        line = self.events[ref - 1]
        require(line["target"] == actor and actor in line["seen"], "not a read DM")
        if self.forwarded_admission(line):
            self.register_dm(actor, ref, "clever_" + NAMES[actor])
        elif kind != "none":
            self.register_dm(actor, ref, kind)
        if invitation and "救我" in line["text"] and "promise" not in self.facts[actor]:
            line["pact"] = True
            self.facts[actor].add("offer")
            self.facts[actor].discard("answered")
            self.facts["newcomer"].add("asked:" + actor)
        self.unclassified.remove(ref)

    def register_dm(self, actor, ref, kind):
        """Register an adjudicated Act IV speech event on a real, read message.

        Only the trusted backend calls this. Never accept reports from a model
        proposal or a browser. QA and video receipts have their own verification.
        """
        require(actor in RESIDENTS and 0 < ref <= len(self.events), "invalid receipt")
        line = self.events[ref - 1]
        require(
            line["kind"] == "dm"
            and line["actor"] == "newcomer"
            and line["target"] == actor
            and actor in line["seen"],
            "not a read DM",
        )
        name = NAMES[actor]
        script = original()
        event = script.events.get(kind)
        require(
            event
            and event.source == "dm:" + name
            and not event.verify
            and event.score == script.actors[name].score
            and event.points,
            "not a registered speech event",
        )
        if kind == "clever_" + name:
            require(self.forwarded_admission(line), "missing forwarded original")
        receipt = [ref, kind]
        if receipt in self.reports[actor]:
            return
        self.reports[actor].append(receipt)
        facts = self.facts[actor]
        if "promise" in facts and not self.cooperation(actor).bind:
            facts.remove("promise")
            facts.update(("broken", "withdrawing"))

    def expected_helpers(self):
        """The newcomer may rely on a promise until they see it withdrawn."""
        helpers = set()
        for event in self.events:
            if "newcomer" not in event["seen"]:
                continue
            if event["kind"] == "promise" and event["target"] == "newcomer":
                helpers.add(event["actor"])
            elif event.get("withdrawal") or event["kind"] == "exit":
                helpers.discard(event["actor"])
        return helpers

    def perceived(self, actor):
        out = []
        question_ids = {}
        for e in self.events:
            if actor not in e["seen"]:
                continue
            who = e["actor"]
            if e["kind"] == "question":
                question_ids[e["id"]] = len(out) + 1
                if who != actor:
                    who = ""
            out.append(
                dict(
                    id=len(out) + 1,
                    actor=who,
                    kind=e["kind"],
                    target=e["target"],
                    text=e["text"],
                )
            )
            if "sources" in e:
                out[-1]["quotes"] = [
                    question_ids[ref] for ref in e["sources"] if ref in question_ids
                ]
        return out

    def box_unread(self, actor):
        return any(in_box(self.events[ref - 1]) for ref in self.unread[actor])

    def records(self, actor, history=None):
        if history is None:
            history = self.perceived(actor)
        originals = (e for e in self.events if actor in e["seen"])
        unread = (self.events[ref - 1] for ref in self.unread[actor])
        return correspondence(actor, zip(originals, history, strict=True), unread, OPEN)

    def lookup(self, actor, window, ids):
        """Read a set of entries from the actor's current snapshot, never by global ID."""
        records = self.records(actor)
        if window in ("public", "notebook", "box"):
            rows = records[window]
        else:
            rows = records["conversations"].get(window, [])
        by_id = {row["id"]: row for row in rows}
        require(all(i in by_id for i in ids), "entry not visible")
        return [by_id[i] for i in ids]

    def agreement_memory(self, actor):
        # At most one agreement per resident this round. Only the two parties
        # know the terms, and a cancellation can still be unread.
        agreements = {}
        for event in self.events:
            if actor not in event["seen"]:
                continue
            sender = event["actor"]
            if event["kind"] == "promise":
                agreements[sender] = (
                    f"{NAMES[sender]}→{NAMES[event['target']]} 约好「{event['text']}」"
                )
            elif event.get("withdrawal") and sender in agreements:
                agreements[sender] += f"。后来撤回「{event['text']}」"
        return list(agreements.values())

    def view(self, actor):
        history = self.perceived(actor)
        agreements = self.agreement_memory(actor)
        memory = [
            f"{e['kind']} {NAMES.get(e['actor'], '')}→{NAMES.get(e['target'], '')} {e['text']}"
            for e in history
            if e["kind"] in ("inspect", "reply", "gray", "edit")
        ][len(agreements) - 12 :] + agreements
        secret = {}
        goal = "" if actor == "newcomer" else GOALS[actor]
        if actor == "momo":
            memory.extend(host_memory(self.facts[actor], self.events))
            secret["forbidden"] = [
                "原主播",
                "鬼壳",
                "真门",
                "夺回身体",
                "抢这具身体",
                "夺走身体",
            ]
            goal = (
                "你在写题，公屏有人想看你做动作时，接他的话。点播是花积分让你做个动作。"
                if self.node == "G0a"
                else "维持日常自习的样子，从公开话题中判断大家怀疑到了哪一步。"
            )
        pending = []
        f = self.facts[actor]
        options = self.options(actor, history)
        if "offer" in f and "answered" not in f:
            if any(opt["kind"] == "promise" for opt in options):
                pending.append("已经决定帮他，等把暗号说定。")
            else:
                pending.append("新人求你关网页。只说你亲自核对过什么，还有哪一点不信。")
        if "promise" in f:
            pending.append("你答应听见新人在公屏求救就断开。")
        plan = {}
        if actor in RESIDENTS:
            targets = [a for a in VIEWERS if a not in self.gone + self.queue]
            plan, step = resident_plan(action, actor, history, f, targets)
            plan["missed"] = self.missed[actor].get(plan["next"], 0)
            if (
                step
                and options
                and actor not in self.pending
                and not options[0].get("settlement")
            ):
                options.append(dict(step, advance=True))
        return dict(
            actor=actor,
            profile=self.profiles[actor] if actor != "newcomer" else "",
            plan=plan,
            evidence=evidence(history, actor) if actor in RESIDENTS else [],
            focus=self.focus[actor],
            agreements=agreements,
            goal=goal,
            **secret,
            waiting_ticks=self.tick
            - next(
                (e["tick"] for e in reversed(self.events) if e["actor"] == actor), 0
            ),
            pending=pending,
            initiative=self.initiative[actor],
            memory=memory,
            events=history,
            records=self.records(actor, history),
            notes=glory_notes.personal_copy(
                self.notes[actor], self._visible_ids(actor)
            ),
            writing=actor in self.writing,
            tick=self.tick,
            actions=options,
        )

    def options(self, a, history):
        if (
            a in self.gone
            or a in self.queue
            or self.node not in ("G0a", "G0b", "G1", "G4b")
        ):
            return []
        f = self.facts[a]
        if self.node == "G4b" and a == "newcomer":
            if self.knocks or self.remaining <= 16:
                return [action("reconnect", "重新进入", fixed=True)]
            return []
        if a in self.pending:
            text, intent = self.pending[a]
            return gray_actions(action, a, text, intent, f, history)
        if "withdrawing" in f:
            return [
                action(
                    "dm",
                    "刚才说的不算了",
                    "newcomer",
                    fixed=True,
                    settlement=True,
                    withdrawal=True,
                )
            ]
        if a == "momo":
            if "provoked" in self.facts["newcomer"] and "sent_warning" not in f:
                return [action("reply", "再闹就请你出去啦。", fixed=True, warning=True)]
            if self.questions:
                ref = self.questions[0]
                return answers(
                    action,
                    ref,
                    self.events[ref - 1]["text"],
                    self.box_intents.get(str(ref)),
                )
            heard = [e for e in history if e["kind"] in ("public", "reply")]
            if (
                not heard
                or heard[-1]["kind"] == "reply"
                or heard[-1]["id"] <= self.considered
            ):
                return []
            return public_actions(action, heard, NAMES, self.initiative[a])
        own = [e for e in history if e["actor"] == a]

        def count(k):
            return sum(e["kind"] == k for e in own)

        targets = [t for t in VIEWERS if t != a and t not in self.gone + self.queue]
        opts = challenge_action(action, a, NAMES[a], history)
        windows = {}
        for ref in self.unread[a]:
            event = self.events[ref - 1]
            dest = (
                "box"
                if in_box(event)
                else "public"
                if event["kind"] in OPEN
                else event["actor"]
            )
            windows[dest] = None
        for dest in windows:
            title = {"box": "翻看提问箱", "public": "翻看公屏"}.get(dest)
            opts.append(
                action(
                    "inspect",
                    title or "打开和" + NAMES[dest] + "的私聊",
                    priority=4 if dest != "public" else 2,
                    window=dest,
                    fixed=True,
                )
            )
        variation = 0 if a == "newcomer" else self.seed
        before_order = (
            a == "newcomer"
            and self.node == "G0a"
            and not any(
                e["kind"] == "inspect" and e["text"].startswith("点播栏") for e in own
            )
        )
        before_pen = a == "newcomer" and self.node in ("G0a", "G0b")
        if a not in self.drafts:
            if before_order:
                bank = LINES[a][:1]
            else:
                bank = DRAFTS[a][:2] if before_pen else DRAFTS[a]
            draft = bank[(variation + count("draft")) % len(bank)]
            opts.append(
                action(
                    "draft",
                    draft,
                    variants=bank,
                    priority=5 if count("draft") == 0 else 2,
                )
            )
        if self.node == "G0a" and a == "newcomer":
            if self.tick >= 14 and "hesitated" not in f and "cheese" in targets:
                opts.append(
                    action(
                        "dm",
                        "这两百分花出去会怎么样？",
                        "cheese",
                        8,
                        hesitate=True,
                        fixed=True,
                    )
                )
            if not before_order:
                opts.append(action("order", "/200 比个心", priority=10, fixed=True))
        if self.node == "G1" and a == "newcomer":
            opts.extend(
                investigation(action, history, f, targets, renewed_offers(self.events))
            )
            if (
                "day0" in f
                and "willing" not in f
                and "called" not in f
                and self.expected_helpers()
            ):
                opts.append(
                    action("public", "救我", priority=12, signal=True, fixed=True)
                )
            if (
                self.kicks == 0
                and "protect" not in f
                and ("provoked" not in f or "warned" in f)
            ):
                if "warned" in f:
                    opts.append(
                        action(
                            "public",
                            "我还偏要试一次",
                            priority=8,
                            offense=True,
                            fixed=True,
                        )
                    )
                else:
                    opts.append(
                        action(
                            "public",
                            "再试一次你能把我怎么样",
                            priority=8,
                            trial=True,
                            fixed=True,
                        )
                    )
            if "protect" not in f and "frightened" in f:
                if "last_warning" in f or len(self.gone) == len(RESIDENTS):
                    opts.append(action("exit", "离线", priority=13, fixed=True))
                else:
                    opts.append(
                        action(
                            "draft",
                            "我不想再进去了，先把网页关了",
                            priority=12,
                            ultimatum=True,
                            fixed=True,
                        )
                    )
        if a in RESIDENTS and "promise" in f and self.focus[a] != "public":
            opts.append(
                action("inspect", "切回公屏", priority=6, window="public", fixed=True)
            )
        if a in RESIDENTS and "test" in f and "checked" not in f:
            opts.append(
                action(
                    "inspect",
                    "核对了自己的画面和刚才的输入记录",
                    priority=7,
                    check=True,
                    fixed=True,
                )
            )
        if (
            a in RESIDENTS
            and "checked" in f
            and "confirmed" not in f
            and "pledge" not in f
            and "newcomer" in targets
            and self.node == "G1"
        ):
            testimony = {
                "27": "我没按发送。输入框还有字",
                "night": "我也试过",
                "cheese": "你也能收到那个字?",
                "xiaoman": "我这里也有。我刚才没发出去。",
            }
            opts.append(
                action("dm", testimony[a], "newcomer", 6, witness=True, fixed=True)
            )
        if a in RESIDENTS:
            if "offer" in f or any(
                e["actor"] != a
                and e["kind"] in ("public", "dm", "reply")
                and "笔" in e["text"]
                for e in history
            ):
                opts.extend(questions(action, history))
            clips = {
                e["clip"]
                for e in self.events
                if "clip" in e
                and e["actor"] == "newcomer"
                and e["target"] == a
                and a in e["seen"]
            }
            opts.extend(clip_actions(action, clips, history, a))
        if a in RESIDENTS and "offer" in f and "answered" not in f:
            if "newcomer" in targets and "broken" not in f and self.cooperation(a).bind:
                return [
                    action(
                        "promise",
                        original().tables["offer"][NAMES[a]],
                        "newcomer",
                        fixed=True,
                        settlement=True,
                    )
                ]
            opts.append(
                action(
                    "dm",
                    "你先找别人",
                    "newcomer",
                    5,
                    decline=True,
                    fixed=True,
                    aim="拒绝这次邀约，不让对方白等",
                )
            )
        if (
            a == "cheese"
            and self.node == "G1"
            and "protect" not in f
            and "delay" not in f
        ):
            if self.tick - self.acquired >= 22 and self.seed % 3 == 0:
                opts.append(action("exit", "离线", priority=7, fixed=True))
        if (
            a in RESIDENTS
            and self.node == "G1"
            and "protect" not in f
            and "delay" not in f
            and "promise" not in f
        ):
            # It takes repeated interference, plus a personal trigger, to make a regular bolt.
            shocks = sum(
                e["kind"] == "inspect" and "写字声停了" in e["text"] for e in own
            )
            motive = {
                "xiaoman": any(
                    "阿柚" in e["text"] or "橘子汽水" in e["text"] for e in history
                ),
                "27": any("小林" in e["text"] for e in history),
                "night": any(
                    e["kind"] == "public" and "夜航" in e["text"] for e in history
                ),
            }
            if shocks >= 3 and motive.get(a, False):
                opts.append(action("exit", "离线", priority=8, fixed=True))
        limit = 1 if before_order else 2 if before_pen else None
        lines = LINES[a][:limit]
        if targets:
            first = (variation + count("dm")) % len(targets)
            private = DM_LINES[a][:limit]
            line = private[(variation + count("dm")) % len(private)]
            for to in targets[first:] + targets[:first]:
                opts.append(
                    action(
                        "dm",
                        line,
                        to,
                        3 if a == "27" else 0 if a == "night" else 1,
                        variants=private,
                    )
                )
        if a != "night":
            opts.append(
                action(
                    "public",
                    lines[(variation + count("public")) % len(lines)],
                    variants=lines,
                )
            )
        opts.append(action("question", priority=0))
        opts.append(action("wait"))
        return opts

    def _visible_ids(self, actor):
        return (e["id"] for e in self.events if actor in e["seen"])

    def _revise_notes(self, actor, proposal):
        if proposal.get("notes"):
            self.notes[actor] = glory_notes.revise(
                self.notes[actor], proposal["notes"], list(self._visible_ids(actor))
            )

    def schedule(self, who, proposal):
        """Start composing. Do not expose a line or settle its effects before send."""
        require(who not in self.writing, "already composing")
        options = self.view(who)["actions"]
        require(0 <= proposal["index"] < len(options), "invalid action")
        opt = options[proposal["index"]]
        text = opt["text"] if opt.get("fixed") else proposal["text"]
        sources = self.quote_sources(who, opt, proposal.get("quotes"))
        seconds = typing_seconds(who, opt, text)
        if not seconds:
            self.commit(who, proposal)
            return
        self._revise_notes(who, proposal)
        self.last[who] = self.tick
        self.writing[who] = dict(
            until=self.tick + seconds, option=opt, text=text, sources=sources
        )

    def finish_writing(self):
        for who in list(self.writing):
            job = self.writing.get(who)
            if not job or self.tick < job["until"]:
                continue
            del self.writing[who]
            # A new message may have reordered the menu. Never reuse an index.
            options = self.view(who)["actions"]
            original = job["option"]
            for i, current in enumerate(options):
                if current == original:
                    proposal = {"index": i, "text": job["text"]}
                    if job["sources"]:
                        visible = (e for e in self.events if who in e["seen"])
                        proposal["quotes"] = [
                            n
                            for n, e in enumerate(visible, 1)
                            if e["kind"] == "question" and e["id"] in job["sources"]
                        ]
                    self.commit(who, proposal)
                    break
            else:
                self.emit(who, "interrupted")

    def commit(self, who, proposal):
        """Settle an action. The room scheduler owns timing via schedule()."""
        require(who not in self.writing, "already composing")
        view = self.view(who)
        options = view["actions"]
        require(0 <= proposal["index"] < len(options), "invalid action")
        opt = options[proposal["index"]]
        k, to = opt["kind"], opt["target"]
        sources = self.quote_sources(who, opt, proposal.get("quotes"))
        text = opt["text"] if opt.get("fixed") else proposal["text"]
        self._revise_notes(who, proposal)
        self.last[who] = self.tick
        if who in RESIDENTS and any(a.get("advance") for a in options):
            next_step = view["plan"]["next"]
            if opt.get("advance"):
                self.missed[who].pop(next_step, None)
            else:
                self.missed[who][next_step] = view["plan"]["missed"] + 1
        if who in VIEWERS:
            if k in ("accept", "edit", "reject"):
                self.interruptions[who] += 1
            else:
                self.interruptions[who] = 0
        f = self.facts[who]
        if k == "wait":
            if "considered" in opt:
                self.considered = opt["considered"]
            return
        if opt.get("window"):
            self.read(who, opt["window"])
        elif k in ("dm", "promise"):
            self.read(who, to)
        elif k == "question":
            self.read(who, "box")
        elif k in OPEN:
            self.read(who, "public")
        elif k == "inspect" and (
            opt.get("archive")
            or opt.get("day")
            or opt.get("replay")
            or opt.get("verify")
            or opt.get("segment")
            or opt.get("ranking")
        ):
            self.focus[who] = "archive"
        if k == "draft":
            self.drafts[who] = dict(text=text, until=self.tick + 9)
        challenge = False
        if k in ("accept", "edit", "reject"):
            original, intent = self.pending.pop(who)
            if opt.get("publish"):
                self.read(who, "public")
                self.emit(who, "public", text)
            elif k != "reject":
                f.add(intent)
                if intent == "order" and who == "cheese":
                    self.emit(who, "public", "你也点一个试试?")
                if (
                    who == "newcomer"
                    and intent == "give"
                    and self.node == "G1"
                    and "identity" in f
                    and "investigated" in f
                    and self.witnesses
                    and not self.gone
                    and not self.queue
                ):
                    disputed = any(
                        e["kind"] == "reply" and e["text"] == claim(NAMES[who])
                        for e in view["events"]
                    )
                    if disputed and len(set(self.witnesses)) < 2:
                        text = "还有谁能证明？"
                    elif "verified" in f:
                        f.add("willing")
                        text = "见了面，我把笔给你。"
                    elif self.verify_until >= self.tick:
                        text = "你还没答我。"
                    else:
                        text = "那就再试一次。"
                        challenge = True
                if k == "accept":
                    self.emit(who, "public", original)
        if opt.get("hesitate"):
            f.add("hesitated")
        if opt.get("contact"):
            f.add("contact:" + to)
        if opt.get("pact"):
            if "asked:" + to in f:
                f.add("retried:" + to)
            f.add("asked:" + to)

        if opt.get("decline") or k == "promise":
            f.add("answered")
        if k == "promise":
            f.add("promise")
        if opt.get("witness"):
            f.add("confirmed")

        if opt.get("check"):
            f.add("checked")
        elif opt.get("compare"):
            f.add("compared")
            text = "看了自己的桌沿，没见有笔掉下来。"
        elif opt.get("report"):
            f.add("reported")
        elif opt.get("errand"):
            f.add("errand")
        elif opt.get("crosscheck"):
            f.add("crosschecked")
            listed = "listed:868" in self.facts["newcomer"]
            if listed:
                text = "小林的号还亮着，回放列表里有第 868 天。"
                f.add("listed:868")
            else:
                text = "小林的号还亮着，回放列表从第 867 天跳到了第 869 天。"
        elif opt.get("verify"):
            text = clip_text(f"{opt['verify']}:end")
        elif opt.get("segment"):
            text = clip_text(opt["segment"])
        elif opt.get("ranking"):
            f.add("ranked")
            text = "亲密度榜  " + " / ".join(self.ranking)
        elif opt.get("archive"):
            f.add("investigated")
            text = INDEX
        elif opt.get("refresh"):
            if "listed:868" in self.facts["newcomer"]:
                f.add("listed:868")
                text = "回放列表里多了第 868 天"
            else:
                text = "第 868 天仍不在回放列表里。"
            f.add("refreshed")
        elif opt.get("replay"):
            f.add(f"watched:{opt['replay']}")
            text = REPLAYS[opt["replay"]]
        elif opt.get("day"):
            f.add("day0")
            duration = (
                "?:??"
                if "delay" in f or self.disturbed >= 4
                else f"0{self.room // 100}:{self.room % 100:02}"
            )
            text = "第 0 天 · 试播　在吗　" + duration
        if k == "order":
            require(self.credit >= 200 and who == "newcomer", "unpaid")
            self.choose("order")
            self.credit -= 200

        if k == "exit":
            if who == "newcomer":
                self.close_inputs()
                self.reason = "quit"
                self.choose("leave")
                return
            self.depart(who)
            return
        if opt.get("signal"):
            f.add("called")
        if k == "enter":
            if "willing" not in f and "called" in f:
                helpers = [
                    a
                    for a in RESIDENTS
                    if "promise" in self.facts[a]
                    and a not in self.gone + self.queue
                    and self.cooperation(a).exit
                    and any(e.get("signal") and a in e["seen"] for e in self.events)
                ]
                for a in helpers:
                    self.depart(a)
            self.close_inputs()
            self.choose("enter")
        if k == "reconnect":
            self.choose("return")
            self.remaining = 0
        self.emit(who, k, text, to, answer=opt.get("answer"))
        if (
            who == "newcomer"
            and self.node == "G1"
            and k == "dm"
            and not opt.get("fixed")
        ):
            self.unclassified.append(len(self.events))
        if k == "question" and not opt.get("fixed") and self.node == "G1":
            self.box_intents[str(len(self.events))] = None
        if sources:
            self.events[-1]["sources"] = sources
            if to in self.events[-1]["seen"]:
                self._read_sources(to, sources)
        if k in ("accept", "edit", "reject") and who in self.paused_writing:
            job = self.paused_writing.pop(who)
            job["until"] += self.tick
            self.writing[who] = job
        if opt.get("withdrawal"):
            f.remove("withdrawing")
            self.events[-1]["withdrawal"] = True
        if opt.get("decline"):
            self.events[-1]["decline"] = True
        if "clip" in opt:
            self.events[-1]["clip"] = opt["clip"]
            f.add(f"shared:{opt['clip']}:{to}")
        if "unlock" in opt:
            self.questions.pop()  # the listing itself answers this question
            day = opt["unlock"]
            f.add(f"listed:{day}")
            self.emit(who, "inspect", f"回放列表里多了第 {day} 天")
        if who == "momo" and opt.get("aim"):
            f.add(f"reply:{len(self.events)}:{opt['aim']}")
        if challenge:
            self.verify_until = self.tick + 15
            line = "那你把我这边的写字声再停一下"
            self.drafts[who] = dict(text=line, until=self.verify_until)
            self.emit(who, "draft", line)
        if opt.get("signal"):
            self.events[-1]["signal"] = True
        if opt.get("pact") or opt.get("witness"):
            attr = "pact" if opt.get("pact") else "witness"
            self.events[-1][attr] = True
            if to in self.events[-1]["seen"]:
                if attr == "pact":
                    self.facts[to].add("offer")
                    self.facts[to].discard("answered")
                else:
                    self.witnesses.append(who)
        if opt.get("ultimatum"):
            f.add("last_warning")
        if opt.get("trial"):
            f.add("provoked")
        if opt.get("warning"):
            f.add("sent_warning")
            self.events[-1]["warning"] = True
            if "newcomer" in self.events[-1]["seen"]:
                self.facts["newcomer"].add("warned")
        if opt.get("offense"):
            self.kick()
        if opt.get("answer"):
            require(self.questions.pop(0) == opt["answer"], "different question")
            self.box_intents.pop(str(opt["answer"]), None)

    def close_inputs(self, actors=VIEWERS):
        for actor in actors:
            self.writing.pop(actor, None)
            self.paused_writing.pop(actor, None)
            if actor in self.pending:
                self.emit(actor, "interrupted", "光标消失了")
                del self.pending[actor]
            self.drafts.pop(actor, None)

    def depart(self, actor):
        require(actor in RESIDENTS and actor not in self.queue + self.gone, "absent")
        self.close_inputs((actor,))
        self.emit(actor, "exit", "离线")
        self.queue.append(actor)
        self.verify_until = 0
        if "willing" in self.facts["newcomer"]:
            self.facts["newcomer"].remove("willing")
            self.emit("newcomer", "draft", "你答应过不带走他们的")

    def kick(self):
        self.close_inputs(("newcomer",))
        self.emit("newcomer", "kick", "被移出直播间")
        self.choose("kick")
        self.kicks += 1
        self.remaining = max(8, 30 // self.kicks)
        self.knocks = 0

    def advance(self):
        self.tick += 1
        self.finish_writing()
        if self.tick == 8 and self.node == "G0a":
            self.emit("newcomer", "inspect", "点播栏　比心 200 积分　余额 200 积分")
        self.drafts = {a: d for a, d in self.drafts.items() if d["until"] >= self.tick}
        self.distortions = {a: t for a, t in self.distortions.items() if t >= self.tick}
        if self.node == "G4b" and not self.queue:
            self.remaining -= 1
            if self.remaining <= 0:
                self.close_inputs()
                self.reason = "expired"
                self.choose("expired")
        if self.queue and self.node in ("G6", "G7"):
            self.detour += 1

    def player(self, op, target="", text="", intent=""):
        require(not self.session.stage()["ending"], "finished")
        if self.queue:
            require(op == "relogin" and target == self.queue[0], "away")
            self.gone.append(self.queue.pop(0))
            self.emit(target, "relogin", "进入直播间")
            return
        if op == "awaken":
            self.choose("awaken")
        elif op == "gray":
            require(target in self.drafts and text.strip(), "no opening")
            self.drafts.pop(target)
            if target in self.writing:
                job = self.writing.pop(target)
                job["until"] -= self.tick
                self.paused_writing[target] = job
            self.pending[target] = (text, intent)
            self.emit("", "gray", text, target)
        elif op == "offset":
            require(
                target in VIEWERS
                and target not in self.queue + self.gone
                and self.node in ("G0a", "G0b", "G1"),
                "not watching",
            )
            if (
                target == "newcomer"
                and self.verify_until
                and self.tick <= self.verify_until
                and target not in self.distortions
            ):
                self.facts[target].add("verified")
                # He initiated the test. He is waiting for this response even
                # if he had previously stopped answering unsolicited gray.
                self.interruptions[target] = 0
                self.verify_until = 0
            if target == "newcomer" and self.node == "G1":
                self.disturbed += 1
            self.distortions[target] = self.tick + 4
            self.emit(target, "inspect", "写字声停了，笔还在动。")
            if target == "newcomer" and (
                len(self.gone) == len(RESIDENTS)
                or self.gone
                and self.kicks
                and self.disturbed >= 4
            ):
                self.facts[target].add("frightened")
            # After two interruptions they still notice the audio change, but return
            # to what they were doing before opening a fresh composition window.
            if target not in self.pending and self.interruptions[target] < 2:
                self.drafts[target] = dict(
                    text={
                        "27": "你听见没有",
                        "xiaoman": "寞寞？",
                        "night": "…",
                        "cheese": "她是不是看我了?",
                        "newcomer": "你们那边也没声音吗",
                    }[target],
                    until=self.tick + 9,
                )
                self.emit(target, "draft", self.drafts[target]["text"])
        elif op == "connect":
            require(self.node in ("G0a", "G0b") and target in VIEWERS, "wrong frame")
            self.connected = self.connected or target == "newcomer"
        elif op == "spill":
            require(self.node == "G0b" and not self.spilled, "no spill")
            self.spilled = True
        elif op == "knock":
            require(self.node == "G4b", "wrong door")
            self.knocks += 1
            self.emit("newcomer", "inspect", "门外有人敲门。")
        elif op in ("meet", "run"):
            require(op == "run" or "willing" in self.facts["newcomer"], "no agreement")
            self.choose(op)
            if op == "meet":
                self.route = "offered"
        elif op in ("deliver", "seize", "reclaim"):
            self.choose(op)
            if op == "seize":
                self.route = "caught"
        else:
            raise ValueError("unknown event")
        if self.node == "G0b" and self.spilled and self.connected:
            self.choose("catch")
            self.acquired = self.tick
            self.emit("newcomer", "inspect", "笔掉在了网页下面")

    def entrance_view(self):
        require(self.node == "G6", "outside tower")
        return dict(events=self.perceived("newcomer"), worn=sorted(self.password))

    def verify_clues(self, guesses):
        """Admit guesses backed by this runner's own playback and ranking records."""
        screens = {
            e["text"]
            for e in self.perceived("newcomer")
            if e["actor"] == "newcomer" and e["kind"] == "inspect"
        }
        clues = {}
        trial = f"第 0 天 · 试播　在吗　0{self.room // 100}:{self.room % 100:02}"
        if guesses.get("destination") == self.room and trial in screens:
            clues["destination"] = guesses["destination"]
        if (
            guesses.get("digits") == self.password
            and "亲密度榜  " + " / ".join(self.ranking) in screens
            and (trial in screens or "第 0 天 · 试播　在吗　?:??" in screens)
            and set(REPLAYS.values()) <= screens
        ):
            clues["digits"] = guesses["digits"]
        return clues

    def screen(self):
        return dict(
            node=self.node,
            tick=self.tick,
            actors=list(VIEWERS),
            events=[
                {
                    k: ("" if k == "actor" and e["kind"] == "question" else v)
                    for k, v in e.items()
                    if k
                    not in (
                        "seen",
                        "pact",
                        "witness",
                        "signal",
                        "withdrawal",
                        "warning",
                        "clip",
                        "sources",
                        "decline",
                    )
                }
                for e in self.events[-75:]
            ],
            drafts=self.drafts,
            focus=self.focus,
            offset=list(self.distortions),
            connected=self.connected,
            spilled=self.spilled,
            gone=self.gone,
            away=self.queue[0] if self.queue else None,
            door=self.remaining,
            route=self.route,
            reason=self.reason,
            tower=(
                dict(
                    room=self.room,
                    detour=self.detour,
                    offered="willing" in self.facts["newcomer"],
                    digits=self.clues.get("digits"),
                    destination=self.clues.get("destination"),
                )
                if self.node in ("G6", "G7")
                else None
            ),
        )


def sorted_facts(facts):
    return {k: sorted(v) for k, v in facts.items()}
