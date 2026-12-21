"""Evidence attachments: who may upload, what is accepted, and how files are served back."""

import pytest

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


def _execution(clients, project):
    base = f"/api/projects/{project}"
    case = clients["qa"].post(f"{base}/test-cases", json={"title": "Login"}).json()
    run = clients["qa"].post(f"{base}/test-runs", json={"name": "Run 1"}).json()
    return f"{base}/test-runs/{run['id']}/executions/{case['id']}/attachments", base


def _upload(client, url, content=PNG, name="shot.png"):
    return client.post(url, files={"file": (name, content, "application/octet-stream")})


def test_qa_uploads_and_everyone_in_project_can_download(clients, project):
    url, base = _execution(clients, project)
    r = _upload(clients["qa"], url)
    assert r.status_code == 201, r.text
    item = r.json()
    assert (item["filename"], item["content_type"], item["size"]) == ("shot.png", "image/png", len(PNG))
    assert [a["id"] for a in clients["pm"].get(url).json()] == [item["id"]]
    dl = clients["pm"].get(f"{base}/attachments/{item['id']}")
    assert dl.status_code == 200 and dl.content == PNG
    assert dl.headers["x-content-type-options"] == "nosniff"
    assert dl.headers["content-disposition"].startswith("attachment")


def test_only_qa_can_upload_or_delete(clients, project):
    url, base = _execution(clients, project)
    assert _upload(clients["pm"], url).status_code == 403
    assert _upload(clients["ba"], url).status_code == 403
    item = _upload(clients["qa"], url).json()
    assert clients["ba"].delete(f"{base}/attachments/{item['id']}").status_code == 403
    assert clients["qa"].delete(f"{base}/attachments/{item['id']}").status_code == 204
    assert clients["qa"].get(url).json() == []


def test_non_member_cannot_read_or_upload(clients, project):
    url, base = _execution(clients, project)
    item = _upload(clients["qa"], url).json()
    assert clients["outsider"].get(url).status_code == 403
    assert clients["outsider"].get(f"{base}/attachments/{item['id']}").status_code == 403


@pytest.mark.parametrize(
    ("content", "name", "status"),
    [
        (b"", "empty.png", 422),
        (b"<svg xmlns='http://www.w3.org/2000/svg'><script>alert(1)</script></svg>\x00", "x.svg", 415),
        (b"MZ\x90\x00\x03\x00\x00\x00", "tool.exe", 415),
        (b"\x00" * 100, "zeros.png", 415),
        (b"x" * (2 * 1024 * 1024 + 1), "big.txt", 413),
    ],
)
def test_rejects_empty_unsafe_or_oversized_files(clients, project, content, name, status):
    url, _ = _execution(clients, project)
    assert _upload(clients["qa"], url, content, name).status_code == status


def test_text_logs_and_pdfs_are_accepted(clients, project):
    url, _ = _execution(clients, project)
    assert _upload(clients["qa"], url, b"stack trace line 1\nline 2", "log.txt").json()["content_type"] == "text/plain"
    assert _upload(clients["qa"], url, b"%PDF-1.4 fake", "r.pdf").json()["content_type"] == "application/pdf"


def test_type_is_decided_by_content_not_by_name(clients, project):
    url, _ = _execution(clients, project)
    r = _upload(clients["qa"], url, b"just text", "evil.png")
    assert r.json()["content_type"] == "text/plain"


def test_filename_is_sanitised(clients, project):
    url, _ = _execution(clients, project)
    r = _upload(clients["qa"], url, PNG, "../../etc/pass<wd>.png")
    assert r.json()["filename"] == "pass_wd_.png"


def test_at_most_five_attachments_per_result(clients, project):
    url, _ = _execution(clients, project)
    for i in range(5):
        assert _upload(clients["qa"], url, PNG, f"{i}.png").status_code == 201
    assert _upload(clients["qa"], url, PNG, "6.png").status_code == 409


def test_unknown_execution_is_404(clients, project):
    url, _ = _execution(clients, project)
    assert clients["qa"].get(url.rsplit("/executions/", 1)[0] + "/executions/9999/attachments").status_code == 404


def test_attachment_of_other_project_is_not_reachable(clients, project):
    url, base = _execution(clients, project)
    item = _upload(clients["qa"], url).json()
    other = clients["pm"].post("/api/projects", json={"name": "Beta", "status": "active"}).json()["id"]
    assert clients["pm"].get(f"/api/projects/{other}/attachments/{item['id']}").status_code == 404
