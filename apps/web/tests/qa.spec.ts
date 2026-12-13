import { test as base, expect, Page } from "@playwright/test";
import { login, setCode } from "./helpers";

const test = base.extend<{ checked: Page }>({
  checked: async ({ page }, use) => {
    const errors: string[] = [];
    watch(page, errors);
    await use(page);
    expect(errors).toEqual([]);
  },
});
function watch(page: Page, errors: string[]) {
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("response", (r) => {
    if (r.status() >= 500) errors.push(r.status() + " " + r.url());
  });
}
const button = (page: Page, name: string) =>
  page.getByRole("button", { name, exact: true });
const nav = (page: Page, path: string) =>
  page.locator('aside nav a[href="' + path + '"]');
async function fits(page: Page) {
  await expect
    .poll(() =>
      page.evaluate(
        () => document.documentElement.scrollWidth - window.innerWidth,
      ),
    )
    .toBeLessThanOrEqual(0);
}
const stamp = Date.now().toString();
async function register(page: Page) {
  const id = "qa" + Date.now();
  await page.goto("/register");
  await page.getByLabel("Full name").fill("Audit Learner");
  await page.getByLabel("Handle").fill(id);
  await page.getByLabel("Email address").fill(id + "@example.test");
  await page.getByLabel("Password", { exact: true }).fill("AuditLearner!2026");
  await button(page, "Create account").click();
  await expect(page.locator(".dashboard-hero")).toBeVisible();
}

test("guest navigation, login failure, guest hints, bad routes and missing attempts", async ({
  checked: page,
}) => {
  await page.goto("/");
  await page.getByRole("link", { name: "Enter the arena" }).click();
  await page.locator(".auth-switch a").click();
  await expect(button(page, "Sign in")).toBeVisible();
  await page.getByLabel("Email address").fill("nobody@example.test");
  await page.getByLabel("Password", { exact: true }).fill("Nonexistent!2026");
  await button(page, "Sign in").click();
  await expect(page.locator(".error[role=alert]")).toBeVisible();
  await page.locator(".auth-switch a").click();
  await expect(page.getByLabel("Handle")).toBeVisible();
  await page.locator(".brand").first().click();
  await page.getByRole("link", { name: "Explore challenges" }).click();
  await page.getByRole("link", { name: "Solve Array Total" }).click();
  await button(page, "Hints").click();
  await expect(page).toHaveURL(/login\?challenge=array-total&language=python/);
  await login(page);
  for (const path of [
    "/unknown",
    "/problems/array-total/extra",
    "/learn/invalid/extra",
  ]) {
    await page.goto(path);
    await expect(page.getByText("Page not found")).toBeVisible();
    await page.getByRole("link", { name: "Back to your arena" }).click();
    await expect(page.locator(".dashboard-hero")).toBeVisible();
  }
  await page.goto("/submissions/missing-attempt");
  await expect(page.locator(".error[role=alert]")).toBeVisible();
  await expect(page.locator("main .loading")).toHaveCount(0);
  await button(page, "Try again").click();
  await expect(page.locator(".error[role=alert]")).toBeVisible();
  await page.goto("/learn/not-a-path");
  await page.getByRole("link", { name: "Browse all paths" }).click();
  await expect(page.locator(".learning-card")).toHaveCount(3);
  for (const path of [
    "/studio",
    "/operations",
    "/contests/missing",
    "/classrooms/missing",
    "/assessments/missing",
    "/problems/missing",
  ]) {
    await page.goto(path);
    await expect(page.locator(".error[role=alert]")).toBeVisible();
  }
});

test("dashboard links, search, filters, account errors, every mobile menu item and sign out", async ({
  checked: page,
}) => {
  test.setTimeout(90000);
  await login(page);
  for (const selector of [
    ".dashboard-hero a",
    ".recommendation",
    ".contest-nudge",
    'main a[href="/submissions"]',
  ]) {
    const link = page.locator(selector).first();
    const url = await link.getAttribute("href");
    await link.click();
    await expect(page).toHaveURL(new URL(url!, "http://localhost:3000").href);
    await nav(page, "/").click();
    await expect(page.locator(".dashboard-hero")).toBeVisible();
  }
  const search = page.getByLabel("Search challenges", { exact: true });
  await search.fill("Mirror Word");
  await search.press("Enter");
  await expect(page.locator(".problem-table tbody tr")).toHaveCount(1);
  await expect(page.locator(".problem-table")).toContainText("Mirror Word");
  await button(page, "Clear filters").click();
  for (const diff of ["Easy", "Medium", "Hard"]) {
    await page.getByLabel("Difficulty", { exact: true }).selectOption(diff);
    await expect(page.locator(".problem-table .tag").first()).toHaveText(diff);
  }
  await button(page, "Clear filters").click();
  for (const progress of ["solved", "unsolved", "saved"]) {
    await page.getByLabel("Progress", { exact: true }).selectOption(progress);
    await expect(page).toHaveURL(new RegExp("progress=" + progress));
    await expect(page.locator(".catalog-count")).toHaveText(
      /^\d+ challenges?$/,
    );
  }
  await button(page, "Clear filters").click();
  await button(page, "Next").click();
  await button(page, "Previous").click();
  await expect(page.locator(".problem-table tbody tr")).toHaveCount(15);
  await page.getByRole("link", { name: "Account security" }).click();
  await page
    .getByLabel("Current password", { exact: true })
    .fill("ArenaDemo!2026");
  await page.getByLabel("New password", { exact: true }).fill("Different!2026");
  await page.getByLabel("Confirm new password").fill("SomethingElse!2026");
  await button(page, "Change password").click();
  await expect(page.locator(".error[role=alert]")).toContainText(
    "do not match",
  );
  await page.getByRole("link", { name: /^Notifications/ }).click();
  await expect(page.locator("h1")).toHaveText("Notifications.");
  await page.setViewportSize({ width: 360, height: 800 });
  await button(page, "Open navigation").click();
  await page.keyboard.press("Escape");
  await expect(page.locator(".sidebar.open")).toHaveCount(0);
  for (const path of [
    "/",
    "/problems",
    "/learn",
    "/contests",
    "/sql",
    "/classrooms",
    "/assessments",
    "/submissions",
  ]) {
    await button(page, "Open navigation").click();
    await nav(page, path).click();
    await expect(page).toHaveURL("http://localhost:3000" + path);
    await expect(page.locator(".sidebar.open")).toHaveCount(0);
    await expect(page.locator("main h1")).toBeVisible();
    await expect(page.locator("main .loading")).toHaveCount(0);
    await fits(page);
  }
  await button(page, "Open navigation").click();
  await button(page, "Sign out").click();
  await expect(page).toHaveURL(/login/);
  await page.goto("/account");
  await expect(page.locator(".welcome-hero")).toBeVisible();
});

test("all 24 challenge pages, starter languages, hints, SQL datasets and bookmark removal", async ({
  checked: page,
}) => {
  test.setTimeout(180000);
  // The demo student may be in a live contest that blocks some hints.
  await register(page);
  await nav(page, "/problems").click();
  const catalog = page.locator(".problem-table a.icon-link");
  const visited = new Set<string>();
  for (const [part, total] of [
    [1, 15],
    [2, 9],
  ]) {
    if (part === 2) await button(page, "Next").click();
    await expect(catalog).toHaveCount(total);
    for (let i = 0; i < total; i++) {
      const row = catalog.nth(i);
      const title = (await row.getAttribute("aria-label"))!.slice(6);
      await row.click();
      await expect(page.locator(".statement h1")).toHaveText(title);
      visited.add(title);
      await expect(page.locator(".sample").first()).toBeVisible();
      await expect(page.locator(".monaco-editor").first()).toBeVisible();
      const language = page.getByLabel("Programming language");
      if ((await language.inputValue()) === "sql") {
        await page.getByText("View sample rows").first().click();
        await expect(page.locator(".sample details pre").first()).toBeVisible();
      } else {
        for (const [value, snippet] of [
          ["cpp", "include"],
          ["java", "Main"],
          ["python", "solve"],
        ]) {
          await language.selectOption(value);
          await expect(
            page.locator(".monaco-editor .view-lines").first(),
          ).toContainText(snippet);
        }
      }
      await button(page, "Hints").click();
      const hint = page.locator(".hint").first();
      await expect(hint).toBeVisible();
      await hint.locator("summary").click();
      await expect(hint.locator("p")).toBeVisible();
      await button(page, "Description").click();
      if (title === "Array Total") {
        await button(page, "Save challenge").click();
        await button(page, "Remove saved challenge").click();
        await expect(button(page, "Save challenge")).toBeVisible();
        await setCode(page, "print(98765)");
        page.once("dialog", (d) => d.dismiss());
        await button(page, "Reset to starter code").click();
        await expect(page.locator(".view-lines").first()).toContainText(
          "98765",
        );
        page.once("dialog", (d) => d.accept());
        await button(page, "Reset to starter code").click();
        await expect(page.locator(".view-lines").first()).toContainText(
          "solve",
        );
      }
      await page.goBack();
      await expect(catalog).toHaveCount(total);
    }
  }
  expect(visited.size).toBe(24);
});

test("daily challenge and every lesson in each learning path", async ({
  checked: page,
}) => {
  test.setTimeout(120000);
  await register(page);
  await nav(page, "/learn").click();
  await page.locator(".daily-challenge a").click();
  await expect(page.locator(".statement h1")).toBeVisible();
  await nav(page, "/learn").click();
  const cards = page.locator(".learning-card");
  await expect(cards).toHaveCount(3);
  for (let i = 0; i < 3; i++) {
    await cards.nth(i).click();
    await button(page, "Start learning path").click();
    await page.getByRole("link", { name: "Continue practice" }).click();
    await page.getByRole("link", { name: /Back to learning path/ }).click();
    const lessons = page.locator(".learning-step a");
    await expect(lessons.first()).toBeVisible();
    const count = await lessons.count();
    for (let j = 0; j < count; j++) {
      const title = (await lessons.nth(j).innerText()).trim();
      await lessons.nth(j).click();
      await expect(page.locator(".statement h1")).toHaveText(title);
      await page.getByRole("link", { name: /Back to learning path/ }).click();
    }
    await page.getByRole("link", { name: /All learning paths/ }).click();
    await expect(cards.nth(i)).toContainText("In your plan");
  }
});

async function publish(
  page: Page,
  name: string,
  slug: string,
  faculty = false,
) {
  await page.getByLabel("Challenge title").fill(name);
  await page.getByLabel("URL slug").fill(slug);
  await page
    .getByRole("combobox", { name: "Difficulty" })
    .selectOption("Medium");
  await page.getByLabel("Topics").fill("Numbers, Input");
  await page
    .getByLabel("Problem statement")
    .fill("Read a single integer and print exactly twice its value.");
  await page.getByLabel("Constraints").fill("1 to 100");
  await page.getByLabel("Python starter code").fill("n = int(input())");
  await page
    .getByLabel("Optional guided hint")
    .fill("Add the number to itself.");
  await button(page, "Add test").click();
  await expect(page.locator(".test-form")).toHaveCount(3);
  await button(page, "Remove test 3").click();
  await expect(button(page, "Remove test 2")).toBeDisabled();
  for (const i of [0, 1]) {
    const row = page.locator(".test-form").nth(i);
    await row.getByLabel("Input", { exact: true }).fill(String(i + 1));
    await row.getByLabel("Expected output").fill(String((i + 1) * 2));
  }
  if (faculty) {
    await button(page, "Schedule a contest").click();
    await page.getByLabel("Contest title").fill("Scheduled " + stamp);
    await button(page, "Publish a challenge").click();
    await expect(page.getByLabel("Challenge title")).toHaveValue(name);
    await expect(page.getByLabel("URL slug")).toHaveValue(slug);
  }
  const second = page.getByLabel("Show as sample").nth(1);
  await second.check();
  await button(page, "Publish challenge").click();
  await expect(page.locator(".error[role=alert]")).toContainText("hidden test");
  await second.uncheck();
  await button(page, "Publish challenge").click();
  await expect(page.locator(".success")).toContainText("Challenge published");
}

test("faculty authors a challenge, checks duplicate validation, schedules and joins an upcoming contest", async ({
  checked: page,
}) => {
  await login(page, "faculty@codearena.local");
  await nav(page, "/studio").click();
  await publish(
    page,
    "Double reading " + stamp,
    "double-reading-" + stamp,
    true,
  );
  await button(page, "Publish challenge").click();
  await expect(page.locator(".error[role=alert]")).toContainText(
    "already in use",
  );
  await button(page, "Schedule a contest").click();
  await expect(page.getByLabel("Contest title")).toHaveValue(
    "Scheduled " + stamp,
  );
  await page
    .getByLabel("Description")
    .fill("Time to practice with a new challenge");
  const future = (days: number) =>
    new Date(Date.now() + days * 86400000).toISOString().slice(0, 16);
  await page.getByLabel("Starts").fill(future(2));
  await page.getByLabel("Ends").fill(future(1));
  await expect(button(page, "Schedule contest")).toBeDisabled();
  await page.getByLabel("Double reading " + stamp).check();
  await button(page, "Schedule contest").click();
  await expect(page.locator(".error[role=alert]")).toContainText(
    "end after the start",
  );
  await page.getByLabel("Ends").fill(future(3));
  await button(page, "Schedule contest").click();
  await page.locator(".success a").click();
  await expect(page.getByText("Upcoming", { exact: true })).toBeVisible();
  await button(page, "Join contest").click();
  await expect(page.getByText("You are registered")).toBeVisible();
  await expect(page.getByText(/Challenges unlock/)).toBeVisible();
  const refresh = page.waitForResponse(
    (r) => r.url().includes("/api/contests/") && r.request().method() === "GET",
  );
  expect((await refresh).status()).toBe(200);
  await nav(page, "/problems").click();
  await page
    .getByLabel("Search problem catalog")
    .fill("Double reading " + stamp);
  await page
    .getByRole("link", { name: "Solve Double reading " + stamp })
    .click();
  await expect(page.locator(".sample")).toHaveCount(1);
  await expect(page.locator(".sample")).toContainText("2");
});

test("classroom validation, keyboard focus, clipboard denial, deadline checks and CSV download", async ({
  checked: page,
}) => {
  await page.addInitScript(() =>
    Object.defineProperty(navigator, "clipboard", { value: undefined }),
  );
  await login(page, "faculty@codearena.local");
  await page.getByRole("link", { name: "Open classrooms" }).click();
  const join = button(page, "Join with code");
  await join.click();
  await expect(page.getByLabel("Invite code")).toBeFocused();
  await page.getByLabel("Invite code").fill("badcode12345678");
  await button(page, "Join classroom").click();
  await expect(page.locator(".error[role=alert]")).toContainText("not valid");
  await button(page, "Close dialog").focus();
  await page.keyboard.press("Shift+Tab");
  await expect(button(page, "Join classroom")).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(join).toBeFocused();
  await button(page, "New classroom").click();
  await page.getByLabel("Classroom name").fill("Audited class " + stamp);
  await button(page, "Create classroom").click();
  await page
    .locator(".class-card")
    .filter({ hasText: "Audited class " + stamp })
    .click();
  await button(page, "Copy code").click();
  await expect(page.locator(".error[role=alert]")).toContainText(
    "copy it manually",
  );
  await button(page, "New assignment").click();
  await page.getByLabel("Assignment title").fill("Audit assignment");
  await page.getByLabel("Deadline").fill("2020-04-14T22:30");
  await page.getByLabel("Peak Reading").check();
  await button(page, "Publish assignment").click();
  await expect(
    page.getByRole("dialog").locator(".error[role=alert]"),
  ).toBeVisible();
  await page
    .getByLabel("Deadline")
    .fill(new Date(Date.now() + 86400000).toISOString().slice(0, 16));
  await button(page, "Publish assignment").click();
  await button(page, "Report").click();
  await expect(page.getByRole("dialog")).toContainText("Progress report");
  await button(page, "Close dialog").click();
  const download = page.waitForEvent("download");
  await page.getByRole("link", { name: "CSV", exact: true }).click();
  expect((await download).suggestedFilename()).toMatch(/\.csv$/);
  expect(await (await download).failure()).toBeNull();
});

test("private question bank, candidate claim, in-session revocation and recruiter export", async ({
  checked: owner,
  browser,
}) => {
  test.setTimeout(80000);
  const name = "Private double " + stamp;
  const slug = "private-double-" + stamp;
  await owner.context().grantPermissions(["clipboard-read", "clipboard-write"]);
  await login(owner, "recruiter@codearena.local");
  await nav(owner, "/assessments").click();
  await owner.getByRole("link", { name: /Create a private question/ }).click();
  await expect(button(owner, "Schedule a contest")).toHaveCount(0);
  await publish(owner, name, slug);
  await owner.locator(".success a").click();
  await expect(owner.locator(".statement h1")).toHaveText(name);
  await nav(owner, "/assessments").click();
  await button(owner, "New assessment").click();
  await owner
    .getByLabel("Assessment title")
    .fill("Private assessment " + stamp);
  await owner.getByLabel("Organization", { exact: true }).fill("Campus Lab");
  await owner
    .getByLabel("Candidate instructions")
    .fill("Finish both steps in the allotted time.");
  await owner.getByLabel("Duration in minutes").fill("10");
  await owner.getByLabel("Search question bank").fill(name);
  await expect(owner.locator(".picker input")).toHaveCount(1);
  await owner.getByLabel(name).check();
  await button(owner, "Create assessment").click();
  await expect(owner.locator(".assessment-question-list")).toContainText(
    "private",
  );
  await owner.getByLabel("Invitation label").fill("Test applicant");
  await button(owner, "Create invitation").click();
  const field = owner.getByLabel("New invitation code");
  const code = await field.inputValue();
  await button(owner, "Copy code").click();
  await expect(button(owner, "Copied")).toBeVisible();
  const other = await browser.newContext();
  const page = await other.newPage();
  const errors: string[] = [];
  watch(page, errors);
  try {
    await login(page);
    await page.goto("/problems/" + slug);
    await expect(page.locator(".error[role=alert]")).toContainText("not found");
    await nav(page, "/assessments").click();
    const invitation = page.getByLabel("Invitation code", { exact: true });
    await invitation.fill("x".repeat(44));
    await button(page, "Open invitation").click();
    await expect(page.locator(".error[role=alert]")).toContainText("invalid");
    await invitation.fill(code);
    await button(page, "Open invitation").click();
    await button(page, "Review my submissions").click();
    await expect(page.getByRole("dialog")).toBeVisible();
    await button(page, "Close dialog").click();
    await button(page, "Start assessment").click();
    await page.getByRole("link", { name: "Solve " + name }).click();
    await expect(page.getByRole("timer")).toBeVisible();
    await expect(button(page, "Hints")).toHaveCount(0);
    await expect(page.locator(".monaco-editor").first()).toBeVisible();
    owner.once("dialog", (d) => d.dismiss());
    await button(owner, "Revoke").click();
    await expect(button(owner, "Revoke")).toBeEnabled();
    owner.once("dialog", (d) => d.accept());
    await button(owner, "Revoke").click();
    await expect(button(owner, "Revoke")).toBeDisabled();
    await expect(field).toHaveCount(0);
    await expect(
      page.getByRole("heading", { name: "Invitation revoked" }),
    ).toBeVisible({ timeout: 12000 });
    await expect(page.locator(".monaco-editor")).toHaveCount(0);
    await expect(page.locator(".statement")).toHaveCount(0);
    await page.getByRole("link", { name: "Back to assessment" }).click();
    await expect(page.getByText("Invitation revoked")).toBeVisible();
    await nav(page, "/assessments").click();
    await expect(
      page.locator(".assessment-card").filter({ hasText: stamp }),
    ).toContainText("Revoked");
    await expect(owner.locator(".assessment-report tbody")).toContainText(
      "Revoked",
      { timeout: 10000 },
    );
    const download = owner.waitForEvent("download");
    await owner.getByRole("link", { name: "Export CSV" }).click();
    expect((await download).suggestedFilename()).toBe("assessment-report.csv");
    expect(await (await download).failure()).toBeNull();
    expect(errors).toEqual([]);
  } finally {
    await other.close();
  }
});

test("administrator opens both visibility options, refreshes operations and views audit history", async ({
  checked: page,
}) => {
  await login(page, "admin@codearena.local");
  await nav(page, "/studio").click();
  for (const choice of ["private", "public"])
    await page.getByLabel("Visibility").selectOption(choice);
  await nav(page, "/operations").click();
  await expect(page.getByText("Audit trail", { exact: true })).toBeVisible();
  const response = page.waitForResponse((r) =>
    r.url().endsWith("/api/admin/operations"),
  );
  await button(page, "Refresh").click();
  expect((await response).status()).toBe(200);
  await expect(page.locator(".operations-status")).toContainText("local queue");
  await page.setViewportSize({ width: 390, height: 844 });
  await fits(page);
});

test("admin inspects a failed job, retries it, checks the audit row and pages through history and inbox", async ({
  checked: page,
}) => {
  await page.addInitScript(() =>
    Object.defineProperty(navigator, "clipboard", { value: undefined }),
  );
  await login(page, "admin@codearena.local");
  await nav(page, "/operations").click();
  const retry = button(page, "Retry failed job");
  const job = page.getByRole("row").filter({ has: retry }).getByRole("link");
  const href = await job.getAttribute("href");
  await job.click();
  await expect(page.locator(".test-results")).toContainText(
    "Execution service unavailable.",
  );
  await expect(page.locator(".test-results details")).toHaveAttribute(
    "open",
    "",
  );
  await button(page, "Copy").click();
  await expect(page.locator(".source-panel .error")).toContainText(
    "copy it manually",
  );
  await nav(page, "/operations").click();
  await retry.click();
  await expect(page.locator(".operations-audit")).toContainText("job.retry");
  await page.goto(href!);
  await expect(page.locator(".result-heading .tag")).toHaveText("Accepted", {
    timeout: 20000,
  });
  await nav(page, "/submissions").click();
  await expect(page.locator("main tbody tr")).toHaveCount(20);
  await button(page, "Next").click();
  await expect(page.locator("main tbody tr")).toHaveCount(1);
  await button(page, "Previous").click();
  await expect(page.locator("main tbody tr")).toHaveCount(20);
  await page.getByRole("link", { name: /^Notifications/ }).click();
  await expect(page.locator(".notification-list li")).toHaveCount(20);
  await button(page, "Next").click();
  await expect(page.locator(".notification-list li")).toHaveCount(1);
  await button(page, "Mark read").click();
  await expect(button(page, "Mark read")).toHaveCount(0);
  await button(page, "Previous").click();
  await expect(page.locator(".notification-list li")).toHaveCount(20);
  await button(page, "Mark all read").click();
  await expect(page.locator(".notification-list .unread")).toHaveCount(0);
});

test("coach requires consent and sends each selected goal to a simulated provider", async ({
  checked: page,
}) => {
  await page.route("**/api/health", async (route) => {
    const response = await route.fetch();
    await route.fulfill({
      response,
      json: { ...(await response.json()), ai_configured: true },
    });
  });
  const requests: {
    source: string;
    language: string;
    goal: string;
    consent: boolean;
  }[] = [];
  await page.route("**/api/problems/peak-reading/coach", async (route) => {
    const body = route.request().postDataJSON();
    requests.push(body);
    await route.fulfill({ json: { hint: "Test response for " + body.goal } });
  });
  await login(page, "faculty@codearena.local");
  await page.goto("/problems/peak-reading");
  await setCode(page, "print(123)");
  await button(page, "Hints").click();
  const ask = button(page, "Ask for a hint");
  await expect(ask).toBeDisabled();
  expect(requests).toHaveLength(0);
  await page.locator(".coach-panel input").check();
  for (const goal of ["next-step", "concept", "debug"]) {
    await page.locator(".coach-panel select").selectOption(goal);
    await ask.click();
    await expect(page.locator(".coach-answer")).toContainText(
      "Test response for " + goal,
    );
    expect(requests.at(-1)).toEqual({
      language: "python",
      source: "print(123)",
      goal,
      consent: true,
    });
  }
  await page.locator(".coach-panel input").uncheck();
  await expect(ask).toBeDisabled();
  expect(requests).toHaveLength(3);
});
