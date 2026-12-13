import { expect, Page } from "@playwright/test";
export async function login(page: Page, email = "student@codearena.local") {
  await page.goto("/login");
  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Password", { exact: true }).fill("ArenaDemo!2026");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("http://localhost:3000/");
  await expect(
    page.getByRole("heading", { name: /Welcome back/ }),
  ).toBeVisible();
}
export async function setCode(page: Page, source: string) {
  const editor = page.locator(".monaco-editor textarea").first();
  await expect(editor).toBeAttached();
  await page.locator(".monaco-editor .view-lines").first().click();
  await page.keyboard.press("ControlOrMeta+A");
  await page.keyboard.insertText(source);
  await expect(page.locator(".editor-actions")).toContainText("Draft saved");
}
