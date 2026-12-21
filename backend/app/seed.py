"""Demo data for local development. Fake people, fake data only.

Run:  python -m app.seed   (needs SEED_DEMO=true to protect real databases)
"""

import os
import sys
from datetime import date, timedelta

from .config import settings
from .db import SessionLocal
from .models import (
    Epic,
    ExecStatus,
    ExecutionHistory,
    Priority,
    Project,
    ProjectMember,
    ProjectStatus,
    Requirement,
    Role,
    Sprint,
    SprintStatus,
    Task,
    TaskStatus,
    TestCase,
    TestExecution,
    TestRun,
    TestStep,
    User,
)
from .security import hash_password


def run() -> None:
    if not settings.seed_demo:
        sys.exit("Refusing to seed: set SEED_DEMO=true to confirm this is a development database.")
    password = os.environ.get("SEED_PASSWORD") or "Demo-Pass-123!"
    db = SessionLocal()
    if db.query(User).count():
        print("Database already has users; seed skipped.")
        return
    people = {
        "pm": User(
            email="pm@example.com",
            name="Maya Haddad",
            role=Role.pm,
            password_hash=hash_password(password),
        ),
        "ba": User(
            email="ba@example.com",
            name="Omar Khalil",
            role=Role.ba,
            password_hash=hash_password(password),
        ),
        "qa": User(
            email="qa@example.com",
            name="Lina Saleh",
            role=Role.qa,
            password_hash=hash_password(password),
        ),
    }
    db.add_all(people.values())
    db.flush()
    project = Project(
        name="Campus portal",
        description="Student portal: login, tuition payments and course registration.",
        status=ProjectStatus.active,
        start_date=date.today() - timedelta(days=21),
        end_date=date.today() + timedelta(days=60),
        created_by=people["pm"].id,
    )
    db.add(project)
    db.flush()
    db.add_all([ProjectMember(project_id=project.id, user_id=u.id) for u in people.values()])
    auth_epic = Epic(
        project_id=project.id,
        title="User Authentication",
        description="Sign in and account safety",
        priority=Priority.high,
    )
    pay_epic = Epic(
        project_id=project.id, title="Payments", description="Tuition and receipts", priority=Priority.critical
    )
    db.add_all([auth_epic, pay_epic])
    db.flush()
    reqs = [
        Requirement(
            project_id=project.id,
            epic_id=auth_epic.id,
            title="User login with valid credentials",
            priority=Priority.medium,
        ),
        Requirement(
            project_id=project.id,
            epic_id=auth_epic.id,
            title="Account locks after 5 failed logins",
            priority=Priority.high,
        ),
        Requirement(
            project_id=project.id,
            epic_id=auth_epic.id,
            title="Reset password by email link",
            priority=Priority.high,
        ),
        Requirement(
            project_id=project.id,
            epic_id=pay_epic.id,
            title="Student pays tuition by card",
            priority=Priority.critical,
        ),
        Requirement(
            project_id=project.id,
            epic_id=pay_epic.id,
            title="Download payment receipt as PDF",
            priority=Priority.low,
        ),
    ]
    db.add_all(reqs)
    db.flush()
    cases = []
    for title, req, steps in [
        (
            "Login with valid credentials",
            reqs[0],
            [
                ("Open the login page", "Fields are shown"),
                ("Sign in", "Dashboard opens"),
            ],
        ),
        (
            "Lock after 5 wrong passwords",
            reqs[1],
            [("Enter a wrong password 5 times", "Account is locked")],
        ),
        (
            "Pay tuition by card",
            reqs[3],
            [
                ("Open Payments", "Balance shown"),
                ("Pay with a test card", "Receipt created"),
            ],
        ),
    ]:
        case = TestCase(
            project_id=project.id,
            title=title,
            scenario=title,
            expected_result=steps[-1][1],
        )
        case.requirements = [req]
        case.steps = [TestStep(position=i + 1, action=a, expected=e) for i, (a, e) in enumerate(steps)]
        cases.append(case)
    db.add_all(cases)
    db.flush()
    run_ = TestRun(project_id=project.id, name="Sprint 1 regression", created_by=people["qa"].id)
    run_.executions = [TestExecution(test_case_id=c.id) for c in cases]
    db.add(run_)
    db.flush()
    for ex, case, status in zip(
        run_.executions, cases, [ExecStatus.passed, ExecStatus.failed, ExecStatus.passed], strict=True
    ):
        # A failed test has its last step failed; a passed test has every step passed.
        results = [
            {
                "step_id": st.id,
                "position": st.position,
                "status": "failed" if status == ExecStatus.failed and st is case.steps[-1] else "passed",
                "note": "",
            }
            for st in case.steps
        ]
        ex.status, ex.executed_by, ex.step_results = status, people["qa"].id, results
        db.add(
            ExecutionHistory(
                test_case_id=ex.test_case_id,
                run_id=run_.id,
                status=status,
                step_results=results,
                executed_by=people["qa"].id,
            )
        )
    sprint = Sprint(
        project_id=project.id,
        name="Sprint 1",
        goal="Sign in and payments",
        start_date=date.today() - timedelta(days=7),
        end_date=date.today() + timedelta(days=7),
        status=SprintStatus.active,
    )
    sprint.requirements = [reqs[0], reqs[1], reqs[3]]
    db.add(sprint)
    db.flush()
    db.add_all(
        [
            Task(
                project_id=project.id,
                sprint_id=sprint.id,
                requirement_id=reqs[0].id,
                title="Build login form",
                status=TaskStatus.done,
                assignee_id=people["pm"].id,
            ),
            Task(
                project_id=project.id,
                sprint_id=sprint.id,
                requirement_id=reqs[3].id,
                title="Integrate payment sandbox",
                status=TaskStatus.in_progress,
            ),
            Task(
                project_id=project.id,
                sprint_id=sprint.id,
                requirement_id=reqs[2].id,
                title="Password reset email",
                status=TaskStatus.todo,
            ),
        ]
    )
    db.commit()
    print("Seeded demo data. Users: pm@example.com, ba@example.com, qa@example.com (password from SEED_PASSWORD).")


if __name__ == "__main__":
    run()
