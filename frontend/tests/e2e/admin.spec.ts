import { expect, test } from "@playwright/test";

test.describe("administrator views", () => {
  test("the admin account can open people and system views", async ({ page }) => {
    await page.goto("/login");
    await page.fill("#login-email", "admin@ridescapes.demo");
    await page.fill("#login-password", "RideSafe!2026");
    await page.getByRole("button", { name: /Sign in/i }).click();
    await expect(page).toHaveURL(/\/$/);

    await page.goto("/admin/people");
    await expect(page.getByRole("heading", { name: "People & sessions" })).toBeVisible();
    await expect(page.getByText(/Online means an authenticated API request/)).toBeVisible();
    await expect(page.getByRole("table", { name: "Administrator view of accounts and valid sessions" })).toBeVisible();
    await expect(page.getByRole("link", { name: "System & storage" }).first()).toBeVisible();

    await page.goto("/admin/system");
    await expect(page.getByRole("heading", { name: "System & storage" })).toBeVisible();
    await expect(page.getByText("Allocated database size", { exact: true })).toBeVisible();
    await expect(page.getByText("Free on media volume")).toBeVisible();
  });

  test("a rider sees the restriction message and no admin navigation", async ({ page }) => {
    await page.goto("/login");
    await page.fill("#login-email", "chloe.rider@ridescapes.demo");
    await page.fill("#login-password", "RideSafe!2026");
    await page.getByRole("button", { name: /Sign in/i }).click();
    await expect(page).toHaveURL(/\/$/);

    await page.goto("/admin/people");
    await expect(page.getByRole("heading", { name: "Admin dashboard" })).toBeVisible();
    await expect(page.getByRole("navigation", { name: "Admin sections" })).toHaveCount(0);
    await expect(page.getByRole("link", { name: "People & sessions" })).toHaveCount(0);
  });
});
