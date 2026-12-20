import { expect, test } from "@playwright/test";

test.describe("public journeys", () => {
  test("home explains the evidence model and opens the planner", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByRole("heading", { name: "Review a ride." })).toBeVisible();
    await expect(page.getByText(/The line is an argument, not a safety claim/)).toBeVisible();

    await page.getByText("What the line means").first().click();
    await expect(page.getByText("Evidence categories")).toBeVisible();
    await expect(page.getByText("A mapped line is not a safety, accessibility or traffic assessment.")).toBeVisible();
    // Close the disclosure so it cannot overlay the primary link on narrow screens.
    await page.getByText("What the line means").first().click();

    await page.getByRole("link", { name: /Plan a route/i }).click();
    await expect(page).toHaveURL(/\/planner$/);
    await expect(page.getByRole("heading", { name: /Plan a route|Route planner/i })).toBeVisible();
  });

  test("heritage route shows sourced stops and stop-gated audio", async ({ page }) => {
    await page.goto("/heritage");
    await expect(page.getByRole("heading", { name: "Heritage on two wheels" })).toBeVisible();
    const firstRoute = page.locator("article h2 a").first();
    await expect(firstRoute).toBeVisible();
    await firstRoute.click();
    await expect(page).toHaveURL(/\/heritage\/[0-9a-f-]+$/);
    await expect(page.getByRole("link", { name: /Open active ride/i })).toBeVisible();
    await expect(page.getByText("Review before departure").first()).toBeVisible();
    await expect(page.getByText("Stop-gated audio").first()).toBeVisible();
    await expect(page.getByText("Audio gated").first()).toBeVisible();
    await expect(page.getByText(/Every historical statement carries a source list/).first()).toBeVisible();
    await expect(page.getByText("Route sources").first()).toBeVisible();
  });

  test("map explorer exposes the evidence legend and layer controls", async ({ page }) => {
    await page.goto("/explore");
    await expect(page.getByRole("heading", { name: "Map explorer" })).toBeVisible();
    await expect(page.getByText("Official cycling paths")).toBeVisible();
    await expect(page.getByText("Legend", { exact: true }).last()).toBeVisible();
    await expect(page.getByText("Official mapped geometry", { exact: true }).last()).toBeVisible();
    await expect(page.getByText("Planned / under construction", { exact: true }).last()).toBeVisible();
    await expect(page.getByText(/Mapped geometry is not a field inspection/i)).toBeVisible();
  });

  test("parks page lists official NParks reference layers with limits", async ({ page }) => {
    await page.goto("/parks");
    await expect(page.getByRole("heading", { name: "NParks parks, tracks & trees" })).toBeVisible();
    await expect(page.getByText(/Reference data only/i).first()).toBeVisible();
    await expect(page.getByText("NParks Tracks", { exact: true }).first()).toBeVisible();
    await expect(page.getByText("Heritage Trees", { exact: true }).first()).toBeVisible();
    await expect(page.getByText(/not a field-verified cycling route/i).first()).toBeVisible();
    await expect(page.getByText(/Two NParks datasets live in existing layers/i)).toBeVisible();
  });

  test("login keeps the session and exposes the member ride state", async ({ page }) => {
    await page.goto("/login");
    await page.fill("#login-email", "chloe.rider@ridescapes.demo");
    await page.fill("#login-password", "RideSafe!2026");
    await page.getByRole("button", { name: /Sign in/i }).click();
    await expect(page).toHaveURL(/\/$/);

    await page.goto("/profile");
    await expect(page.getByRole("heading", { name: "Chloe Ng" })).toBeVisible();
    await expect(page.getByRole("checkbox", { name: /Show an approximate public profile/i })).toBeVisible();
    await expect(page.getByText(/Location History Recording/i)).toBeVisible();

    const ridesResponse = await page.request.get("/api/v1/social/rides?limit=1");
    expect(ridesResponse.ok()).toBeTruthy();
    const rides = await ridesResponse.json();
    const rideId = rides.items[0].id;
    await page.goto(`/social/${rideId}`);
    await expect(page.getByText("You are on this ride")).toBeVisible();
    await expect(page.getByRole("button", { name: /Request a place/i })).toHaveCount(0);
    await expect(page.getByText("Private ride chat")).toBeVisible();
  });

  test("mobile navigation reaches the four experiences", async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/");
    await page.getByRole("link", { name: "Rides", exact: true }).click();
    await expect(page).toHaveURL(/\/social$/);
    await page.getByRole("link", { name: "Plan", exact: true }).click();
    await expect(page).toHaveURL(/\/planner$/);
  });
});
