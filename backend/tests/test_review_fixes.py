"""Regression tests for problems found in an outside review."""

import pytest


def test_pm_and_ba_can_delete_an_epic_but_qa_cannot(clients, project):
    base = f"/api/projects/{project}"
    for who in ("pm", "ba"):
        epic = clients["ba"].post(f"{base}/epics", json={"title": f"E {who}"}).json()
        assert clients[who].delete(f"{base}/epics/{epic['id']}").status_code == 204
    epic = clients["ba"].post(f"{base}/epics", json={"title": "Keep"}).json()
    assert clients["qa"].delete(f"{base}/epics/{epic['id']}").status_code == 403


@pytest.mark.parametrize(
    "content,name",
    [
        (b"<svg xmlns='http://www.w3.org/2000/svg'><script>alert(1)</script></svg>", "x.svg"),
        (b"<!DOCTYPE html><html><body>hi</body></html>", "x.html"),
        (b"  \n<?xml version='1.0'?><a/>", "x.xml"),
        (b"just text then <script>alert(1)</script>", "x.txt"),
        (b"\xef\xbb\xbf<html></html>", "bom.html"),
    ],
)
def test_markup_is_refused_even_without_null_bytes(clients, project, content, name):
    base = f"/api/projects/{project}"
    case = clients["qa"].post(f"{base}/test-cases", json={"title": "T"}).json()
    run = clients["qa"].post(f"{base}/test-runs", json={"name": "R"}).json()
    url = f"{base}/test-runs/{run['id']}/executions/{case['id']}/attachments"
    r = clients["qa"].post(url, files={"file": (name, content, "text/plain")})
    assert r.status_code == 415


def test_plain_text_is_still_accepted(clients, project):
    base = f"/api/projects/{project}"
    case = clients["qa"].post(f"{base}/test-cases", json={"title": "T"}).json()
    run = clients["qa"].post(f"{base}/test-runs", json={"name": "R"}).json()
    url = f"{base}/test-runs/{run['id']}/executions/{case['id']}/attachments"
    r = clients["qa"].post(url, files={"file": ("log.txt", b"line 1\nline 2 a < b\n", "text/plain")})
    assert r.status_code == 201 and r.json()["content_type"] == "text/plain"


def _verified_requirement(clients, base, steps):
    req = clients["ba"].post(f"{base}/requirements", json={"title": "Login works"}).json()
    case = (
        clients["qa"]
        .post(
            f"{base}/test-cases",
            json={"title": "Login", "requirement_ids": [req["id"]], "steps": steps},
        )
        .json()
    )
    run = clients["qa"].post(f"{base}/test-runs", json={"name": "R1"}).json()
    full = clients["qa"].get(f"{base}/test-cases").json()[0]
    results = [{"step_id": s["id"], "status": "passed"} for s in full["steps"]]
    r = clients["qa"].put(f"{base}/test-runs/{run['id']}/executions/{case['id']}", json={"step_results": results})
    assert r.status_code == 200, r.text
    return req, case


def _status(clients, base, req_id):
    return next(r for r in clients["pm"].get(f"{base}/requirements").json() if r["id"] == req_id)["status"]


def test_editing_the_steps_resets_the_result_and_the_requirement(clients, project):
    base = f"/api/projects/{project}"
    steps = [{"action": "Open page", "expected": "Form shows"}]
    req, case = _verified_requirement(clients, base, steps)
    assert _status(clients, base, req["id"]) == "verified"
    body = {"title": "Login", "requirement_ids": [req["id"]], "steps": [*steps, {"action": "Submit", "expected": "In"}]}
    assert clients["qa"].put(f"{base}/test-cases/{case['id']}", json=body).status_code == 200
    assert _status(clients, base, req["id"]) == "waiting_for_tests"


def test_editing_only_the_title_keeps_the_result(clients, project):
    base = f"/api/projects/{project}"
    steps = [{"action": "Open page", "expected": "Form shows"}]
    req, case = _verified_requirement(clients, base, steps)
    body = {"title": "Login renamed", "requirement_ids": [req["id"]], "steps": steps}
    assert clients["qa"].put(f"{base}/test-cases/{case['id']}", json=body).status_code == 200
    assert _status(clients, base, req["id"]) == "verified"
