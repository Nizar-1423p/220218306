import { describe, expect, it } from "vitest";
import { can } from "../permissions";

describe("can()", () => {
  it("lets only the PM manage projects, sprints and users", () => {
    for (const a of ["project.write", "sprint.write", "user.manage"] as const) {
      expect(can("pm", a)).toBe(true);
      expect(can("ba", a)).toBe(false);
      expect(can("qa", a)).toBe(false);
    }
  });
  it("lets only the BA write requirements", () => {
    expect(can("ba", "requirement.write")).toBe(true);
    expect(can("pm", "requirement.write")).toBe(false);
    expect(can("qa", "requirement.write")).toBe(false);
  });
  it("lets only QA write test cases and execute tests", () => {
    for (const a of ["testcase.write", "test.execute"] as const) {
      expect(can("qa", a)).toBe(true);
      expect(can("pm", a)).toBe(false);
      expect(can("ba", a)).toBe(false);
    }
  });
  it("denies everything without a role", () => {
    expect(can(undefined, "project.write")).toBe(false);
  });
});
