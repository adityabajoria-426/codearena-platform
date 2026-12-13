import { expect, test, Page } from "@playwright/test";
import { login, setCode } from "./helpers";

const solutions = {
  python: "n = int(input())\nprint(sum(map(int, input().split())))",
  cpp: "#include <iostream>\nint main(){int n; long long x, total=0; std::cin>>n; while(n-- && std::cin>>x)total+=x; std::cout<<total;}",
  java: "import java.util.Scanner;\npublic class Main {public static void main(String[] args){Scanner in=new Scanner(System.in); int n=in.nextInt();long sum=0;while(n-->0)sum+=in.nextLong(); System.out.println(sum);}}",
};

async function run(page: Page, verdict: string, submit = false) {
  const posted = page.waitForResponse(
    (r) =>
      r.url().endsWith("/api/submissions") && r.request().method() === "POST",
  );
  await page
    .getByRole("button", {
      name: submit ? "Submit" : "Run samples",
      exact: true,
    })
    .click();
  const response = await posted;
  expect(response.status()).toBe(202);
  const { id } = await response.json();
  await expect(page.locator(".result-heading a")).toHaveAttribute(
    "href",
    "/submissions/" + id,
  );
  await expect(page.locator(".result-heading .tag")).toHaveText(verdict, {
    timeout: 120000,
  });
  return id;
}

if (process.env.CODEARENA_LOCAL_JUDGE === "1") {
  for (const [language, source] of Object.entries(solutions)) {
    test(
      language + " runs samples and submits all four Array Total tests",
      async ({ page }) => {
        test.setTimeout(180000);
        await login(page);
        await page.goto("/problems/array-total");
        await page.getByLabel("Programming language").selectOption(language);
        await setCode(page, source);
        await run(page, "Accepted");
        await expect(page.locator(".test-output label pre").first()).toHaveText(
          "11",
        );
        await expect(page.locator(".test-output label pre").last()).toHaveText(
          "11",
        );
        await expect(page.locator(".test-results details")).toHaveCount(1);
        const id = await run(page, "Accepted", true);
        await expect(page.locator(".result-heading")).toContainText(
          "4/4 passed",
        );
        await expect(page.locator(".result-heading")).toContainText(
          "100 points",
        );
        const saved = await (
          await page.request.get("/api/submissions/" + id)
        ).json();
        expect(saved.language).toBe(language);
        expect(saved.results).toHaveLength(4);
        for (const result of saved.results.slice(1)) {
          expect(result.sample).toBeFalsy();
          for (const key of ["stdin", "stdout", "error", "expected"])
            expect(result).not.toHaveProperty(key);
        }
        await page.locator(".test-results summary").last().click();
        await expect(page.getByText(/Hidden test inputs/).last()).toBeVisible();
        await page.getByRole("link", { name: "View saved attempt" }).click();
        await expect(page.locator(".source-panel pre")).toContainText(source);
        await expect(
          page.getByRole("link", { name: "View saved attempt" }),
        ).toHaveCount(0);
        await page.getByRole("link", { name: "Reopen in editor" }).click();
        await expect(page.getByLabel("Programming language")).toHaveValue(
          language,
        );
        await expect(page.locator(".result-heading")).toContainText(
          "4/4 passed",
        );
      },
    );
  }
  test("empty output, a wrong result, runtime, timeout and compiler feedback", async ({
    page,
  }) => {
    test.setTimeout(180000);
    await login(page);
    await page.goto("/problems/array-total");
    const language = page.getByLabel("Programming language");
    for (const [key, tip] of [
      ["python", "print(answer)"],
      ["cpp", "std::cout"],
      ["java", "System.out.println"],
    ]) {
      await language.selectOption(key);
      await run(page, "Wrong answer");
      await expect(page.locator(".test-output")).toContainText(tip);
    }
    for (const [key, source, verdict, message] of [
      ["python", "print(12)", "Wrong answer", "12"],
      [
        "python",
        'raise ValueError("missing value")',
        "Runtime error",
        "missing value",
      ],
      ["python", "while True: pass", "Time limit exceeded", "time limit"],
      ["cpp", "int main(){ bad syntax }", "Compilation error", "error:"],
      [
        "java",
        "public class Main { bad syntax }",
        "Compilation error",
        "error:",
      ],
    ]) {
      await language.selectOption(key);
      await setCode(page, source);
      await run(page, verdict);
      await expect(page.locator(".test-output")).toContainText(message);
    }
  });
}
test("SQL reveals database errors and shows all three correct rows", async ({
  page,
}) => {
  await login(page);
  await page.goto("/problems/delivered-shipments");
  await setCode(page, "SELECT * FROM missing_table;");
  await run(page, "Runtime error");
  await expect(page.locator(".test-output")).toContainText("no such table");
  await setCode(
    page,
    "SELECT id, city, amount FROM shipments WHERE status='delivered' ORDER BY id",
  );
  await run(page, "Accepted");
  const rows = page
    .getByRole("table", { name: "Your output" })
    .locator("tbody tr");
  await expect(rows).toHaveCount(3);
  for (const [i, values] of [
    ["1", "Ahmedabad", "120"],
    ["3", "Ahmedabad", "80"],
    ["4", "Surat", "150"],
  ].entries()) {
    await expect(rows.nth(i).locator("td")).toHaveText(values);
  }
  await run(page, "Accepted", true);
  await expect(page.locator(".result-heading")).toContainText("2/2 passed");
});
