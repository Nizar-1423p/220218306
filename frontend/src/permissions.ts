import type { Role } from "./types";

/** Mirrors the backend permission matrix. The server enforces it; the UI only hides what would be refused. */
export type Action =
  | "project.write"
  | "user.manage"
  | "requirement.write"
  | "epic.write"
  | "sprint.write"
  | "testcase.write"
  | "test.execute";

const MATRIX: Record<Action, Role[]> = {
  "project.write": ["pm"],
  "user.manage": ["pm"],
  "requirement.write": ["ba"],
  "epic.write": ["pm", "ba"],
  "sprint.write": ["pm"],
  "testcase.write": ["qa"],
  "test.execute": ["qa"],
};

export const can = (role: Role | undefined, action: Action): boolean => !!role && MATRIX[action].includes(role);

export const ROLE_LABEL: Record<Role, string> = {
  pm: "Project Manager",
  ba: "Business Analyst",
  qa: "QA Analyst",
};
