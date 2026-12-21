export type Role = "pm" | "ba" | "qa";
export type ProjectStatus = "planned" | "active" | "on_hold" | "completed" | "archived";
export type Priority = "low" | "medium" | "high" | "critical";
export type ReqStatus = "waiting_for_tests" | "failed" | "verified";
export type SprintStatus = "planned" | "active" | "closed";
export type TaskStatus = "todo" | "in_progress" | "done";
export type ExecStatus = "not_run" | "passed" | "failed";

export interface User {
  id: number;
  email: string;
  name: string;
  role: Role;
  is_active: boolean;
}
export interface Project {
  id: number;
  name: string;
  description: string;
  status: ProjectStatus;
  start_date: string | null;
  end_date: string | null;
  progress: number;
}
export interface Epic {
  id: number;
  project_id: number;
  title: string;
  description: string;
  priority: Priority;
}
export interface Requirement {
  id: number;
  project_id: number;
  epic_id: number | null;
  title: string;
  description: string;
  acceptance_criteria: string;
  priority: Priority;
  status: ReqStatus;
  test_ids: number[];
}
export interface Sprint {
  id: number;
  project_id: number;
  name: string;
  goal: string;
  start_date: string | null;
  end_date: string | null;
  status: SprintStatus;
  task_total: number;
  task_done: number;
  requirement_total: number;
  requirement_verified: number;
}
export interface BoardRequirement {
  id: number;
  title: string;
  priority: Priority;
  status: ReqStatus;
  test_ids: number[];
}
export interface SprintBoard {
  sprint: Sprint;
  requirements: BoardRequirement[];
  counts: Record<ReqStatus, number>;
}
export interface StepResult {
  step_id: number;
  position: number;
  status: ExecStatus;
  note: string;
}
export interface Task {
  id: number;
  project_id: number;
  sprint_id: number | null;
  requirement_id: number | null;
  assignee_id: number | null;
  title: string;
  status: TaskStatus;
}
export interface Step {
  id: number;
  position: number;
  action: string;
  expected: string;
}
export interface TestCase {
  id: number;
  project_id: number;
  title: string;
  scenario: string;
  preconditions: string;
  expected_result: string;
  steps: Step[];
  requirement_ids: number[];
  last_status: ExecStatus;
}
export interface Execution {
  id: number;
  run_id: number;
  test_case_id: number;
  status: ExecStatus;
  actual_result: string;
  executed_at: string | null;
  step_results: StepResult[];
}
export interface Run {
  id: number;
  project_id: number;
  name: string;
  created_at: string;
  executions: Execution[];
}
export interface History {
  id: number;
  test_case_id: number;
  run_id: number;
  status: ExecStatus;
  actual_result: string;
  executed_by: number | null;
  executed_at: string;
}
export interface Dashboard {
  active_projects: number;
  projects_total: number;
  requirements_total: number;
  tests_executed: number;
  pass_rate: number | null;
  requirements_by_status: Record<ReqStatus, number>;
  projects: { id: number; name: string; status: ProjectStatus; progress: number }[];
  recent_activity: { id: number; message: string; created_at: string }[];
}
export interface Report {
  project: { id: number; name: string; status: ProjectStatus };
  progress: number;
  task_total: number;
  sprints: { id: number; name: string; status: SprintStatus; task_total: number; task_done: number }[];
  quality: {
    requirements_total: number;
    requirements_by_status: Record<ReqStatus, number>;
    test_cases_total: number;
    tests_passed: number;
    tests_failed: number;
    tests_not_run: number;
    pass_rate: number | null;
    requirement_coverage: number | null;
  };
}
export interface TraceRow {
  requirement_id: number;
  title: string;
  status: ReqStatus;
  tests: { id: number; title: string; last_status: ExecStatus }[];
}

export interface Attachment {
  id: number;
  execution_id: number;
  filename: string;
  content_type: string;
  size: number;
  created_at: string;
}
