"""QA regression: an identical answer text for a *different* question must not be replayed as the old result."""

from __future__ import annotations

from tests.test_e2e_four_stages import client, data  # noqa: F401  (fixture re-use: real routes + temp SQLite)

SAME = "I am not sure about this one, I would need to look it up before answering properly."


async def _start(client):
    return data(await client.post("/api/interview/start", json={
        "candidate_name": "Idem Tester", "role": "Backend Developer", "topic": "Backend Development", "difficulty": "Easy"}))


async def test_same_text_for_next_question_is_evaluated_as_a_new_answer(client):
    start = await _start(client)
    iid = start["interview_id"]
    first = data(await client.post("/api/interview/answer", json={"interview_id": iid, "answer": SAME}))
    second = data(await client.post("/api/interview/answer", json={"interview_id": iid, "answer": SAME}))
    history = data(await client.get(f"/api/interview/{iid}/history"))
    answered = [m for m in history["messages"] if m["answer"]]
    assert len(answered) == 2, "the second identical answer was swallowed as a replay"
    assert second["next_question"] != first["next_question"] or second["next_question"] != start["question"]


async def test_client_key_still_replays_a_retry_without_double_scoring(client):
    start = await _start(client)
    iid = start["interview_id"]
    body = {"interview_id": iid, "answer": SAME, "idempotency_key": "retry-key-0001"}
    one = data(await client.post("/api/interview/answer", json=body))
    two = data(await client.post("/api/interview/answer", json=body))
    history = data(await client.get(f"/api/interview/{iid}/history"))
    assert len([m for m in history["messages"] if m["answer"]]) == 1
    assert two["next_question"] == one["next_question"] and two["score"] == one["score"]
