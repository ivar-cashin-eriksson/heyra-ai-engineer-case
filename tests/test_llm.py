"""The Claude calls, tested with a stand-in client. Nothing here calls the API."""

import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from engine import llm_review, llm_wishes
from engine.build_library import load_products
from engine.llm_pick import MAX_TRIES, pick_with_llm, write_prompt
from engine.llm_review import review_week
from engine.llm_wishes import find_conflicts
from engine.plan import DAYS, PlanError, find_options, load_library, make_dish, make_plan
from webapp.api import app


class FakeClient:
    """Gives each kind of call its prepared answers in turn and remembers what it was asked."""

    def __init__(self, stop_reason="end_turn", **answers):
        no_conflicts = {"wishes": ['{"contradictions": []}']}
        self.answers = {kind: list(texts) for kind, texts in (no_conflicts | answers).items()}
        self.stop_reason = stop_reason
        self.calls = {"wishes": [], "meat": [], "veggie": [], "review": []}
        self.messages = SimpleNamespace(create=self.create)

    def create(self, **request):
        prompt = request["messages"][0]["content"]
        if request["system"] == llm_review.SYSTEM:
            kind = "review"
        elif request["system"] == llm_wishes.SYSTEM:
            kind = "wishes"
        else:
            kind = "meat" if "the meat track" in prompt else "veggie"
        self.calls[kind].append({**request, "messages": list(request["messages"])})
        return SimpleNamespace(
            content=[SimpleNamespace(type="text", text=self.answers[kind].pop(0))],
            stop_reason=self.stop_reason,
            usage=SimpleNamespace(input_tokens=0, output_tokens=0),
        )


@pytest.fixture(scope="module")
def products():
    return load_products()


@pytest.fixture(scope="module")
def options(products):
    return find_options(load_library(), products)


@pytest.fixture
def good(options):
    """A valid answer for each track."""
    return {t: dict(zip(DAYS, [r["id"] for r in options[t]])) for t in options}


@pytest.fixture
def plan(options, products):
    return make_plan({t: options[t][:5] for t in options}, products, source="llm")


def answers(good, **changes):
    return {t: [json.dumps(good[t])] for t in good} | changes


def test_a_good_answer_is_used_day_by_day(options, products, good):
    # Answered from Friday to Monday: the day names decide, not the order.
    backwards = json.dumps(dict(reversed(good["meat"].items())))
    client = FakeClient(**answers(good, meat=[backwards]))
    picks = pick_with_llm(options, products, client=client)
    assert [r["id"] for r in picks["meat"]] == [good["meat"][day] for day in DAYS]
    assert [r["id"] for r in picks["veggie"]] == [good["veggie"][day] for day in DAYS]
    assert len(client.calls["meat"]) == len(client.calls["veggie"]) == 1


def broken(good, kind):
    meat, veggie = good["meat"], good["veggie"]
    return {
        "invented": {**meat, "Monday": 999999},
        "wrong track": {**meat, "Monday": veggie["Monday"]},
        "repeated": {**meat, "Monday": meat["Friday"]},
        "day missing": {day: meat[day] for day in DAYS[1:]},
    }[kind]


@pytest.mark.parametrize(
    ("kind", "feedback"),
    [
        ("invented", "999999"),
        ("wrong track", "not on the list"),
        ("repeated", "more than once"),
        ("day missing", "Monday has no dish"),
    ],
)
def test_a_bad_pick_is_sent_back_with_the_reason(options, products, good, kind, feedback):
    client = FakeClient(**answers(good, meat=[json.dumps(broken(good, kind)), json.dumps(good["meat"])]))
    picks = pick_with_llm(options, products, client=client)
    assert picks["meat"][0]["id"] == good["meat"]["Monday"]
    assert feedback in client.calls["meat"][1]["messages"][-1]["content"]
    assert len(client.calls["veggie"]) == 1


def test_malformed_json_is_retried(options, products, good):
    client = FakeClient(**answers(good, veggie=['{"Monday": 1', json.dumps(good["veggie"])]))
    assert pick_with_llm(options, products, client=client)["veggie"][0]["id"] == good["veggie"]["Monday"]


def test_it_gives_up_with_an_explanation(options, products, good):
    client = FakeClient(**answers(good, meat=["nonsense"] * MAX_TRIES))
    with pytest.raises(PlanError, match="usable meat week.*not valid JSON"):
        pick_with_llm(options, products, client=client)
    assert len(client.calls["meat"]) == MAX_TRIES


@pytest.mark.parametrize(
    ("stop_reason", "message"), [("refusal", "declined"), ("max_tokens", "ran out of room")]
)
def test_a_stopped_answer_is_explained_and_not_paid_for_twice(options, products, stop_reason, message):
    client = FakeClient(stop_reason, meat=["{", "unused"], veggie=["{", "unused"])
    with pytest.raises(PlanError, match=message):
        pick_with_llm(options, products, client=client)
    assert len(client.calls["meat"]) == 1


def test_each_track_only_sees_its_own_recipes(options, products):
    prompt = write_prompt("veggie", options["veggie"], products, "Nothing spicy")
    assert "Nothing spicy" in prompt
    assert all(f"id {r['id']}:" in prompt for r in options["veggie"])
    assert not any(f"id {r['id']}:" in prompt for r in options["meat"])


def test_the_prompt_shows_the_description_and_every_ingredient(options, products):
    bourguignon = next(r for r in options["meat"] if r["name"] == "Beef Bourguignon")
    prompt = write_prompt("meat", [bourguignon], products, "")
    dish = make_dish(bourguignon, products)
    assert dish.description in prompt
    assert all(i.product_name in prompt for i in dish.ingredients)
    assert "Bacon" in prompt  # the first real run missed it: only the main products were shown


REVIEW = {
    "wishes": [
        {"wish": "No pork", "problems": [{"day": "Thursday", "track": "meat", "explanation": "Has bacon."}], "cannot_confirm": ""},
        {"wish": "Halal", "problems": [], "cannot_confirm": "Check that the meat is halal."},
        {"wish": "Fish on Friday", "problems": [], "cannot_confirm": ""},
    ]
}



def reviewed(*broken):
    """A review where 'No pork' and 'Fish on Friday' are met, except the broken ones."""
    problem = {"day": "Friday", "track": "meat", "explanation": "Wrong dish."}
    return json.dumps(
        {
            "wishes": [
                {"wish": w, "problems": [problem] * (w in broken), "cannot_confirm": ""}
                for w in ("No pork", "Fish on Friday")
            ]
        }
    )


def test_the_review_sees_every_ingredient_and_returns_the_problems(plan):
    client = FakeClient(review=[json.dumps(REVIEW)])
    checks = review_week(plan, "No pork, fish on Friday", client)
    assert [c.status for c in checks] == ["not met", "can't confirm", "met"]
    prompt = client.calls["review"][0]["messages"][0]["content"]
    assert "No pork, fish on Friday" in prompt
    for day in plan.days:
        for dish in (day.meat, day.veggie):
            assert f"{day.day}, {dish.track}: {dish.name}" in prompt
            assert all(i.product_name in prompt for i in dish.ingredients)


def test_a_missing_key_is_explained(monkeypatch, options, products):
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    with pytest.raises(PlanError, match="no Anthropic API key"):
        pick_with_llm(options, products)


@pytest.mark.parametrize("body", [None, {}, {"use_llm": False}, {"wishes": "No pork"}])
def test_the_api_calls_the_llm_only_when_asked(monkeypatch, body):
    def no_client(**_):
        raise AssertionError("tried to call the LLM")

    monkeypatch.setattr("engine.llm.anthropic.Anthropic", no_client)
    plan = TestClient(app).post("/plan", json=body).json()
    assert plan["source"] == "random"
    assert plan["wish_checks"] is None
    assert bool(plan["note"]) == bool(body and body.get("wishes"))


def post_plan(monkeypatch, client, wishes):
    monkeypatch.setattr("engine.llm.anthropic.Anthropic", lambda **_: client)
    response = TestClient(app).post("/plan", json={"use_llm": True, "wishes": wishes})
    assert response.status_code == 200
    return response.json()


def test_the_api_returns_the_week_with_its_wishes_checked(monkeypatch, good):
    client = FakeClient(**answers(good, review=[reviewed()]))
    plan = post_plan(monkeypatch, client, "No pork")
    assert plan["source"] == "llm"
    assert [d["meat"]["recipe_id"] for d in plan["days"]] == list(good["meat"].values())
    assert plan["wish_checks"] == json.loads(reviewed())["wishes"]
    assert plan["note"] is None
    assert all(len(calls) == 1 for calls in client.calls.values())
    assert all("No pork" in calls[0]["messages"][0]["content"] for calls in client.calls.values())


def test_no_wishes_means_no_paid_check(monkeypatch, good):
    client = FakeClient(**answers(good))
    plan = post_plan(monkeypatch, client, "  ")
    assert plan["wish_checks"] is None
    assert client.calls["review"] == client.calls["wishes"] == []


@pytest.mark.parametrize("answer", ["nonsense", '{"wishes": []}', '{"wishes": [{"wish": "x"}]}'])
def test_a_failed_check_keeps_the_week_and_says_so(monkeypatch, good, answer):
    plan = post_plan(monkeypatch, FakeClient(**answers(good, review=[answer])), "No pork")
    assert len(plan["days"]) == 5
    assert plan["wish_checks"] is None
    assert "not checked against your wishes" in plan["note"]


CONFLICT = {"wishes": ["Muslim friendly", "Pork on Monday"], "question": "Which one matters more?"}


def test_contradicting_wishes_stop_before_the_expensive_calls(monkeypatch, good):
    client = FakeClient(**answers(good, wishes=[json.dumps({"contradictions": [CONFLICT]})]))
    monkeypatch.setattr("engine.llm.anthropic.Anthropic", lambda **_: client)
    response = TestClient(app).post("/plan", json={"use_llm": True, "wishes": "Muslim friendly, pork on Monday"})
    assert response.status_code == 409
    assert response.json()["detail"] == [CONFLICT]
    assert client.calls["meat"] == client.calls["veggie"] == client.calls["review"] == []


def test_the_canteen_can_plan_anyway(monkeypatch, good):
    client = FakeClient(**answers(good, review=[reviewed()]))
    monkeypatch.setattr("engine.llm.anthropic.Anthropic", lambda **_: client)
    body = {"use_llm": True, "wishes": "Muslim friendly, pork on Monday", "plan_anyway": True}
    response = TestClient(app).post("/plan", json=body)
    assert response.status_code == 200
    assert response.json()["source"] == "llm"
    assert client.calls["wishes"] == []


def test_an_unreadable_answer_about_contradictions_does_not_stop_the_week():
    assert find_conflicts("No pork", FakeClient(wishes=["nonsense"])) == []


@pytest.fixture
def better(good, options):
    """The good meat week with another dish on Friday."""
    return {**good["meat"], "Friday": options["meat"][5]["id"]}


def test_a_broken_wish_gets_a_second_try_on_that_track_only(monkeypatch, good, better):
    client = FakeClient(
        **answers(
            good,
            meat=[json.dumps(good["meat"]), json.dumps(better)],
            review=[reviewed("Fish on Friday"), reviewed()],
        )
    )
    plan = post_plan(monkeypatch, client, "No pork, fish on Friday")
    assert [d["meat"]["recipe_id"] for d in plan["days"]] == list(better.values())
    assert [d["veggie"]["recipe_id"] for d in plan["days"]] == list(good["veggie"].values())
    assert "first week broke: Fish on Friday" in plan["note"]
    assert not any(check["problems"] for check in plan["wish_checks"])
    assert len(client.calls["veggie"]) == 1
    second_prompt = client.calls["meat"][1]["messages"][0]["content"]
    assert "Friday: Wrong dish." in second_prompt
    assert f"Friday: id {good['meat']['Friday']}" in second_prompt


@pytest.mark.parametrize("second", [("Fish on Friday",), ("No pork",), ("No pork", "Fish on Friday")])
def test_a_second_week_that_is_no_better_is_not_used(monkeypatch, good, better, second):
    client = FakeClient(
        **answers(
            good,
            meat=[json.dumps(good["meat"]), json.dumps(better)],
            review=[reviewed("Fish on Friday"), reviewed(*second)],
        )
    )
    plan = post_plan(monkeypatch, client, "No pork, fish on Friday")
    assert [d["meat"]["recipe_id"] for d in plan["days"]] == list(good["meat"].values())
    assert plan["wish_checks"] == json.loads(reviewed("Fish on Friday"))["wishes"]
    assert "no better" in plan["note"]
    assert len(client.calls["review"]) == 2  # and never a third try


@pytest.mark.parametrize("failing", ["meat", "review"])
def test_a_failed_second_try_keeps_the_first_week(monkeypatch, good, better, failing):
    replies = {
        "meat": [json.dumps(good["meat"]), json.dumps(better)],
        "review": [reviewed("Fish on Friday"), reviewed()],
    }
    replies[failing][1:] = ["nonsense"] * MAX_TRIES
    plan = post_plan(monkeypatch, FakeClient(**answers(good, **replies)), "Fish on Friday")
    assert [d["meat"]["recipe_id"] for d in plan["days"]] == list(good["meat"].values())
    assert plan["wish_checks"] == json.loads(reviewed("Fish on Friday"))["wishes"]
    assert "second try failed" in plan["note"]
