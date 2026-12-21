# Product

## What this is

SprintProof: A web-based project management and quality assurance system (CENG413 term project). It tracks requirements, sprints, and test cases, and automatically derives each requirement's status from test execution results.

## Who it is for

- **Project Manager:** Creates projects and epics, opens sprints, and assigns requirements to them.
- **Business Analyst:** Writes requirements and acceptance criteria under each epic.
- **QA Analyst:** Writes test cases with ordered steps, executes them, and records the result of each step with optional evidence attachments.

## Rules (agreed with the vibe-coder)

- **Test result:** Any failed step fails the test. All steps passed passes the test.
- **Requirement status:** All linked tests passed = Verified. Any test failed = Failed. Otherwise or no tests = Waiting for tests.
- **Sprint board:** Displays requirement statuses live as soon as QA records a result.
- **Roles:** Permissions are enforced in the API (HTTP 403); the UI only hides buttons.
- **History:** Execution history is append-only and never modified.
- **Evidence attachments:** QA can upload evidence files (PNG, JPEG, GIF, PDF, or plain text; max 2 MB per file, up to 5 attachments per execution), stored in PostgreSQL so they persist across container restarts.

## Out of scope (for now)

- AI features
- Platform SSO login (the app has its own email and password login with roles)
