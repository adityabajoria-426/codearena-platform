import { test, expect, Page } from "@playwright/test";
const stamp = Date.now().toString();
async function login(page: Page, email = "student@codearena.local") {
  await page.goto("/login");
  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Password", { exact: true }).fill("ArenaDemo!2026");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("http://localhost:3000/");
  await expect(
    page.getByRole("heading", { name: /Welcome back/ }),
  ).toBeVisible();
}
async function setCode(page: Page, source: string) {
  const editor = page.locator(".monaco-editor textarea").first();
  await expect(editor).toBeAttached();
  await page.locator(".monaco-editor .view-lines").first().click();
  await page.keyboard.press("ControlOrMeta+A");
  await page.keyboard.insertText(source);
  await expect(page.locator(".editor-actions")).toContainText("Draft saved");
}

test("student signs in, searches, evaluates SQL, reopens saved code, and keeps a draft", async ({
  page,
}) => {
  await login(page);
  await page.goto("/sql");
  await expect(
    page.getByRole("heading", { name: "The SQL lab." }),
  ).toBeVisible();
  await page.getByLabel("Search problem catalog").fill("Delivered");
  await expect(page.locator("tbody tr")).toHaveCount(1);
  await page
    .getByRole("link", { name: "Delivered Shipments", exact: false })
    .first()
    .click();
  await expect(
    page.getByRole("heading", { name: "Delivered Shipments", exact: true }),
  ).toBeVisible();
  const query =
    "SELECT id, city, amount FROM shipments WHERE status = 'delivered' ORDER BY id;";
  await setCode(page, query);
  await page.getByRole("button", { name: "Run samples", exact: true }).click();
  await expect(page.locator(".result-heading .tag")).toHaveText("Accepted", {
    timeout: 20000,
  });
  await expect(page.locator(".test-results details")).toHaveCount(1);
  await page.getByRole("button", { name: "Submit", exact: true }).click();
  await expect(page.locator(".result-heading .tag")).toHaveText("Accepted", {
    timeout: 20000,
  });
  await expect(page.locator(".test-results details")).toHaveCount(2);
  await page.getByRole("link", { name: "View saved attempt" }).click();
  await expect(page.locator(".source-panel pre")).toContainText(query);
  await page.getByRole("link", { name: "Reopen in editor" }).click();
  await expect(page.locator(".monaco-editor")).toBeVisible();
  await page.reload();
  await expect(page.locator(".monaco-editor")).toBeVisible();
  const draft = await page.evaluate(() =>
    Object.entries(localStorage)
      .filter(([key]) => key.startsWith("arena:draft:"))
      .map(([, v]) => v)
      .join("\n"),
  );
  expect(draft).toContain(query);
});

test("faculty creates classroom and assignment; student joins; faculty sees report", async ({
  browser,
}) => {
  const teacherContext = await browser.newContext();
  const teacher = await teacherContext.newPage();
  await login(teacher, "faculty@codearena.local");
  await teacher.goto("/classrooms");
  await teacher.getByRole("button", { name: "New classroom" }).click();
  await teacher.getByLabel("Classroom name").fill("Browser Lab " + stamp);
  await teacher
    .getByRole("button", { name: "Create classroom", exact: true })
    .click();
  await teacher
    .getByRole("link", { name: new RegExp("Browser Lab " + stamp) })
    .click();
  const code = await teacher.locator(".invite-banner code").innerText();
  const classroomURL = teacher.url();
  await teacher.getByRole("button", { name: "New assignment" }).click();
  await teacher.getByLabel("Assignment title").fill("SQL Foundations");
  await teacher
    .getByLabel("Deadline")
    .fill(new Date(Date.now() + 86400000).toISOString().slice(0, 16));
  await teacher.getByLabel("Delivered Shipments").check();
  await teacher.getByRole("button", { name: "Publish assignment" }).click();
  await expect(
    teacher.getByRole("heading", { name: "SQL Foundations", exact: true }),
  ).toBeVisible();
  const studentContext = await browser.newContext();
  const student = await studentContext.newPage();
  await login(student);
  await student.goto("/classrooms");
  await student.getByRole("button", { name: "Join with code" }).click();
  await student.getByLabel("Invite code").fill(code);
  await student
    .getByRole("button", { name: "Join classroom", exact: true })
    .click();
  await student.goto(classroomURL);
  await student
    .getByRole("link", { name: "Delivered Shipments", exact: false })
    .first()
    .click();
  await setCode(
    student,
    "SELECT id, city, amount FROM shipments WHERE status = 'delivered' ORDER BY id;",
  );
  await student.getByRole("button", { name: "Submit", exact: true }).click();
  await expect(student.locator(".result-heading .tag")).toHaveText("Accepted", {
    timeout: 20000,
  });
  await teacher.getByRole("button", { name: "Report", exact: true }).click();
  await expect(teacher.getByRole("dialog").locator("tbody")).toContainText(
    "1/1",
  );
  await expect(teacher.getByRole("dialog").locator("tbody")).toContainText(
    "100",
  );
  await teacherContext.close();
  await studentContext.close();
});

test("contest enrollment and SQL submission update live standings", async ({
  page,
}) => {
  await login(page);
  await page.goto("/contests");
  await page.getByRole("link", { name: /Campus SQL Sprint/ }).click();
  await expect(
    page.getByRole("heading", { name: "Campus SQL Sprint", level: 1 }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Join contest" }).click();
  await expect(page.getByText("You are registered")).toBeVisible();
  const url = page.url();
  await page
    .getByRole("link", { name: "Delivered Shipments", exact: false })
    .first()
    .click();
  await setCode(
    page,
    "SELECT id, city, amount FROM shipments WHERE status = 'delivered' ORDER BY id;",
  );
  await page.getByRole("button", { name: "Submit", exact: true }).click();
  await expect(page.locator(".result-heading .tag")).toHaveText("Accepted", {
    timeout: 20000,
  });
  await page.goto(url);
  await expect(page.locator(".standings tbody")).toContainText(
    "Aditya Bajoria",
  );
  await expect(page.locator(".standings tbody")).toContainText("100");
});

test("mobile navigation and catalog fit the viewport", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await login(page);
  await page.getByRole("button", { name: "Open navigation" }).click();
  await page.getByRole("link", { name: "SQL Lab" }).click();
  await expect(
    page.getByRole("heading", { name: "The SQL lab." }),
  ).toBeVisible();
  await expect(
    page
      .getByRole("link", { name: "Delivered Shipments", exact: false })
      .first(),
  ).toBeVisible();
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
});

test("v4 learning path tracks a new learner's solve and saved challenge", async ({
  page,
}) => {
  await page.goto("/register");
  await page.getByLabel("Full name").fill("Learning Tester");
  await page.getByLabel("Handle").fill("learner" + stamp);
  await page
    .getByLabel("Email address")
    .fill("learner" + stamp + "@example.com");
  await page.getByLabel("Password", { exact: true }).fill("LearningTest!2026");
  await page
    .getByRole("button", { name: "Create account", exact: true })
    .click();
  await page.waitForURL("http://localhost:3000/");
  await page.goto("/learn/sql-essentials");
  await expect(
    page.getByRole("heading", { name: "SQL Essentials", level: 1 }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Start learning path" }).click();
  await page.getByRole("link", { name: "Continue practice" }).click();
  await page
    .getByRole("button", { name: "Save challenge", exact: true })
    .click();
  await expect(
    page.getByRole("button", { name: "Remove saved challenge" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Hints", exact: true }).click();
  await expect(
    page.getByText("AI coaching is not connected yet.", { exact: false }),
  ).toBeVisible();
  await setCode(
    page,
    "SELECT id, city, amount FROM shipments WHERE status = 'delivered' ORDER BY id;",
  );
  await page.getByRole("button", { name: "Submit", exact: true }).click();
  await expect(page.locator(".result-heading .tag")).toHaveText("Accepted", {
    timeout: 20000,
  });
  await page
    .getByRole("link", { name: "Back to learning path", exact: false })
    .click();
  await expect(page.getByText("1/4 completed", { exact: true })).toBeVisible();
  await page.goto("/learn");
  await expect(page.locator(".saved-panel")).toContainText(
    "Delivered Shipments",
  );
  await page.setViewportSize({ width: 390, height: 844 });
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
});

test("v4 recruiter invites candidate, reviews a timed SQL assessment, and exports results", async ({
  browser,
}) => {
  const ownerContext = await browser.newContext();
  const owner = await ownerContext.newPage();
  await login(owner, "recruiter@codearena.local");
  await owner.goto("/assessments");
  await owner.getByRole("button", { name: "New assessment" }).click();
  await owner.getByLabel("Assessment title").fill("SQL screening " + stamp);
  await owner
    .getByLabel("Organization", { exact: true })
    .fill("Campus Recruiting");
  await owner
    .getByLabel("Candidate instructions")
    .fill("Complete the SQL problem within the time limit.");
  await owner.getByLabel("Delivered Shipments").check();
  await owner
    .getByRole("button", { name: "Create assessment", exact: true })
    .click();
  await expect(
    owner.getByRole("heading", { name: "SQL screening " + stamp, level: 1 }),
  ).toBeVisible();
  const assessmentUrl = owner.url();
  await owner.getByLabel("Invitation label").fill("Aditya candidate");
  await owner.getByRole("button", { name: "Create invitation" }).click();
  const token = await owner.getByLabel("New invitation code").inputValue();
  const candidateContext = await browser.newContext();
  const candidate = await candidateContext.newPage();
  await login(candidate);
  await candidate.goto("/assessments");
  await candidate.getByLabel("Invitation code", { exact: true }).fill(token);
  await candidate.getByRole("button", { name: "Open invitation" }).click();
  await candidate
    .getByRole("button", { name: "Start assessment", exact: false })
    .click();
  await expect(candidate.getByRole("timer")).toContainText("remaining");
  await candidate
    .getByRole("link", { name: "Delivered Shipments", exact: false })
    .first()
    .click();
  await expect(candidate.getByRole("timer")).toBeVisible();
  await expect(
    candidate.getByRole("button", { name: "Hints", exact: true }),
  ).toHaveCount(0);
  await setCode(
    candidate,
    "SELECT id, city, amount FROM shipments WHERE status = 'delivered' ORDER BY id;",
  );
  await candidate.getByRole("button", { name: "Submit", exact: true }).click();
  await expect(candidate.locator(".result-heading .tag")).toHaveText(
    "Accepted",
    { timeout: 20000 },
  );
  await candidate.goto(assessmentUrl);
  candidate.once("dialog", (dialog) => dialog.accept());
  await candidate
    .getByRole("button", { name: "Finish assessment", exact: true })
    .click();
  await expect(
    candidate.getByRole("heading", { name: "Assessment complete" }),
  ).toBeVisible();
  await owner.goto(assessmentUrl);
  await expect(owner.locator(".assessment-report tbody")).toContainText(
    "100/100",
  );
  await expect(owner.locator(".assessment-report tbody")).toContainText(
    "Finished",
  );
  const report = await owner.request.get(
    new URL(assessmentUrl).pathname.replace(
      "/assessments/",
      "/api/assessments/",
    ) + "/report.csv",
  );
  expect(report.status()).toBe(200);
  expect(await report.text()).toContain("Aditya candidate");
  await owner.getByRole("button", { name: "Review code" }).click();
  await owner
    .getByRole("dialog")
    .getByRole("link", { name: "Delivered Shipments" })
    .click();
  await expect(owner.locator(".source-panel")).toContainText(
    "WHERE status = 'delivered'",
  );
  await ownerContext.close();
  await candidateContext.close();
});

test("v4 administrator opens operations and audit history", async ({
  page,
}) => {
  await login(page, "admin@codearena.local");
  await page.goto("/operations");
  await expect(
    page.getByRole("heading", { name: "Operations.", exact: true }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Execution service failures" }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Audit trail" }),
  ).toBeVisible();
  await expect(page.locator(".operations-status")).toContainText("local queue");
});

test("account security revokes other sessions and result notifications survive leaving the editor", async ({
  page,
  browser,
}) => {
  test.setTimeout(90000);
  const email = `secure${stamp}@example.com`;
  await page.goto("/register");
  await page.getByLabel("Full name").fill("Security Learner");
  await page.getByLabel("Handle").fill(`secure${stamp}`);
  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Password", { exact: true }).fill("ArenaDemo!2026");
  await page
    .getByRole("button", { name: "Create account", exact: true })
    .click();
  await page.waitForURL("http://localhost:3000/");
  const other = await browser.newContext();
  const otherPage = await other.newPage();
  await login(otherPage, email);
  await page.goto("/account");
  await expect(page.getByText("2 active sessions")).toBeVisible();
  await page
    .getByRole("button", { name: "Sign out other sessions", exact: true })
    .click();
  await expect(page.getByRole("status")).toContainText(
    "Other sessions have been signed out",
  );
  await otherPage.goto("/account");
  await expect(
    otherPage.getByRole("link", { name: "Sign in", exact: true }).first(),
  ).toBeVisible();
  await page
    .getByLabel("Current password", { exact: true })
    .fill("ArenaDemo!2026");
  await page
    .getByLabel("New password", { exact: true })
    .fill("NewArenaPass!2026");
  await page
    .getByLabel("Confirm new password", { exact: true })
    .fill("NewArenaPass!2026");
  await page
    .getByRole("button", { name: "Change password", exact: true })
    .click();
  await expect(page.getByRole("status")).toContainText("Password changed");
  await page.reload();
  await expect(
    page.getByRole("heading", { name: "Security.", exact: true }),
  ).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBeTruthy();
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.goto("/problems/delivered-shipments");
  await setCode(
    page,
    "SELECT id, city, amount FROM shipments WHERE status = 'delivered' ORDER BY id;",
  );
  const acceptedRequest = page.waitForResponse(
    (r) =>
      r.url().endsWith("/api/submissions") && r.request().method() === "POST",
  );
  await page.getByRole("button", { name: "Submit", exact: true }).click();
  expect((await acceptedRequest).status()).toBe(202);
  await page.goto("/notifications");
  const result = page.getByRole("link", {
    name: "Delivered Shipments: accepted.",
    exact: true,
  });
  await expect(result).toBeVisible({ timeout: 35000 });
  await page.getByRole("button", { name: "Mark all read" }).click();
  await expect(
    page.getByRole("button", { name: "Mark all read" }),
  ).toBeDisabled();
  await result.click();
  await expect(page.locator(".source-panel pre")).toContainText(
    "SELECT id, city, amount",
  );
  await other.close();
});
