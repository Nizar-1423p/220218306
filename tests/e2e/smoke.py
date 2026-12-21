"""End-to-end smoke test: needs API on :8000 (seeded demo data) and the frontend on :4173."""
import sys
from playwright.sync_api import sync_playwright, expect

BASE = "http://127.0.0.1:4173"
PW = "Demo-Pass-123!"
results = []

def check(name, fn):
    try:
        fn(); results.append((name, True, ""))
    except Exception as e:  # noqa: BLE001
        results.append((name, False, str(e)[:300]))

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    def login(email):
        ctx = b.new_context(viewport={"width": 1440, "height": 900})
        pg = ctx.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(BASE + "/login")
        pg.get_by_label("Email").fill(email)
        pg.get_by_label("Password").fill(PW)
        pg.get_by_role("button", name="Sign in").click()
        return pg, errors

    pg, errs = login("pm@example.com")
    check("pm dashboard loads", lambda: expect(pg.get_by_role("heading", name="Dashboard")).to_be_visible(timeout=8000))
    pg.screenshot(path="/tmp/shots/dashboard.png")
    pg.goto(BASE + "/projects"); pg.wait_for_load_state("networkidle")
    check("projects list shows demo project", lambda: expect(pg.get_by_text("Campus portal").first).to_be_visible())
    pg.get_by_text("Campus portal").first.click(); pg.wait_for_load_state("networkidle")
    url = pg.url
    pid = url.rstrip("/").split("/projects/")[1].split("/")[0]
    # sprint creation by PM
    pg.goto(f"{BASE}/projects/{pid}/sprints"); pg.wait_for_load_state("networkidle")
    def make_sprint():
        pg.get_by_role("button", name="New sprint").click()
        pg.get_by_label("Name").fill("E2E sprint")
        pg.get_by_role("button", name="Save sprint").click()
        expect(pg.get_by_text("E2E sprint").first).to_be_visible(timeout=5000)
    check("pm creates sprint", make_sprint)
    def sprint_validation():
        pg.get_by_role("button", name="New sprint").click()
        pg.get_by_role("button", name="Save sprint").click()
        expect(pg.get_by_text("Sprint name is required")).to_be_visible()
        pg.keyboard.press("Escape")
    check("sprint form validates", sprint_validation)
    pg.screenshot(path="/tmp/shots/sprints.png")
    pg.goto(f"{BASE}/projects/{pid}/requirements"); pg.wait_for_load_state("networkidle")
    check("pm has no New requirement button", lambda: expect(pg.get_by_role("button", name="New requirement")).to_have_count(0))
    pg.goto(f"{BASE}/projects/{pid}/reports"); pg.wait_for_load_state("networkidle")
    check("reports show traceability", lambda: expect(pg.get_by_text("Traceability").first).to_be_visible())
    pg.screenshot(path="/tmp/shots/reports.png")
    pg.goto(BASE + "/users"); pg.wait_for_load_state("networkidle")
    check("pm sees users page", lambda: expect(pg.get_by_role("heading", name="Users and roles")).to_be_visible())
    check("pm no runtime errors", lambda: (_ for _ in ()).throw(Exception(errs)) if errs else None)
    pg.context.close()

    # BA creates a requirement
    pg, errs = login("ba@example.com")
    expect(pg.get_by_role("heading", name="Dashboard")).to_be_visible(timeout=8000)
    pg.goto(BASE + "/projects"); pg.wait_for_load_state("networkidle")
    pg.get_by_text("Campus portal").first.click(); pg.wait_for_load_state("networkidle")
    pid = pg.url.rstrip("/").split("/projects/")[1].split("/")[0]
    pg.goto(f"{BASE}/projects/{pid}/requirements"); pg.wait_for_load_state("networkidle")
    def make_req():
        pg.get_by_role("button", name="New requirement").click()
        pg.get_by_role("button", name="Save requirement").click()
        expect(pg.get_by_text("Title is required")).to_be_visible()
        pg.get_by_label("Title").fill("E2E requirement: export report")
        pg.get_by_role("button", name="Save requirement").click()
        expect(pg.get_by_text("E2E requirement: export report").first).to_be_visible(timeout=5000)
    check("ba creates requirement (with validation)", make_req)
    check("new requirement waits for tests", lambda: expect(pg.get_by_role("row").filter(has_text="E2E requirement").first.get_by_text("Waiting for tests")).to_be_visible())
    pg.screenshot(path="/tmp/shots/requirements.png")
    check("ba cannot open users page", lambda: (pg.goto(BASE + "/users"), expect(pg.get_by_role("heading", name="Users and roles")).to_have_count(0)))
    pg.context.close()

    # QA: test case + run + execute
    pg, errs = login("qa@example.com")
    expect(pg.get_by_role("heading", name="Dashboard")).to_be_visible(timeout=8000)
    pg.goto(BASE + "/projects"); pg.wait_for_load_state("networkidle")
    pg.get_by_text("Campus portal").first.click(); pg.wait_for_load_state("networkidle")
    pid = pg.url.rstrip("/").split("/projects/")[1].split("/")[0]
    pg.goto(f"{BASE}/projects/{pid}/test-cases"); pg.wait_for_load_state("networkidle")
    def make_tc():
        pg.get_by_role("button", name="New test case").click()
        pg.get_by_label("Title").first.fill("E2E export works")
        pg.get_by_label("Step 1 action").fill("Click export")
        pg.get_by_label("Step 1 expected").fill("File downloads")
        pg.get_by_text("E2E requirement: export report").last.click()
        pg.get_by_role("button", name="Save test case").click()
        expect(pg.get_by_text("E2E export works").first).to_be_visible(timeout=5000)
    check("qa creates linked test case", make_tc)
    def copy_tc():
        row = pg.get_by_role("row").filter(has_text="E2E export works").first
        row.get_by_role("button", name="Copy").click()
        expect(pg.get_by_text("Copy of E2E export works").first).to_be_visible(timeout=5000)
    check("qa copies a test case", copy_tc)
    pg.goto(f"{BASE}/projects/{pid}/test-runs"); pg.wait_for_load_state("networkidle")
    def run_fail_pass():
        pg.get_by_role("button", name="New test run").click()
        pg.get_by_label("Run name").fill("E2E run")
        pg.get_by_role("button", name="Start run").click()
        pg.get_by_role("listitem").filter(has_text="E2E export works").filter(has_not_text="Copy of").click()
        expect(pg.get_by_role("button", name="Save result")).to_be_visible(timeout=5000)
        pg.get_by_role("button", name="Save result").click()
        expect(pg.get_by_text("Mark every step as passed or failed")).to_be_visible()
        pg.get_by_role("group", name="Result of step 1").get_by_role("button", name="Step failed").click()
        pg.get_by_role("button", name="Save result").click()
        expect(pg.get_by_text("Describe what actually happened")).to_be_visible()
        pg.get_by_label("Actual result").fill("Nothing downloaded")
        pg.get_by_role("button", name="Save result").click()
        expect(pg.get_by_text("Result saved")).to_be_visible(timeout=5000)
    check("qa executes run; failed needs actual result", run_fail_pass)

    def evidence():
        import base64
        png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")
        path = "/tmp/e2e_evidence.png"
        open(path, "wb").write(png)
        pg.get_by_label("Attach an evidence file").set_input_files(path)
        expect(pg.get_by_text("File attached")).to_be_visible(timeout=5000)
        expect(pg.get_by_role("link", name="e2e_evidence.png")).to_be_visible()
        pg.screenshot(path="/tmp/shots/evidence.png")
        pg.get_by_role("button", name="Remove e2e_evidence.png").click()
        expect(pg.get_by_text("No files attached yet")).to_be_visible(timeout=5000)
    check("qa attaches and removes evidence file", evidence)
    pg.screenshot(path="/tmp/shots/execution.png")
    pg.goto(f"{BASE}/projects/{pid}/requirements"); pg.wait_for_load_state("networkidle")
    check("requirement becomes Failed", lambda: expect(pg.get_by_role("row").filter(has_text="E2E requirement").first.get_by_text("Failed")).to_be_visible(timeout=5000))
    pg.context.close()

    # PM: plan the requirement into a sprint, see the live (Failed) status on the sprint board
    pg, errs = login("pm@example.com")
    expect(pg.get_by_role("heading", name="Dashboard")).to_be_visible(timeout=8000)
    pg.goto(f"{BASE}/projects/{pid}/sprints"); pg.wait_for_load_state("networkidle")
    def plan_sprint():
        pg.get_by_role("button", name="E2E sprint", exact=True).click()
        pg.get_by_label("Requirement to add to this sprint").select_option(label=pg.locator("option", has_text="E2E requirement").first.inner_text())
        pg.get_by_role("button", name="Add to sprint").click()
        panel = pg.get_by_role("region", name="Requirements in this sprint")
        expect(panel.get_by_role("row").filter(has_text="E2E requirement").get_by_text("Failed")).to_be_visible(timeout=5000)
    check("pm adds requirement to sprint; board shows live Failed", plan_sprint)
    pg.screenshot(path="/tmp/shots/sprint_board.png")
    pg.context.close()
    b.close()

bad = 0
for n, ok, msg in results:
    print(("PASS " if ok else "FAIL ") + n + ("" if ok else f" -> {msg}"))
    bad += not ok
sys.exit(1 if bad else 0)
