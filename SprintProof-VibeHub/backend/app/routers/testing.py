import re
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user, get_project_for, log, require_roles
from ..models import (
    Attachment,
    ExecStatus,
    ExecutionHistory,
    Requirement,
    Role,
    TestCase,
    TestExecution,
    TestRun,
    TestStep,
    User,
)
from ..schemas import (
    AttachmentOut,
    ExecuteIn,
    ExecutionOut,
    HistoryOut,
    RunIn,
    RunOut,
    TestCaseIn,
    TestCaseOut,
)
from ..services import latest_status_map

router = APIRouter(prefix="/api/projects/{project_id}", tags=["testing"])
qa_only = require_roles(Role.qa)


def _case(db: Session, project_id: int, case_id: int) -> TestCase:
    case = db.get(TestCase, case_id)
    if case is None or case.project_id != project_id:
        raise HTTPException(404, "Test case not found in this project")
    return case


def _case_out(case: TestCase, latest: dict[int, ExecStatus]) -> dict:
    return {
        "id": case.id,
        "project_id": case.project_id,
        "title": case.title,
        "scenario": case.scenario,
        "preconditions": case.preconditions,
        "expected_result": case.expected_result,
        "steps": case.steps,
        "requirement_ids": [r.id for r in case.requirements],
        "last_status": latest.get(case.id, ExecStatus.not_run),
    }


def _cases_out(db: Session, cases: list[TestCase]) -> list[dict]:
    latest = latest_status_map(db, [c.id for c in cases])
    return [_case_out(c, latest) for c in cases]


def _apply(db: Session, project_id: int, case: TestCase, data: TestCaseIn) -> None:
    reqs = []
    for rid in sorted(set(data.requirement_ids)):
        req = db.get(Requirement, rid)
        if req is None or req.project_id != project_id:
            raise HTTPException(400, f"Requirement {rid} does not belong to this project")
        reqs.append(req)
    case.title, case.scenario = data.title, data.scenario
    case.preconditions, case.expected_result = data.preconditions, data.expected_result
    case.requirements = reqs
    case.steps = [TestStep(position=i + 1, action=s.action, expected=s.expected) for i, s in enumerate(data.steps)]


@router.get("/test-cases", response_model=list[TestCaseOut])
def list_cases(
    project_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_project_for(project_id, db, user)
    return _cases_out(
        db,
        db.query(TestCase).filter(TestCase.project_id == project_id).order_by(TestCase.id).all(),
    )


@router.post("/test-cases", response_model=TestCaseOut, status_code=201)
def create_case(
    project_id: int,
    data: TestCaseIn,
    db: Session = Depends(get_db),
    user: User = Depends(qa_only),
):
    get_project_for(project_id, db, user)
    case = TestCase(project_id=project_id, title=data.title)
    _apply(db, project_id, case, data)
    db.add(case)
    db.flush()
    log(db, user, project_id, f"{user.name} created test case {case.title}")
    db.commit()
    return _cases_out(db, [case])[0]


@router.get("/test-cases/{case_id}", response_model=TestCaseOut)
def get_case(
    project_id: int,
    case_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_project_for(project_id, db, user)
    return _cases_out(db, [_case(db, project_id, case_id)])[0]


def _reset_results(db: Session, case: TestCase) -> None:
    """Steps changed, so earlier results no longer prove anything: record a reset (history stays append-only)."""
    last = (
        db.query(ExecutionHistory)
        .filter(ExecutionHistory.test_case_id == case.id)
        .order_by(ExecutionHistory.id.desc())
        .first()
    )
    if last is None or last.status == ExecStatus.not_run:
        return
    for ex in db.query(TestExecution).filter(TestExecution.test_case_id == case.id).all():
        ex.status, ex.step_results = ExecStatus.not_run, []
    db.add(
        ExecutionHistory(
            test_case_id=case.id,
            run_id=last.run_id,
            status=ExecStatus.not_run,
            actual_result="Reset: the steps of this test case were edited, so it must be run again",
        )
    )


@router.put("/test-cases/{case_id}", response_model=TestCaseOut)
def update_case(
    project_id: int,
    case_id: int,
    data: TestCaseIn,
    db: Session = Depends(get_db),
    user: User = Depends(qa_only),
):
    get_project_for(project_id, db, user)
    case = _case(db, project_id, case_id)
    old_steps = [(st.action, st.expected) for st in case.steps]
    _apply(db, project_id, case, data)
    if old_steps != [(st.action, st.expected) for st in case.steps]:
        _reset_results(db, case)
    log(db, user, project_id, f"{user.name} updated test case {case.title}")
    db.commit()
    return _cases_out(db, [case])[0]


@router.delete("/test-cases/{case_id}", status_code=204)
def delete_case(
    project_id: int,
    case_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(qa_only),
):
    get_project_for(project_id, db, user)
    db.delete(_case(db, project_id, case_id))
    db.commit()


@router.post("/test-cases/{case_id}/copy", response_model=TestCaseOut, status_code=201)
def copy_case(
    project_id: int,
    case_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(qa_only),
):
    """FR: copy a test case (steps and requirement links; results are not copied)."""
    get_project_for(project_id, db, user)
    src = _case(db, project_id, case_id)
    dup = TestCase(
        project_id=project_id,
        title=f"Copy of {src.title}"[:250],
        scenario=src.scenario,
        preconditions=src.preconditions,
        expected_result=src.expected_result,
    )
    dup.requirements = list(src.requirements)
    dup.steps = [TestStep(position=st.position, action=st.action, expected=st.expected) for st in src.steps]
    db.add(dup)
    db.flush()
    log(db, user, project_id, f"{user.name} copied test case {src.title}")
    db.commit()
    return _cases_out(db, [dup])[0]


@router.get("/test-cases/{case_id}/history", response_model=list[HistoryOut])
def case_history(
    project_id: int,
    case_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_project_for(project_id, db, user)
    _case(db, project_id, case_id)
    return (
        db.query(ExecutionHistory)
        .filter(ExecutionHistory.test_case_id == case_id)
        .order_by(ExecutionHistory.id.desc())
        .all()
    )


def derive_result(case: TestCase, data: ExecuteIn) -> tuple[ExecStatus, list[dict]]:
    """Core logic: any failed step fails the test; all steps passed passes it.

    A test case without steps is judged by the status sent directly.
    """
    if not case.steps:
        if data.status is None:
            raise HTTPException(422, "This test case has no steps; send a status")
        return data.status, []
    if not data.step_results:
        raise HTTPException(422, "Send a result for every step of this test case")
    by_id = {sr.step_id: sr for sr in data.step_results}
    valid_ids = {st.id for st in case.steps}
    if len(by_id) != len(data.step_results) or set(by_id) != valid_ids:
        raise HTTPException(422, "Results must cover each step of the test case exactly once")
    rows = [
        {"step_id": st.id, "position": st.position, "status": by_id[st.id].status.value, "note": by_id[st.id].note}
        for st in case.steps
    ]
    if any(r["status"] == ExecStatus.failed.value for r in rows):
        return ExecStatus.failed, rows
    if all(r["status"] == ExecStatus.passed.value for r in rows):
        return ExecStatus.passed, rows
    raise HTTPException(422, "Every step needs a result of passed or failed")


# ---- runs
def _run(db: Session, project_id: int, run_id: int) -> TestRun:
    run = db.get(TestRun, run_id)
    if run is None or run.project_id != project_id:
        raise HTTPException(404, "Test run not found in this project")
    return run


@router.get("/test-runs", response_model=list[RunOut])
def list_runs(
    project_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_project_for(project_id, db, user)
    return db.query(TestRun).filter(TestRun.project_id == project_id).order_by(TestRun.id.desc()).all()


@router.post("/test-runs", response_model=RunOut, status_code=201)
def create_run(
    project_id: int,
    data: RunIn,
    db: Session = Depends(get_db),
    user: User = Depends(qa_only),
):
    get_project_for(project_id, db, user)
    query = db.query(TestCase.id).filter(TestCase.project_id == project_id)
    all_ids = [r[0] for r in query.all()]
    ids = all_ids if data.test_case_ids is None else sorted(set(data.test_case_ids))
    if any(i not in all_ids for i in ids):
        raise HTTPException(400, "Some test cases do not belong to this project")
    if not ids:
        raise HTTPException(400, "A test run needs at least one test case")
    run = TestRun(project_id=project_id, name=data.name, created_by=user.id)
    run.executions = [TestExecution(test_case_id=i) for i in ids]
    db.add(run)
    log(db, user, project_id, f"{user.name} started test run {run.name}")
    db.commit()
    return run


@router.get("/test-runs/{run_id}", response_model=RunOut)
def get_run(
    project_id: int,
    run_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_project_for(project_id, db, user)
    return _run(db, project_id, run_id)


@router.put("/test-runs/{run_id}/executions/{case_id}", response_model=ExecutionOut)
def execute(
    project_id: int,
    run_id: int,
    case_id: int,
    data: ExecuteIn,
    db: Session = Depends(get_db),
    user: User = Depends(qa_only),
):
    get_project_for(project_id, db, user)
    _run(db, project_id, run_id)
    execution = (
        db.query(TestExecution).filter(TestExecution.run_id == run_id, TestExecution.test_case_id == case_id).first()
    )
    if execution is None:
        raise HTTPException(404, "This test case is not part of the run")
    case = _case(db, project_id, case_id)
    status, step_results = derive_result(case, data)
    when = datetime.now(UTC)
    execution.status, execution.actual_result = status, data.actual_result
    execution.step_results = step_results
    execution.executed_by, execution.executed_at = user.id, when
    db.add(
        ExecutionHistory(
            test_case_id=case_id,
            run_id=run_id,
            status=status,
            step_results=step_results,
            actual_result=data.actual_result,
            executed_by=user.id,
            executed_at=when,
        )
    )
    log(
        db,
        user,
        project_id,
        f"{user.name} marked test case #{case_id} as {status.value}",
    )
    db.commit()
    return execution


# ---- evidence attachments
MAX_ATTACHMENT_BYTES = 2 * 1024 * 1024
MAX_ATTACHMENTS_PER_EXECUTION = 5
# Only types we can verify by their first bytes. SVG/HTML are refused on purpose (script risk).
_SIGNATURES: list[tuple[bytes, str]] = [
    (b"\x89PNG\r\n\x1a\n", "image/png"),
    (b"\xff\xd8\xff", "image/jpeg"),
    (b"GIF87a", "image/gif"),
    (b"GIF89a", "image/gif"),
    (b"%PDF-", "application/pdf"),
]


def detect_type(data: bytes) -> str | None:
    """Decide the file type from its content. Markup (HTML, SVG, XML) is refused even when it is valid text."""
    for magic, mime in _SIGNATURES:
        if data.startswith(magic):
            return mime
    if not data or b"\x00" in data:
        return None
    try:
        text = data.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        return None
    head = text.lstrip("\ufeff \t\r\n").lower()
    if head.startswith("<") or "<script" in text.lower():
        return None
    return "text/plain"


def safe_filename(name: str | None) -> str:
    base = (name or "evidence").replace("\\", "/").split("/")[-1]
    base = re.sub(r"[^A-Za-z0-9._ -]", "_", base).strip(" .") or "evidence"
    return base[-120:]


def _execution(db: Session, project_id: int, run_id: int, case_id: int) -> TestExecution:
    _run(db, project_id, run_id)
    execution = (
        db.query(TestExecution).filter(TestExecution.run_id == run_id, TestExecution.test_case_id == case_id).first()
    )
    if execution is None:
        raise HTTPException(404, "This test case is not part of the run")
    return execution


@router.get("/test-runs/{run_id}/executions/{case_id}/attachments", response_model=list[AttachmentOut])
def list_attachments(
    project_id: int,
    run_id: int,
    case_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_project_for(project_id, db, user)
    execution = _execution(db, project_id, run_id, case_id)
    return db.query(Attachment).filter(Attachment.execution_id == execution.id).order_by(Attachment.id).all()


@router.post("/test-runs/{run_id}/executions/{case_id}/attachments", response_model=AttachmentOut, status_code=201)
async def upload_attachment(
    project_id: int,
    run_id: int,
    case_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(qa_only),
):
    get_project_for(project_id, db, user)
    execution = _execution(db, project_id, run_id, case_id)
    data = await file.read(MAX_ATTACHMENT_BYTES + 1)
    if not data:
        raise HTTPException(422, "The file is empty")
    if len(data) > MAX_ATTACHMENT_BYTES:
        raise HTTPException(413, "The file is larger than 2 MB")
    mime = detect_type(data)
    if mime is None:
        raise HTTPException(415, "Only PNG, JPEG, GIF, PDF and plain text files are allowed")
    count = db.query(Attachment).filter(Attachment.execution_id == execution.id).count()
    if count >= MAX_ATTACHMENTS_PER_EXECUTION:
        raise HTTPException(409, "A test result can have at most 5 attachments")
    item = Attachment(
        execution_id=execution.id,
        filename=safe_filename(file.filename),
        content_type=mime,
        size=len(data),
        data=data,
        uploaded_by=user.id,
    )
    db.add(item)
    log(db, user, project_id, f"{user.name} attached {item.filename} to test case #{case_id}")
    db.commit()
    return item


def _attachment(db: Session, project_id: int, attachment_id: int) -> Attachment:
    item = db.get(Attachment, attachment_id)
    execution = db.get(TestExecution, item.execution_id) if item else None
    run = db.get(TestRun, execution.run_id) if execution else None
    if item is None or run is None or run.project_id != project_id:
        raise HTTPException(404, "Attachment not found in this project")
    return item


@router.get("/attachments/{attachment_id}")
def download_attachment(
    project_id: int,
    attachment_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_project_for(project_id, db, user)
    item = _attachment(db, project_id, attachment_id)
    return Response(
        content=item.data,
        media_type=item.content_type,
        headers={
            "Content-Disposition": f'attachment; filename="{item.filename}"',
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; sandbox",
        },
    )


@router.delete("/attachments/{attachment_id}", status_code=204)
def delete_attachment(
    project_id: int,
    attachment_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(qa_only),
):
    get_project_for(project_id, db, user)
    db.delete(_attachment(db, project_id, attachment_id))
    db.commit()
