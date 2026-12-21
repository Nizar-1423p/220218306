from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

from .models import ExecStatus, Priority, ProjectStatus, Role, SprintStatus, TaskStatus


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---- auth / users
class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=200)


class UserOut(ORM):
    id: int
    email: str
    name: str
    role: Role
    is_active: bool


class UserCreate(BaseModel):
    email: EmailStr
    name: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=8, max_length=200)
    role: Role


class UserUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    role: Role | None = None
    is_active: bool | None = None
    password: str | None = Field(default=None, min_length=8, max_length=200)


# ---- projects
class DateRange(BaseModel):
    start_date: date | None = None
    end_date: date | None = None

    @model_validator(mode="after")
    def check_dates(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("end_date must not be before start_date")
        return self


class ProjectIn(DateRange):
    name: str = Field(min_length=1, max_length=160)
    description: str = Field(default="", max_length=5000)
    status: ProjectStatus = ProjectStatus.planned


class ProjectOut(ORM):
    id: int
    name: str
    description: str
    status: ProjectStatus
    start_date: date | None
    end_date: date | None
    progress: float = 0.0


class MemberIn(BaseModel):
    user_id: int


# ---- requirements
class EpicIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=5000)
    priority: Priority = Priority.medium


class EpicOut(ORM):
    id: int
    project_id: int
    title: str
    description: str
    priority: Priority


class RequirementIn(BaseModel):
    title: str = Field(min_length=1, max_length=250)
    description: str = Field(default="", max_length=5000)
    acceptance_criteria: str = Field(default="", max_length=5000)
    priority: Priority = Priority.medium
    epic_id: int | None = None


class RequirementOut(ORM):
    id: int
    project_id: int
    epic_id: int | None
    title: str
    description: str
    acceptance_criteria: str
    priority: Priority
    status: str = "waiting_for_tests"
    test_ids: list[int] = []


# ---- sprints / tasks
class SprintIn(DateRange):
    name: str = Field(min_length=1, max_length=120)
    goal: str = Field(default="", max_length=2000)
    status: SprintStatus = SprintStatus.planned


class SprintOut(ORM):
    id: int
    project_id: int
    name: str
    goal: str
    start_date: date | None
    end_date: date | None
    status: SprintStatus
    task_total: int = 0
    task_done: int = 0
    requirement_total: int = 0
    requirement_verified: int = 0


class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=250)
    sprint_id: int | None = None
    requirement_id: int | None = None
    assignee_id: int | None = None
    status: TaskStatus = TaskStatus.todo


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=250)
    sprint_id: int | None = None
    requirement_id: int | None = None
    assignee_id: int | None = None
    status: TaskStatus | None = None


class TaskOut(ORM):
    id: int
    project_id: int
    sprint_id: int | None
    requirement_id: int | None
    assignee_id: int | None
    title: str
    status: TaskStatus


# ---- tests
class StepIn(BaseModel):
    action: str = Field(min_length=1, max_length=2000)
    expected: str = Field(default="", max_length=2000)


class StepOut(ORM):
    id: int
    position: int
    action: str
    expected: str


class TestCaseIn(BaseModel):
    title: str = Field(min_length=1, max_length=250)
    scenario: str = Field(default="", max_length=5000)
    preconditions: str = Field(default="", max_length=2000)
    expected_result: str = Field(default="", max_length=2000)
    steps: list[StepIn] = []
    requirement_ids: list[int] = []


class TestCaseOut(ORM):
    id: int
    project_id: int
    title: str
    scenario: str
    preconditions: str
    expected_result: str
    steps: list[StepOut] = []
    requirement_ids: list[int] = []
    last_status: ExecStatus = ExecStatus.not_run


class RunIn(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    test_case_ids: list[int] | None = None  # None = all test cases of the project


class StepResultIn(BaseModel):
    step_id: int
    status: ExecStatus
    note: str = Field(default="", max_length=2000)

    @model_validator(mode="after")
    def not_run_forbidden(self):
        if self.status == ExecStatus.not_run:
            raise ValueError("a step result must be passed or failed")
        return self


class ExecutionOut(ORM):
    id: int
    run_id: int
    test_case_id: int
    status: ExecStatus
    actual_result: str
    executed_at: datetime | None
    step_results: list[dict] = []


class AttachmentOut(ORM):
    id: int
    execution_id: int
    filename: str
    content_type: str
    size: int
    created_at: datetime


class RunOut(ORM):
    id: int
    project_id: int
    name: str
    created_at: datetime
    executions: list[ExecutionOut] = []


class ExecuteIn(BaseModel):
    """Test cases with steps are judged by their steps; cases without steps need a direct status."""

    status: ExecStatus | None = None
    step_results: list[StepResultIn] | None = None
    actual_result: str = Field(default="", max_length=5000)

    @model_validator(mode="after")
    def check(self):
        if self.status == ExecStatus.not_run:
            raise ValueError("status must be passed or failed")
        if self.status is None and not self.step_results:
            raise ValueError("send step_results, or a status for a test case without steps")
        return self


class HistoryOut(ORM):
    id: int
    test_case_id: int
    run_id: int
    status: ExecStatus
    actual_result: str
    executed_by: int | None
    executed_at: datetime
    step_results: list[dict] = []


class SprintRequirementIn(BaseModel):
    requirement_id: int


class BoardRequirement(BaseModel):
    id: int
    title: str
    priority: Priority
    status: str
    test_ids: list[int] = []


class SprintBoard(BaseModel):
    sprint: SprintOut
    requirements: list[BoardRequirement]
    counts: dict[str, int]
