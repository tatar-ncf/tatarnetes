// The Headlamp of the Cozystack application, in a tenant: HEADLAMP_URL is where
// it is served, TOKEN a token of the target cluster, CLUSTER its name.
const { test, expect } = require("@playwright/test");

const { HEADLAMP_URL: url, TOKEN: token, SHOTS: shots, CLUSTER: cluster = "tatarnetes" } = process.env;

test.skip(!url || !token, "needs HEADLAMP_URL and TOKEN");

const shot = (page, name) => shots && page.screenshot({ path: `${shots}/${name}.png` });

test("Headlamp shows the cluster only to a user with a token", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto(`${url}/c/${cluster}/deployments`);
  const field = page.getByPlaceholder("ID token").or(page.getByLabel("ID token"));
  await expect(field.first()).toBeVisible();
  await expect(page.getByText("toolbox")).toHaveCount(0);
  await shot(page, "headlamp-login");

  await field.first().fill(token);
  await page.getByRole("button", { name: "Authenticate" }).click();
  await expect(field).toHaveCount(0);

  await page.goto(`${url}/c/${cluster}/deployments`);
  const welcome = page.getByRole("dialog", { name: "Welcome to Headlamp" });
  await welcome.getByRole("button", { name: "Close" }).click();
  await expect(welcome).toHaveCount(0);
  await expect(page.getByRole("link", { name: "toolbox", exact: true })).toBeVisible();
  await shot(page, "headlamp-deployments");
});
