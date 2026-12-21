"""Role and membership rules: one test per rule in the permission matrix."""

import pytest


def test_only_pm_creates_projects(clients):
    body = {"name": "X"}
    assert clients["pm"].post("/api/projects", json=body).status_code == 201
    assert clients["ba"].post("/api/projects", json=body).status_code == 403
    assert clients["qa"].post("/api/projects", json=body).status_code == 403


def test_only_pm_manages_users(clients):
    new = {
        "email": "n@example.com",
        "name": "N",
        "password": "Longpass-123",
        "role": "qa",
    }
    assert clients["ba"].post("/api/users", json=new).status_code == 403
    assert clients["qa"].get("/api/users").status_code == 403
    assert clients["pm"].post("/api/users", json=new).status_code == 201
    assert clients["pm"].post("/api/users", json=new).status_code == 409  # duplicate email


def test_pm_cannot_lock_themselves_out(clients, users):
    me = users["pm"].id
    assert clients["pm"].patch(f"/api/users/{me}", json={"is_active": False}).status_code == 400
    assert clients["pm"].patch(f"/api/users/{me}", json={"role": "ba"}).status_code == 400


def test_non_member_cannot_see_project_at_all(clients, project):
    out = clients["outsider"]
    assert out.get("/api/projects").json() == []
    for path in (
        "",
        "/requirements",
        "/epics",
        "/sprints",
        "/tasks",
        "/test-cases",
        "/test-runs",
        "/report",
    ):
        assert out.get(f"/api/projects/{project}{path}").status_code == 403, path


def test_members_see_project_in_list(clients, project):
    assert [p["id"] for p in clients["ba"].get("/api/projects").json()] == [project]


def test_requirement_writes_are_ba_only_and_epics_pm_or_ba(clients, project):
    base = f"/api/projects/{project}"
    assert clients["qa"].post(f"{base}/epics", json={"title": "E"}).status_code == 403
    assert clients["pm"].post(f"{base}/epics", json={"title": "E by PM", "priority": "high"}).status_code == 201
    epic = clients["ba"].post(f"{base}/epics", json={"title": "E"})
    assert epic.status_code == 201
    req = {"title": "R", "epic_id": epic.json()["id"]}
    assert clients["pm"].post(f"{base}/requirements", json=req).status_code == 403
    assert clients["qa"].post(f"{base}/requirements", json=req).status_code == 403
    assert clients["ba"].post(f"{base}/requirements", json=req).status_code == 201


def test_sprint_and_task_writes_are_pm_only(clients, project):
    base = f"/api/projects/{project}"
    assert clients["ba"].post(f"{base}/sprints", json={"name": "S1"}).status_code == 403
    assert clients["qa"].post(f"{base}/sprints", json={"name": "S1"}).status_code == 403
    assert clients["pm"].post(f"{base}/sprints", json={"name": "S1"}).status_code == 201
    assert clients["ba"].post(f"{base}/tasks", json={"title": "T"}).status_code == 403
    assert clients["pm"].post(f"{base}/tasks", json={"title": "T"}).status_code == 201


def test_test_case_and_execution_writes_are_qa_only(clients, project):
    base = f"/api/projects/{project}"
    assert clients["pm"].post(f"{base}/test-cases", json={"title": "C"}).status_code == 403
    assert clients["ba"].post(f"{base}/test-cases", json={"title": "C"}).status_code == 403
    case = clients["qa"].post(f"{base}/test-cases", json={"title": "C"}).json()
    assert clients["pm"].post(f"{base}/test-runs", json={"name": "R"}).status_code == 403
    run = clients["qa"].post(f"{base}/test-runs", json={"name": "R"}).json()
    url = f"{base}/test-runs/{run['id']}/executions/{case['id']}"
    for who in ("pm", "ba"):
        assert clients[who].put(url, json={"status": "passed"}).status_code == 403
    assert clients["qa"].put(url, json={"status": "passed"}).status_code == 200


def test_assignee_can_move_own_task_but_not_edit_it(clients, project, users):
    base = f"/api/projects/{project}"
    task = clients["pm"].post(f"{base}/tasks", json={"title": "T", "assignee_id": users["qa"].id}).json()
    url = f"{base}/tasks/{task['id']}"
    assert clients["qa"].patch(url, json={"status": "in_progress"}).status_code == 200
    assert clients["qa"].patch(url, json={"title": "renamed"}).status_code == 403
    assert clients["ba"].patch(url, json={"status": "done"}).status_code == 403


def test_data_cannot_cross_projects(clients, project):
    other = clients["pm"].post("/api/projects", json={"name": "Beta"}).json()["id"]
    epic = clients["ba"].post(f"/api/projects/{project}/epics", json={"title": "E"}).json()
    # BA is not a member of Beta; PM may see it but the epic belongs elsewhere
    assert clients["pm"].put(f"/api/projects/{other}/epics/{epic['id']}", json={"title": "x"}).status_code in (403, 404)
    req = clients["ba"].post(f"/api/projects/{project}/requirements", json={"title": "R"}).json()
    assert clients["pm"].get(f"/api/projects/{other}/requirements/{req['id']}").status_code == 404


@pytest.mark.parametrize("path", ["/api/users", "/api/users/directory"])
def test_user_listing_access(clients, path):
    assert clients["pm"].get(path).status_code == 200
    expected = 403 if path == "/api/users" else 200
    assert clients["qa"].get(path).status_code == expected
