"""The LLM pick, tested with a stand-in client. Nothing here calls the API."""

import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from engine.build_library import load_products
from engine.llm_pick import MAX_CALLS, pick_with_llm, write_prompt
from engine.plan import PlanError, find_options, load_library
from webapp.api import app


class FakeClient:
    """Gives the prepared answers in turn and remembers what it was asked."""

    def __init__(self, *answers, stop_reason="end_turn"):
        self.answers, self.stop_reason, self.calls = list(answers), stop_reason, []
        self.messages = SimpleNamespace(create=self.create)

    def create(self, **request):
        self.calls.append({**request, "messages": list(request["messages"])})
        return SimpleNamespace(
            content=[SimpleNamespace(type="text", text=self.answers.pop(0))],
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
    return {t: [r["id"] for r in options[t][:5]] for t in options} | {"reason": "Varied."}


def test_a_good_answer_is_used_as_is(options, products, good):
    client = FakeClient(json.dumps(good))
    picks, reason = pick_with_llm(options, products, client=client)
    assert [r["id"] for r in picks["meat"]] == good["meat"]
    assert reason == "Varied."
    assert len(client.calls) == 1


def broken(good, kind):
    meat, veggie = good["meat"], good["veggie"]
    return {
        "invented": {**good, "meat": [999999, *meat[1:]]},
        "wrong track": {**good, "veggie": [meat[0], *veggie[1:]]},
        "repeated": {**good, "meat": [meat[0], *meat[:4]]},
        "too few": {**good, "meat": meat[:4]},
    }[kind]


@pytest.mark.parametrize(
    ("kind", "feedback"),
    [
        ("invented", "999999"),
        ("wrong track", "not recipes on the veggie list"),
        ("repeated", "more than once"),
        ("too few", "4 dishes instead of 5"),
    ],
)
def test_a_bad_pick_is_sent_back_with_the_reason(options, products, good, kind, feedback):
    client = FakeClient(json.dumps(broken(good, kind)), json.dumps(good))
    picks, _ = pick_with_llm(options, products, client=client)
    assert [r["id"] for r in picks["veggie"]] == good["veggie"]
    assert feedback in client.calls[1]["messages"][-1]["content"]


def test_malformed_json_is_retried(options, products, good):
    client = FakeClient('{"meat": [1, 2', json.dumps(good))
    assert pick_with_llm(options, products, client=client)[1] == "Varied."


def test_it_gives_up_with_an_explanation(options, products):
    client = FakeClient(*["nonsense"] * MAX_CALLS)
    with pytest.raises(PlanError, match="not valid JSON"):
        pick_with_llm(options, products, client=client)
    assert len(client.calls) == MAX_CALLS


def test_a_refusal_is_explained(options, products):
    with pytest.raises(PlanError, match="declined"):
        pick_with_llm(options, products, client=FakeClient("", stop_reason="refusal"))


def test_a_cut_off_answer_is_not_paid_for_twice(options, products):
    client = FakeClient('{"meat": [', "unused", stop_reason="max_tokens")
    with pytest.raises(PlanError, match="ran out of room"):
        pick_with_llm(options, products, client=client)
    assert len(client.calls) == 1


def test_the_prompt_has_every_option_and_the_wishes(options, products):
    prompt = write_prompt(options, products, "No pork, please")
    assert all(f"{r['id']} | " in prompt for track in options.values() for r in track)
    assert "No pork, please" in prompt


def test_a_missing_key_is_explained(monkeypatch, options, products):
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    with pytest.raises(PlanError, match="no Anthropic API key"):
        pick_with_llm(options, products)


@pytest.mark.parametrize("body", [None, {}, {"use_llm": False}, {"wishes": "No pork"}])
def test_the_api_calls_the_llm_only_when_asked(monkeypatch, body):
    def no_client(**_):
        raise AssertionError("tried to call the LLM")

    monkeypatch.setattr("engine.llm_pick.anthropic.Anthropic", no_client)
    plan = TestClient(app).post("/plan", json=body).json()
    assert plan["source"] == "random"
    assert bool(plan["note"]) == bool(body and body.get("wishes"))


def test_the_api_passes_the_wishes_to_the_llm(monkeypatch, good):
    client = FakeClient(json.dumps(good))
    monkeypatch.setattr("engine.llm_pick.anthropic.Anthropic", lambda **_: client)
    plan = TestClient(app).post("/plan", json={"use_llm": True, "wishes": "No pork"}).json()
    assert (plan["source"], plan["note"]) == ("llm", "Varied.")
    assert [d["meat"]["recipe_id"] for d in plan["days"]] == good["meat"]
    assert "No pork" in client.calls[0]["messages"][0]["content"]
