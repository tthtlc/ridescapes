import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

async function assertNoSeriousAxeViolations(page: Page, label: string) {
  const results = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    // Leaflet renders third-party controls/tiles; the application shell,
    // labels and our own map controls are still checked.
    .exclude(".leaflet-control-container")
    .analyze();
  const serious = results.violations.filter(
    (violation) => violation.impact === "critical" || violation.impact === "serious",
  );
  expect(
    serious,
    `${label} serious/critical axe violations:\n${JSON.stringify(
      serious.map((violation) => ({
        id: violation.id,
        impact: violation.impact,
        help: violation.help,
        nodes: violation.nodes.slice(0, 3).map((node) => node.target),
      })),
      null,
      2,
    )}`,
  ).toEqual([]);
}

test.describe("accessibility", () => {
  test("public pages pass serious/critical WCAG axe checks", async ({ page }) => {
    for (const path of ["/", "/heritage", "/login", "/planner", "/explore", "/uav", "/parks"]) {
      await page.goto(path);
      await page.waitForLoadState("domcontentloaded");
      // Let the map tiles and the translucent mobile nav finish compositing;
      // axe otherwise samples the nav while the map is still painted beneath it.
      await page.waitForTimeout(750);
      await assertNoSeriousAxeViolations(page, path);
    }
  });

  test("heritage detail keeps headings, labels and audio policy accessible", async ({ page }) => {
    await page.goto("/heritage");
    const firstRoute = page.locator("article h2 a").first();
    await expect(firstRoute).toBeVisible();
    await firstRoute.click();
    await expect(page.getByText("Review before departure").first()).toBeVisible();
    await assertNoSeriousAxeViolations(page, "heritage detail");
  });

  test("login form labels are programmatically associated", async ({ page }) => {
    await page.goto("/login");
    await expect(page.getByLabel("Email")).toBeVisible();
    await expect(page.getByLabel("Password")).toBeVisible();
    await assertNoSeriousAxeViolations(page, "login form");
  });

  test("administrator views pass serious/critical axe checks", async ({ page }) => {
    await page.goto("/login");
    await page.fill("#login-email", "admin@ridescapes.demo");
    await page.fill("#login-password", "RideSafe!2026");
    await page.getByRole("button", { name: /Sign in/i }).click();
    await expect(page).toHaveURL(/\/$/);

    await page.goto("/admin/people");
    await expect(page.getByRole("heading", { name: "People & sessions" })).toBeVisible();
    await assertNoSeriousAxeViolations(page, "/admin/people");

    await page.goto("/admin/system");
    await expect(page.getByRole("heading", { name: "System & storage" })).toBeVisible();
    await assertNoSeriousAxeViolations(page, "/admin/system");
  });
});
