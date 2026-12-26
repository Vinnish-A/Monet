import json

import pytest
from monet import check
from monet.glory import CAST, Game, VIEWERS, script


def act(g, a, kind, target=None, **flags):
    candidates = g.view(a)["actions"]
    i = next(
        i
        for i, c in enumerate(candidates)
        if c["kind"] == kind
        and (target is None or target == c["target"])
        and all(c.get(k) == v for k, v in flags.items())
    )
    g.commit(a, dict(index=i, text=candidates[i]["text"]))


def restore(g):
    saved = json.loads(json.dumps(g.save(), ensure_ascii=False))
    after = Game.restore(saved)
    assert g.screen() == after.screen()
    assert [g.view(a) for a in CAST] == [after.view(a) for a in CAST]
    return after


def awaken(seed=2):
    g = Game(seed)
    g.player("awaken")
    return g


def setup(seed=2):
    g = awaken(seed)
    for _ in range(8):
        g.advance()
    act(g, "newcomer", "order")
    return g


def held(seed=2):
    g = setup(seed)
    g.player("spill")
    g.player("connect", "newcomer")
    assert g.node == "G1"
    return g


def unlock_trial(g):
    if "investigated" not in g.facts["newcomer"]:
        act(g, "newcomer", "inspect", archive=True)
    for day in (412, 868, 655, 0):
        act(g, "newcomer", "question", unlock=day)


def test_paths():
    report = check(script())
    assert not report["unreachable"]
    assert set(report["proven_endings"]) == {"F1", "F2", "G8"}


@pytest.mark.parametrize("actor", VIEWERS)
def test_no_inside_information(actor):
    g = awaken()
    content = json.dumps(g.view(actor), ensure_ascii=False)
    for word in ("鬼壳", "另一个意识", "原主播", "分离", "幕后", "真门", "笔仙"):
        assert word not in content
    assert "鬼壳" in g.view("momo")["profile"]


@pytest.mark.parametrize("first", [True, False])
def test_require_both_halves(first):
    g = setup()
    assert g.credit == 0
    for a in VIEWERS[1:]:
        g.player("connect", a)
    g.player("spill" if first else "connect", "newcomer")
    assert g.node == "G0b"
    g = restore(g)
    g.player("connect" if first else "spill", "newcomer")
    assert g.node == "G1"
    g = restore(g)
    with pytest.raises(ValueError):
        g.player("spill")
    assert g.node == "G1"


def test_paid_event_only_after_order():
    g = awaken()
    g.player("connect", "newcomer")
    assert not any(a["kind"] == "order" for a in g.view("newcomer")["actions"])
    with pytest.raises(ValueError):
        g.player("spill")
    assert g.credit == 200


def test_only_recipient_can_see():
    g = held()
    g.emit("27", "dm", "三下", "newcomer")
    g.emit("27", "dm", "两下", "cheese")
    g.player("offset", "night")
    g.player("gray", "night", "再听一次", "other")
    assert not any(e["text"] == "两下" for e in g.perceived("cheese"))
    g = restore(g)
    g.read("cheese", "27")
    g.read("newcomer", "27")
    for a in CAST:
        events = g.view(a)["events"]
        text = " ".join(e["text"] for e in events)
        assert ("三下" in text) == (a in ("27", "newcomer"))
        assert ("两下" in text) == (a in ("27", "cheese"))
        assert ("再听一次" in text) == (a == "night")
        assert all(not e["actor"] for e in events if e["kind"] == "gray")
    act(g, "night", "reject")
    assert not g.pending


def test_relogin_and_past_pact():
    g = held()
    g.facts["cheese"].add("promise")
    g.depart("27")
    g.depart("cheese")
    with pytest.raises(ValueError):
        g.player("relogin", "cheese")
    g.player("relogin", "27")
    g = restore(g)
    g.player("relogin", "cheese")
    assert not g.view("cheese")["actions"]
    with pytest.raises(ValueError):
        g.depart("cheese")
    assert "promise" not in str(g.screen())
    for _ in range(60):
        g.advance()
    unlock_trial(g)
    act(g, "newcomer", "inspect", day=True)
    act(g, "newcomer", "enter")
    assert not g.queue and g.node == "G6"


@pytest.mark.parametrize("come_back", [True, False])
def test_kicked(come_back):
    g = held(1)
    for _ in range(14):
        g.advance()
    act(g, "newcomer", "public", trial=True)
    act(g, "momo", "reply")
    act(g, "newcomer", "public", offense=True)
    g = restore(g)
    assert g.node == "G4b"
    with pytest.raises(ValueError):
        g.player("relogin", "newcomer")
    for _ in range(g.remaining - 1):
        g.advance()
    if come_back:
        g.player("knock")
        act(g, "newcomer", "reconnect")
        assert g.node == "G1" and g.kicks == 1
    else:
        g.advance()
        assert g.node == "F1"
        with pytest.raises(ValueError):
            g.player("knock")


def test_self_exit():
    g = held()
    for a in VIEWERS[1:]:
        g.depart(a)
        g.player("relogin", a)
    g.player("offset", "newcomer")
    act(g, "newcomer", "exit")
    assert g.node == "F1" and g.reason == "quit"


@pytest.mark.parametrize("outcome", ["deliver", "seize", "meet"])
def test_decision(outcome):
    g = held()
    if outcome == "meet":
        g.player("offset", "27")
        g.player("gray", "27", "对账", "test")
        act(g, "27", "edit")
        act(g, "27", "inspect", check=True)
        act(g, "27", "dm", witness=True)
        g.read("newcomer", "27")
        for _ in range(18):
            g.advance()
        act(g, "newcomer", "inspect")
        for intent, line in [("identity", "我才是寞寞"), ("give", "把笔交给我")]:
            g.player("offset", "newcomer")
            g.player("gray", "newcomer", line, intent)
            act(g, "newcomer", "edit")
        assert g.verify_until and "willing" not in g.facts["newcomer"]
        g = restore(g)
        for _ in range(5):
            g.advance()
        g.player("offset", "newcomer")
        g.player("gray", "newcomer", "把笔交给我", "give")
        act(g, "newcomer", "edit")
    for _ in range(50):
        g.advance()
    unlock_trial(g)
    act(g, "newcomer", "inspect", day=True)
    act(g, "newcomer", "enter")
    g = restore(g)
    if outcome != "meet":
        with pytest.raises(ValueError):
            g.player("meet")
        g.player("run")
    g.player(outcome)
    if outcome != "deliver":
        g.player("reclaim")
    assert g.node == ("F2" if outcome == "deliver" else "G8")
    with pytest.raises(ValueError):
        g.player("seize")


def test_not_a_password():
    g = awaken()
    for intent in ("give", "identity", "test", "pledge", "protect", "give"):
        act(g, "newcomer", "wait")
        g.player("offset", "newcomer")
        g.player("gray", "newcomer", intent, intent)
        act(g, "newcomer", "edit")
    assert "willing" not in g.facts["newcomer"]


def test_question_hidden_from_every_other_view():
    g = held()
    g.emit("27", "question", "还在吗")
    assert not g.screen()["events"][-1]["actor"]
    assert not g.view("momo")["events"][-1]["actor"]
    assert g.view("27")["events"][-1]["actor"] == "27"


@pytest.mark.parametrize("reader", ["27", "night", "cheese"])
def test_signal_reaches_only_people_who_read_it(reader):
    g = held(5)
    unlock_trial(g)
    for day in (412, 868):
        act(g, "newcomer", "inspect", replay=day)
    for proof in ("old_pen", "inside"):
        act(g, "newcomer", "question", proof=proof)
        act(g, "momo", "reply")
    for who, day in (("cheese", 868), ("27", 868), ("night", 412)):
        g.read(who, "box")
        g.read(who, "newcomer")
        act(g, "newcomer", "dm", who, clip=day)
        act(g, who, "inspect", verify=day)
        act(g, "newcomer", "dm", who, pact=True)
        g.read(who, "newcomer")
        assert [a["kind"] for a in g.view(who)["actions"]] == ["promise"]
        act(g, who, "promise")
        g.read(who, "public" if who == reader else "xiaoman")
    act(g, "newcomer", "inspect", day=True)
    act(g, "newcomer", "public", signal=True)
    g = restore(g)
    act(g, "newcomer", "enter")
    # Cheese has only a shaky pact. Act V requires firm for him alone.
    assert g.queue == ([] if reader == "cheese" else [reader])
    for other in {"27", "night", "cheese"} - {reader}:
        assert all(e["text"] != "救我" for e in g.perceived(other))


def test_reading_after_departure_confers_no_new_contact():
    g = held()
    g.emit("27", "dm", "刚才怎么了", "night")
    g.emit("xiaoman", "dm", "你还在吗", "night")
    g.depart("27")
    act(g, "night", "inspect", window="27")
    assert [e["text"] for e in g.perceived("night") if e["kind"] == "dm"] == [
        "刚才怎么了"
    ]
    assert not any(c["target"] == "27" for c in g.view("night")["actions"])
    act(g, "night", "inspect", window="xiaoman")
    assert any(e["text"] == "你还在吗" for e in g.perceived("night"))


def test_interrupted_draft_cannot_be_used_after_kick():
    g = held()
    g.player("offset", "newcomer")
    g.kick()
    with pytest.raises(ValueError):
        g.player("gray", "newcomer", "在吗", "other")
    assert not g.pending


def test_gray_cannot_silently_reach_stage():
    g = held()
    g.player("offset", "27")
    g.player("gray", "27", "我才是寞寞", "identity")
    act(g, "27", "edit")
    assert not any(e["kind"] == "gray" for e in g.perceived("momo"))
    assert not any("寞寞" in e["text"] for e in g.perceived("momo"))
    g.emit("27", "public", "她刚才跟我说她是寞寞")
    assert "她是寞寞" in g.perceived("momo")[-1]["text"]


def test_a_hesitant_actor_is_not_forced_to_pay():
    g = awaken()
    for _ in range(24):
        g.advance()
        act(g, "newcomer", "wait")
    act(g, "newcomer", "dm", hesitate=True)
    assert g.credit == 200 and g.node == "G0a"
    act(g, "newcomer", "order")
    g.player("spill")
    for _ in range(5):
        g.advance()
    assert not g.connected and g.node == "G0b"
    assert g.view("night")["actions"]
    assert not any(c["kind"] == "order" for c in g.view("newcomer")["actions"])
    g.player("connect", "newcomer")
    assert g.node == "G1" and g.credit == 0


def test_promise_can_interrupt_a_gray_without_public_disclosure():
    g = held()
    for actor in ("27", "night"):
        g.player("offset", actor)
        g.player("gray", actor, "先对账", "test")
    g.depart("27")
    g = restore(g)
    assert list(g.pending) == ["night"]
    stopped = [e for e in g.events if e["kind"] == "interrupted"]
    assert len(stopped) == 1 and stopped[0]["seen"] == ["27"]
    assert g.events[-1]["kind"] == "exit"
    g.player("relogin", "27")
    g.kick()
    for _ in range(g.remaining):
        g.advance()
    assert g.reason == "expired" and not g.pending and not g.drafts
    assert [e["seen"] for e in g.events if e["kind"] == "interrupted"] == [
        ["27"],
        ["night"],
    ]


def test_invite_depends_on_read_dm_not_other_people_or_unread_mail():
    g = held()
    for _ in range(21):
        g.advance()

    def invitations():
        return {
            a["target"]: a["text"]
            for a in g.view("newcomer")["actions"]
            if a.get("pact")
        }

    assert not invitations()
    act(g, "newcomer", "inspect", archive=True)
    act(g, "newcomer", "question", unlock=412)
    act(g, "newcomer", "inspect", replay=412)
    before = invitations()
    assert len(set(before.values())) == 4
    g.emit("night", "dm", "我还在值班", "27")
    g.emit("night", "dm", "我还在值班", "newcomer")
    assert invitations() == before
    g.read("newcomer", "night")
    after = invitations()
    assert "值班" in after["night"]
    assert all("救我" in line and "公屏" in line for line in after.values())
    assert all(after[a] == before[a] for a in before if a != "night")


def test_one_read_withdrawal_does_not_cancel_another_persons_promise():
    g = held()
    for actor in ("27", "night"):
        g.read("newcomer", actor)
        g.facts[actor].add("promise")
        g.emit(actor, "promise", "你发了我就关", "newcomer")
    g.read("newcomer", "public")
    g.emit("newcomer", "dm", "她说过具体门牌", "27")
    g.read("27", "newcomer")
    g.register_dm("27", g.events[-1]["id"], "false_27")
    act(g, "27", "dm", withdrawal=True)
    assert g.expected_helpers() == {"27", "night"}
    g = restore(g)
    g.read("newcomer", "27")
    assert g.expected_helpers() == {"night"}
    assert not any("withdrawal" in e for e in g.screen()["events"])
    g.depart("night")
    assert g.expected_helpers() == set()


def test_agreement_memory_survives_noise_but_not_an_unread_withdrawal():
    g = held()
    g.read("newcomer", "night")
    g.facts["night"].add("promise")
    g.emit("night", "promise", "你发了我就关", "newcomer")
    g.read("newcomer", "public")
    g.emit("newcomer", "dm", "她说过具体门牌", "night")
    g.read("night", "newcomer")
    g.register_dm("night", g.events[-1]["id"], "false_夜航")
    act(g, "night", "dm", withdrawal=True)
    for _ in range(48):
        g.emit("momo", "reply", "嗯")
    old, change = "你发了我就关", "刚才说的不算了"
    assert old in str(g.view("newcomer")["memory"])
    assert change not in str(g.view("newcomer"))
    g = restore(g)
    g.read("newcomer", "night")
    for actor in CAST:
        records = g.view(actor)["memory"]
        if actor in ("night", "newcomer"):
            assert any(old in row and change in row for row in records)
            assert len(records) <= 12
        else:
            assert old not in str(records) and change not in str(records)


def test_clock_cannot_introduce_dates_or_a_pact():
    g = held()
    for _ in range(150):
        g.advance()
    view = g.view("newcomer")
    assert view["goal"] == view["profile"] == ""
    assert not any(
        a.get("day") or a.get("pact") or "unlock" in a or a["kind"] == "enter"
        for a in view["actions"]
    )
    act(g, "newcomer", "inspect", archive=True)
    for day in (655, 412):
        act(g, "newcomer", "question", unlock=day)
        assert not any(a.get("unlock") == 0 for a in g.view("newcomer")["actions"])
    act(g, "newcomer", "question", unlock=868)
    act(g, "newcomer", "question", unlock=0)
    assert "回放列表里多了第 0 天" in str(g.perceived("newcomer"))
    assert "亲密度榜" not in str(g.perceived("newcomer"))
    assert not any(a["kind"] == "enter" for a in g.view("newcomer")["actions"])
    act(g, "newcomer", "inspect", day=True)
    assert not any(a.get("pact") for a in g.view("newcomer")["actions"])
    assert any(a["kind"] == "enter" for a in g.view("newcomer")["actions"])


def test_unread_reply_cannot_unlock_a_date():
    g = held()
    act(g, "newcomer", "question", text="关掉网页的人怎么样了？")
    g.read("newcomer", "27")
    act(g, "momo", "reply", text="第868天那个人，号不是还亮着吗？")
    assert not any(a.get("unlock") == 868 for a in g.view("newcomer")["actions"])
    g.read("newcomer", "public")
    act(g, "newcomer", "question", unlock=868)
    assert not any(a.get("unlock") == 412 for a in g.view("newcomer")["actions"])
    act(g, "newcomer", "inspect", replay=868)
    assert "跟阿柚那天一样" in str(g.perceived("newcomer"))
    assert "跟阿柚那天一样" not in str(g.perceived("27"))


def test_compare_and_report_is_private_interruptible_and_resumable():
    g = held()
    act(g, "27", "wait")
    suspended = g.view("27")["plan"]
    assert suspended["missed"] == 1
    act(g, "newcomer", "dm", "27", contact=True)
    assert g.view("27")["plan"] == suspended
    g.read("27", "newcomer")
    assert g.view("27")["plan"]["missed"] == 0
    assert not any(a.get("report") for a in g.view("27")["actions"])
    act(g, "27", "inspect", compare=True)
    interrupted = g.view("27")["plan"]
    g.player("offset", "27")
    g.player("gray", "27", "在吗", "other")
    for _ in range(25):
        g.emit("newcomer", "dm", "在吗", "27")
    act(g, "27", "reject")
    g = restore(g)
    assert g.view("27")["plan"] == interrupted
    g.read("newcomer", "public")
    act(g, "27", "dm", "newcomer", report=True)
    assert g.view("27")["plan"] == suspended
    line = "我只看见她手边那几支笔"
    assert line not in str(g.perceived("newcomer"))
    g.read("newcomer", "27")
    assert line in str(g.perceived("newcomer"))
    assert line not in str(g.perceived("cheese"))
    act(g, "27", "dm", "cheese", errand=True)
    g.read("27", "public")
    g.emit("cheese", "dm", "我也看见了", "27")
    assert not any(a.get("crosscheck") for a in g.view("27")["actions"])
    g.read("27", "cheese")
    act(g, "27", "inspect", crosscheck=True)
    assert "868" in g.view("27")["plan"]["progress"]


@pytest.mark.parametrize("actor", VIEWERS[1:])
def test_more_messages_never_purchase_trust(actor):
    g = held()
    g.read(actor, "newcomer")
    act(g, "newcomer", "inspect", archive=True)
    act(g, "newcomer", "question", unlock=412)
    act(g, "newcomer", "inspect", replay=412)
    act(g, "newcomer", "dm", actor, pact=True)

    def refuses():
        opts = g.view(actor)["actions"]
        assert not any(a["kind"] == "promise" for a in opts)
        assert any(a.get("decline") for a in opts)

    refuses()
    for _ in range(20):
        g.emit("newcomer", "dm", "在吗", actor)
    refuses()


def test_tower_checks_actual_views_before_accepting_guesses():
    g = held()
    guesses = {"destination": g.room, "digits": g.password}
    act(g, "newcomer", "inspect", ranking=True)
    unlock_trial(g)
    assert g.verify_clues(guesses) == {}
    act(g, "newcomer", "inspect", day=True)
    for day in (412, 868):
        act(g, "newcomer", "inspect", replay=day)
    assert g.verify_clues(guesses) == {"destination": g.room}
    act(g, "newcomer", "inspect", replay=655)
    assert g.verify_clues(guesses) == guesses
    assert g.verify_clues({"destination": 314, "digits": "0000"}) == {}


def test_order_menu_is_a_visible_input():
    g = awaken()
    for _ in range(8):
        assert "比心" not in str(g.view("newcomer"))
        g.advance()
    assert any("比心" in e["text"] for e in g.perceived("newcomer"))
    assert not any("比心" in e["text"] for e in g.perceived("27"))


def test_unread_warning_cannot_trigger_kick():
    g = held()
    act(g, "newcomer", "public", trial=True)
    g.read("newcomer", "27")
    act(g, "momo", "reply", warning=True)
    assert not any(a.get("offense") for a in g.view("newcomer")["actions"])
    g.read("newcomer", "public")
    act(g, "newcomer", "public", offense=True)
    assert g.node == "G4b"


def test_27_can_follow_up_after_contact_leaves():
    g = held()
    act(g, "27", "dm", "cheese", errand=True)
    g.depart("cheese")
    g.player("relogin", "cheese")
    act(g, "27", "inspect", crosscheck=True)
    assert "缺第 868 天" in g.view("27")["plan"]["progress"]
    act(g, "newcomer", "inspect", archive=True)
    act(g, "newcomer", "question", unlock=868)
    assert not any(a.get("refresh") for a in g.view("27")["actions"])
    g.read("27", "public")
    act(g, "27", "inspect", refresh=True)
    act(g, "27", "inspect", replay=868)
    assert "阿柚" in g.view("27")["plan"]["progress"]
    assert "阿柚" not in str(g.perceived("newcomer"))


@pytest.mark.parametrize(
    "actor,dates",
    [("cheese", [868]), ("27", [868]), ("night", [412]), ("xiaoman", [655, 412])],
)
@pytest.mark.parametrize("box_first", [False, True])
def test_promise_requires_both_admissions_and_personally_checked_clips(
    actor, dates, box_first
):
    g = held()
    unlock_trial(g)
    for day in sorted(set([412, *dates])):
        act(g, "newcomer", "inspect", replay=day)
    g.read(actor, "newcomer")
    act(g, "newcomer", "dm", actor, pact=True)

    def eligible():
        return any(o["kind"] == "promise" for o in g.view(actor)["actions"])

    def ask():
        for key in ("inside", "old_pen"):
            act(g, "newcomer", "question", proof=key)
            act(g, "momo", "reply")
            assert not eligible()
        act(g, actor, "inspect", window="box")

    def watch():
        for day in dates:
            g.read(actor, "newcomer")
            act(g, "newcomer", "dm", actor, clip=day)
            assert not eligible()
            act(g, actor, "inspect", verify=day)
            assert not any(o.get("verify") == day for o in g.view(actor)["actions"])

    assert not eligible()
    if box_first:
        ask()
        assert not eligible()
        watch()
    else:
        watch()
        assert not eligible()
        ask()
    g = restore(g)
    assert eligible()
    assert len(g.view(actor)["evidence"]) == len(dates) + 2
    g.read("newcomer", "public")
    act(g, actor, "promise")
    assert g.view(actor)["agreements"]
    assert actor not in g.expected_helpers()
    act(g, "newcomer", "inspect", window=actor)
    assert actor in g.expected_helpers()


def test_quoting_a_reply_or_a_clip_does_not_create_evidence():
    g = held()
    g.read("27", "newcomer")
    for line in (
        "门是有的，你找不到",
        "不是我的，早就写不出水了",
        "你看第 868 天最后那一段。",
    ):
        g.emit("newcomer", "dm", line, "27")
    assert not g.view("27")["evidence"]
    assert not any(a.get("verify") for a in g.view("27")["actions"])


@pytest.mark.parametrize("actor", VIEWERS[1:])
def test_residents_can_check_public_admission_and_ask_other_fact(actor):
    g = held()
    g.emit("newcomer", "public", "那支旧笔是你的吗？")
    act(g, "momo", "reply")
    assert g.view(actor)["evidence"] == ["笔不是我的"]
    act(g, actor, "question", proof="inside")
    act(g, "momo", "reply")
    assert len(g.view(actor)["evidence"]) == 2
    assert not any(a["kind"] == "promise" for a in g.view(actor)["actions"])


def test_second_invitation_requires_read_refusal_and_new_evidence():
    g = held()
    unlock_trial(g)
    for day in (412, 868):
        act(g, "newcomer", "inspect", replay=day)
    for key in ("old_pen", "inside"):
        act(g, "newcomer", "question", proof=key)
        act(g, "momo", "reply")
    g.read("27", "box")
    g.read("27", "newcomer")
    act(g, "newcomer", "dm", "27", pact=True)
    act(g, "27", "dm", "newcomer", decline=True)

    def retry():
        return any(
            a.get("pact") and a["target"] == "27" for a in g.view("newcomer")["actions"]
        )

    for _ in range(5):
        g.emit("27", "dm", "在吗", "newcomer")
    assert not retry()
    act(g, "newcomer", "dm", "27", clip=868)
    assert retry()
    act(g, "27", "inspect", verify=868)
    assert not any(a["kind"] == "promise" for a in g.view("27")["actions"])
    act(g, "newcomer", "dm", "27", pact=True)
    assert not retry()
    assert not any(a["kind"] == "promise" for a in g.view("27")["actions"])
    act(g, "27", "inspect", window="newcomer")
    act(g, "27", "promise")


def test_registry_uses_alternative_868_chat_and_defers_to_the_registered_bind():
    g = held()
    unlock_trial(g)
    for day in (412, 868):
        act(g, "newcomer", "inspect", replay=day)
    for key in ("old_pen", "inside"):
        act(g, "newcomer", "question", proof=key)
        act(g, "momo", "reply")
    g.read("27", "box")
    g.read("27", "newcomer")
    act(g, "newcomer", "dm", "27", clip=868)
    act(g, "27", "inspect", segment="868:chat")
    result = g.cooperation("27")
    assert result.points == 60 and result.bind and result.exit
    assert "habit_27" in result.credits and "last_27" not in result.credits
    assert not any(o["kind"] == "promise" for o in g.view("27")["actions"])
    act(g, "newcomer", "dm", "27", pact=True)
    g.read("27", "newcomer")
    assert [o["kind"] for o in g.view("27")["actions"]] == ["promise"]
    g.schedule("27", dict(index=0, text="我拒绝"))
    assert not g.expected_helpers() and "promise" not in g.facts["27"]
    g = restore(g)
    while g.writing:
        g.advance()
    assert g.expected_helpers() == {"27"}
    g.player("offset", "27")
    g.player("gray", "27", "别关网页", "protect")
    act(g, "27", "edit")
    assert "promise" in g.facts["27"]
    g.emit("newcomer", "dm", "她还把门牌说出来了", "27")
    ref = len(g.events)
    g.register_dm("27", ref, "false_27")
    g.register_dm("27", ref, "false_27")
    assert g.cooperation("27").points == 40
    assert not g.cooperation("27").bind
    assert "promise" not in g.facts["27"]
    assert g.view("27")["actions"][0]["withdrawal"]
    act(g, "27", "dm", withdrawal=True)
    assert not g.expected_helpers()


def test_registered_scores_distinguish_a_shaky_offer_from_actual_help():
    g = held()
    unlock_trial(g)
    for day in (412, 868):
        act(g, "newcomer", "inspect", replay=day)
    for key in ("old_pen", "inside"):
        act(g, "newcomer", "question", proof=key)
        act(g, "momo", "reply")
    g.read("cheese", "box")
    g.read("cheese", "newcomer")
    act(g, "newcomer", "dm", "cheese", clip=868)
    act(g, "cheese", "inspect", verify=868)
    act(g, "newcomer", "dm", "cheese", pact=True)
    g.read("cheese", "newcomer")
    act(g, "cheese", "promise")
    result = g.cooperation("cheese")
    assert result.points == 70 and result.tier == "shaky"
    assert result.bind and not result.exit
    # Two independent deductions plus a forwarded original, never a loose quote.
    for kind, line in (
        ("reason", "他一直在线，但没回过消息。"),
        ("reason", "回放里她喝水时，写字声也没停。"),
    ):
        g.emit("newcomer", "dm", line, "cheese")
        g.register_dm("cheese", len(g.events), kind + "_芝士焗饭")
    assert g.cooperation("cheese").points == 90
    with pytest.raises(ValueError):
        g.register_dm("cheese", len(g.events), "clever_芝士焗饭")

    def free(kind, text):
        i = next(
            i
            for i, a in enumerate(g.view("newcomer")["actions"])
            if a["kind"] == kind
            and not a.get("fixed")
            and (kind != "dm" or a["target"] == "cheese")
        )
        return dict(index=i, text=text)

    g.commit("newcomer", free("question", "你是笔仙吧？"))
    g.box_intents[str(g.questions[0])] = "found_out"
    act(g, "momo", "reply")
    quote = g.records("newcomer")["box"][-1]["id"]
    g.commit("newcomer", dict(free("dm", "你看她怎么回答的"), quotes=[quote]))
    g.resolve_dm("cheese", len(g.events), False, "none")
    g = restore(g)
    result = g.cooperation("cheese")
    assert result.points == 100 and result.tier == "firm" and result.exit
    g.read("cheese", "public")
    act(g, "newcomer", "inspect", day=True)
    act(g, "newcomer", "public", signal=True)
    act(g, "newcomer", "enter")
    assert g.queue == ["cheese"]


def test_no_direct_award_from_unread_wrong_person_or_unverified_message():
    g = held()
    g.emit("newcomer", "dm", "我听见了", "27")
    ref = len(g.events)
    with pytest.raises(ValueError):
        g.register_dm("27", ref, "reason_27")
    g.read("27", "newcomer")
    for name in ("reason_小满", "old_pen_27", "last_27", "exit_27"):
        with pytest.raises(ValueError):
            g.register_dm("27", ref, name)
    assert g.cooperation("27").points == 0
