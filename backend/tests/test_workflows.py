"""End-to-end business workflows through the HTTP API and the real PostgreSQL database."""


def _setup_requirement_with_test(clients, project, n_reqs=1):
    base = f"/api/projects/{project}"
    epic = clients["ba"].post(f"{base}/epics", json={"title": "Auth"}).json()
    reqs = [
        clients["ba"]
        .post(
            f"{base}/requirements",
            json={"title": f"R{i}", "epic_id": epic["id"], "priority": "high"},
        )
        .json()
        for i in range(n_reqs)
    ]
    return base, epic, reqs


def test_requirement_status_is_derived_from_test_results(clients, project):
    base, _, (req,) = _setup_requirement_with_test(clients, project)
    assert req["status"] == "waiting_for_tests"  # no tests yet

    case = (
        clients["qa"]
        .post(
            f"{base}/test-cases",
            json={
                "title": "Login",
                "steps": [{"action": "Open", "expected": "Form"}],
                "requirement_ids": [req["id"]],
            },
        )
        .json()
    )
    assert clients["ba"].get(f"{base}/requirements/{req['id']}").json()["status"] == "waiting_for_tests"

    run = clients["qa"].post(f"{base}/test-runs", json={"name": "R1"}).json()
    exe = f"{base}/test-runs/{run['id']}/executions/{case['id']}"
    step_id = case["steps"][0]["id"]
    clients["qa"].put(
        exe,
        json={"step_results": [{"step_id": step_id, "status": "failed"}], "actual_result": "500 error"},
    )
    assert clients["ba"].get(f"{base}/requirements/{req['id']}").json()["status"] == "failed"

    run2 = clients["qa"].post(f"{base}/test-runs", json={"name": "R2"}).json()
    clients["qa"].put(
        f"{base}/test-runs/{run2['id']}/executions/{case['id']}",
        json={"step_results": [{"step_id": step_id, "status": "passed"}]},
    )
    assert clients["ba"].get(f"{base}/requirements/{req['id']}").json()["status"] == "verified"

    history = clients["qa"].get(f"{base}/test-cases/{case['id']}/history").json()
    assert [h["status"] for h in history] == [
        "passed",
        "failed",
    ]  # newest first, nothing overwritten


def test_requirement_with_one_failing_of_two_tests_is_failed(clients, project):
    base, _, (req,) = _setup_requirement_with_test(clients, project)
    cases = [
        clients["qa"]
        .post(
            f"{base}/test-cases",
            json={"title": f"C{i}", "requirement_ids": [req["id"]]},
        )
        .json()
        for i in range(2)
    ]
    run = clients["qa"].post(f"{base}/test-runs", json={"name": "R"}).json()
    clients["qa"].put(
        f"{base}/test-runs/{run['id']}/executions/{cases[0]['id']}",
        json={"status": "passed"},
    )
    assert clients["ba"].get(f"{base}/requirements/{req['id']}").json()["status"] == "waiting_for_tests"
    clients["qa"].put(
        f"{base}/test-runs/{run['id']}/executions/{cases[1]['id']}",
        json={"status": "failed"},
    )
    assert clients["ba"].get(f"{base}/requirements/{req['id']}").json()["status"] == "failed"


def test_requirement_filters(clients, project):
    base, epic, reqs = _setup_requirement_with_test(clients, project, n_reqs=3)
    clients["ba"].post(f"{base}/requirements", json={"title": "Low one", "priority": "low"})
    clients["qa"].post(f"{base}/test-cases", json={"title": "C", "requirement_ids": [reqs[0]["id"]]})

    def get(qs):
        return clients["ba"].get(f"{base}/requirements?{qs}").json()

    assert len(get("")) == 4
    assert len(get("priority=low")) == 1
    assert len(get(f"epic_id={epic['id']}")) == 3
    assert len(get("has_tests=true")) == 1 and len(get("has_tests=false")) == 3
    assert len(get("q=low")) == 1
    assert len(get("status=waiting_for_tests")) == 4


def test_test_case_steps_are_ordered_and_replaced_on_update(clients, project):
    base = f"/api/projects/{project}"
    steps = [{"action": f"step {i}", "expected": ""} for i in range(3)]
    case = clients["qa"].post(f"{base}/test-cases", json={"title": "C", "steps": steps}).json()
    assert [s["position"] for s in case["steps"]] == [1, 2, 3]
    updated = clients["qa"].put(f"{base}/test-cases/{case['id']}", json={"title": "C2", "steps": steps[:1]}).json()
    assert updated["title"] == "C2" and len(updated["steps"]) == 1


def test_cannot_link_test_to_requirement_of_another_project(clients, project):
    other = clients["pm"].post("/api/projects", json={"name": "Other"}).json()["id"]
    # BA is not a member of "Other", so give BA access, then create a requirement there
    return_value = clients["pm"].get("/api/users/directory").json()
    ba_id = next(u["id"] for u in return_value if u["role"] == "ba")
    clients["pm"].post(f"/api/projects/{other}/members", json={"user_id": ba_id})
    foreign = clients["ba"].post(f"/api/projects/{other}/requirements", json={"title": "Foreign"}).json()
    r = clients["qa"].post(
        f"/api/projects/{project}/test-cases",
        json={"title": "C", "requirement_ids": [foreign["id"]]},
    )
    assert r.status_code == 400


def test_run_defaults_to_all_cases_and_rejects_foreign_or_empty(clients, project):
    base = f"/api/projects/{project}"
    assert clients["qa"].post(f"{base}/test-runs", json={"name": "Empty"}).status_code == 400
    c1 = clients["qa"].post(f"{base}/test-cases", json={"title": "A"}).json()
    clients["qa"].post(f"{base}/test-cases", json={"title": "B"})
    run = clients["qa"].post(f"{base}/test-runs", json={"name": "All"}).json()
    assert len(run["executions"]) == 2
    assert all(e["status"] == "not_run" for e in run["executions"])
    assert clients["qa"].post(f"{base}/test-runs", json={"name": "X", "test_case_ids": [9999]}).status_code == 400
    assert (
        clients["qa"]
        .post(f"{base}/test-runs", json={"name": "One", "test_case_ids": [c1["id"]]})
        .json()["executions"][0]["test_case_id"]
        == c1["id"]
    )


def test_cannot_record_not_run_or_unknown_case(clients, project):
    base = f"/api/projects/{project}"
    case = clients["qa"].post(f"{base}/test-cases", json={"title": "A"}).json()
    run = clients["qa"].post(f"{base}/test-runs", json={"name": "R"}).json()
    url = f"{base}/test-runs/{run['id']}/executions/{case['id']}"
    assert clients["qa"].put(url, json={"status": "not_run"}).status_code == 422
    assert (
        clients["qa"].put(f"{base}/test-runs/{run['id']}/executions/9999", json={"status": "passed"}).status_code == 404
    )


def test_only_one_active_sprint_per_project(clients, project):
    base = f"/api/projects/{project}"
    s1 = clients["pm"].post(f"{base}/sprints", json={"name": "S1", "status": "active"})
    assert s1.status_code == 201
    assert clients["pm"].post(f"{base}/sprints", json={"name": "S2", "status": "active"}).status_code == 409
    s2 = clients["pm"].post(f"{base}/sprints", json={"name": "S2"}).json()
    assert clients["pm"].put(f"{base}/sprints/{s2['id']}", json={"name": "S2", "status": "active"}).status_code == 409
    # closing S1 frees the slot
    clients["pm"].put(f"{base}/sprints/{s1.json()['id']}", json={"name": "S1", "status": "closed"})
    assert clients["pm"].put(f"{base}/sprints/{s2['id']}", json={"name": "S2", "status": "active"}).status_code == 200


def test_progress_is_calculated_from_tasks(clients, project, users):
    base = f"/api/projects/{project}"
    sprint = clients["pm"].post(f"{base}/sprints", json={"name": "S1"}).json()
    ids = [
        clients["pm"].post(f"{base}/tasks", json={"title": f"T{i}", "sprint_id": sprint["id"]}).json()["id"]
        for i in range(4)
    ]
    assert clients["pm"].get(f"/api/projects/{project}").json()["progress"] == 0
    for tid in ids[:3]:
        clients["pm"].patch(f"{base}/tasks/{tid}", json={"status": "done"})
    assert clients["pm"].get(f"/api/projects/{project}").json()["progress"] == 75.0
    sp = clients["pm"].get(f"{base}/sprints").json()[0]
    assert (sp["task_total"], sp["task_done"]) == (4, 3)


def test_task_refs_must_belong_to_project(clients, project, users):
    base = f"/api/projects/{project}"
    assert clients["pm"].post(f"{base}/tasks", json={"title": "T", "sprint_id": 999}).status_code == 404
    assert clients["pm"].post(f"{base}/tasks", json={"title": "T", "requirement_id": 999}).status_code == 404
    assert (
        clients["pm"].post(f"{base}/tasks", json={"title": "T", "assignee_id": users["outsider"].id}).status_code == 400
    )


def test_reports_and_dashboard_reflect_real_data(clients, project):
    base, _, reqs = _setup_requirement_with_test(clients, project, n_reqs=2)
    c = (
        clients["qa"]
        .post(
            f"{base}/test-cases",
            json={"title": "C", "requirement_ids": [reqs[0]["id"]]},
        )
        .json()
    )
    run = clients["qa"].post(f"{base}/test-runs", json={"name": "R"}).json()
    clients["qa"].put(f"{base}/test-runs/{run['id']}/executions/{c['id']}", json={"status": "passed"})

    report = clients["pm"].get(f"{base}/report").json()
    q = report["quality"]
    assert q["requirements_by_status"] == {
        "verified": 1,
        "failed": 0,
        "waiting_for_tests": 1,
    }
    assert q["pass_rate"] == 100.0 and q["requirement_coverage"] == 50.0

    dash = clients["qa"].get("/api/dashboard").json()
    assert dash["requirements_total"] == 2 and dash["tests_executed"] == 1 and dash["pass_rate"] == 100.0
    assert any("marked test case" in a["message"] for a in dash["recent_activity"])

    trace = clients["ba"].get(f"{base}/traceability").json()
    assert trace[0]["tests"][0]["last_status"] == "passed" and trace[1]["tests"] == []


def test_dashboard_is_empty_for_user_without_projects(clients):
    dash = clients["outsider"].get("/api/dashboard").json()
    assert dash["projects_total"] == 0 and dash["pass_rate"] is None and dash["recent_activity"] == []


def test_archive_keeps_data_and_member_management(clients, project, users):
    base = f"/api/projects/{project}"
    assert clients["pm"].post(f"{base}/members", json={"user_id": users["ba"].id}).status_code == 409
    assert clients["pm"].delete(f"{base}/members/{users['ba'].id}").status_code == 204
    assert clients["ba"].get(base).status_code == 403
    assert clients["pm"].delete(base).status_code == 204
    assert clients["pm"].get(base).json()["status"] == "archived"


def _case_with_steps(clients, base, req_id, n=3, title="Multi"):
    return (
        clients["qa"]
        .post(
            f"{base}/test-cases",
            json={
                "title": title,
                "steps": [{"action": f"step {i}", "expected": "ok"} for i in range(n)],
                "requirement_ids": [req_id],
            },
        )
        .json()
    )


def test_any_failed_step_fails_the_test_and_all_passed_passes_it(clients, project):
    base, _, (req,) = _setup_requirement_with_test(clients, project)
    case = _case_with_steps(clients, base, req["id"])
    ids = [s["id"] for s in case["steps"]]
    run = clients["qa"].post(f"{base}/test-runs", json={"name": "R"}).json()
    url = f"{base}/test-runs/{run['id']}/executions/{case['id']}"

    mixed = [{"step_id": ids[0], "status": "passed"}, {"step_id": ids[1], "status": "failed"}]
    assert clients["qa"].put(url, json={"step_results": mixed}).status_code == 422  # step 3 missing

    mixed.append({"step_id": ids[2], "status": "passed"})
    res = clients["qa"].put(url, json={"step_results": mixed})
    assert res.status_code == 200 and res.json()["status"] == "failed"
    assert [r["status"] for r in res.json()["step_results"]] == ["passed", "failed", "passed"]
    assert clients["ba"].get(f"{base}/requirements/{req['id']}").json()["status"] == "failed"

    res = clients["qa"].put(url, json={"step_results": [{"step_id": i, "status": "passed"} for i in ids]})
    assert res.json()["status"] == "passed"
    assert clients["ba"].get(f"{base}/requirements/{req['id']}").json()["status"] == "verified"


def test_step_results_validation(clients, project):
    base, _, (req,) = _setup_requirement_with_test(clients, project)
    case = _case_with_steps(clients, base, req["id"], n=1)
    run = clients["qa"].post(f"{base}/test-runs", json={"name": "R"}).json()
    url = f"{base}/test-runs/{run['id']}/executions/{case['id']}"
    assert clients["qa"].put(url, json={"status": "passed"}).status_code == 422  # steps need step results
    assert clients["qa"].put(url, json={"step_results": [{"step_id": 99999, "status": "passed"}]}).status_code == 422
    sid = case["steps"][0]["id"]
    assert clients["qa"].put(url, json={"step_results": [{"step_id": sid, "status": "not_run"}]}).status_code == 422
    assert clients["pm"].put(url, json={"step_results": [{"step_id": sid, "status": "passed"}]}).status_code == 403


def test_copy_test_case(clients, project):
    base, _, (req,) = _setup_requirement_with_test(clients, project)
    case = _case_with_steps(clients, base, req["id"], n=2, title="Original")
    assert clients["ba"].post(f"{base}/test-cases/{case['id']}/copy").status_code == 403
    res = clients["qa"].post(f"{base}/test-cases/{case['id']}/copy")
    assert res.status_code == 201
    dup = res.json()
    assert dup["id"] != case["id"] and dup["title"] == "Copy of Original"
    assert [s["action"] for s in dup["steps"]] == ["step 0", "step 1"]
    assert {s["id"] for s in dup["steps"]}.isdisjoint({s["id"] for s in case["steps"]})
    assert dup["requirement_ids"] == [req["id"]] and dup["last_status"] == "not_run"
    assert clients["qa"].post(f"{base}/test-cases/9999/copy").status_code == 404


def test_sprint_requirements_board_shows_live_status(clients, project):
    base, _, (req,) = _setup_requirement_with_test(clients, project)
    sprint = clients["pm"].post(f"{base}/sprints", json={"name": "S1"}).json()
    sid = sprint["id"]
    assert (
        clients["ba"].post(f"{base}/sprints/{sid}/requirements", json={"requirement_id": req["id"]}).status_code == 403
    )
    assert (
        clients["pm"].post(f"{base}/sprints/{sid}/requirements", json={"requirement_id": req["id"]}).status_code == 201
    )
    assert (
        clients["pm"].post(f"{base}/sprints/{sid}/requirements", json={"requirement_id": req["id"]}).status_code == 409
    )
    assert clients["pm"].post(f"{base}/sprints/{sid}/requirements", json={"requirement_id": 9999}).status_code == 404

    board = clients["qa"].get(f"{base}/sprints/{sid}/board").json()
    assert board["counts"] == {"verified": 0, "failed": 0, "waiting_for_tests": 1}

    case = _case_with_steps(clients, base, req["id"], n=1)
    run = clients["qa"].post(f"{base}/test-runs", json={"name": "R"}).json()
    step = case["steps"][0]["id"]
    clients["qa"].put(
        f"{base}/test-runs/{run['id']}/executions/{case['id']}",
        json={"step_results": [{"step_id": step, "status": "failed"}]},
    )
    board = clients["qa"].get(f"{base}/sprints/{sid}/board").json()
    assert board["counts"]["failed"] == 1 and board["requirements"][0]["status"] == "failed"
    assert board["sprint"]["requirement_total"] == 1 and board["sprint"]["requirement_verified"] == 0

    assert clients["pm"].delete(f"{base}/sprints/{sid}/requirements/{req['id']}").status_code == 204
    assert clients["pm"].delete(f"{base}/sprints/{sid}/requirements/{req['id']}").status_code == 404
    assert clients["qa"].get(f"{base}/sprints/{sid}/board").json()["requirements"] == []


def test_epic_has_priority(clients, project):
    base = f"/api/projects/{project}"
    epic = clients["ba"].post(f"{base}/epics", json={"title": "E", "priority": "critical"}).json()
    assert epic["priority"] == "critical"
    assert clients["ba"].post(f"{base}/epics", json={"title": "E2", "priority": "urgent"}).status_code == 422
    updated = clients["pm"].put(f"{base}/epics/{epic['id']}", json={"title": "E", "priority": "low"}).json()
    assert updated["priority"] == "low"
