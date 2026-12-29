import { expect, test } from "@playwright/test";

// A browser smoke test of the built front end against the seeded test database.
// Run it with `make smoke` from the repository root.
//
// It covers what the unit tests in src/tests cannot reach: the map, which needs
// WebGL, and the drawing tools. It saves nothing to the database.

// A user of the seeded test database: seed_users in stormpiper/tests/utils.py.
const USER = "existing_user@example.com";
const PASSWORD = "existing_user_password";

// A seeded facility. The map flies to the facility named in the URL, so its marker
// ends up in the middle of the map.
const FACILITY = "SWFA-100030";

const map = (page) => page.locator("#deckgl-overlay");

async function middleOf(locator) {
  const box = await locator.boundingBox();
  return { x: box.x + box.width / 2, y: box.y + box.height / 2 };
}

test.beforeAll(async ({ request }) => {
  // `make smoke` starts the app just before the browser. Wait until it answers.
  const status = () =>
    request.get("/ping").then(
      (response) => response.status(),
      () => 0,
    );
  await expect.poll(status, { timeout: 45_000 }).toBe(200);
});

test.beforeEach(async ({ page, baseURL }) => {
  // Nothing outside the app is reached: no base map and no map services. The map
  // then has no background, and the layers from the app's own API still draw.
  const app = new URL(baseURL).origin;
  await page.route(
    (url) => url.protocol.startsWith("http") && url.origin !== app,
    (route) => route.abort(),
  );

  await page.goto("/app/login/");
  await page.getByLabel("username").fill(USER);
  await page.getByLabel("password").fill(PASSWORD);
  await page.getByRole("button", { name: "Login" }).click();
  await expect(page).toHaveURL(/\/app$/);
});

test("the map draws the facilities, and the layer selector removes them", async ({
  page,
}) => {
  await page.goto(`/app/map/tmnt/${FACILITY}`);
  await expect(map(page)).toBeVisible();

  // The marker is drawn above its point, so the pointer goes a little above the
  // middle. The tooltip names the layer of whatever the map finds under the pointer.
  const { x, y } = await middleOf(map(page));
  const facilityTooltip = page.locator(".deck-tooltip", {
    hasText: "Stormwater Facilities",
  });
  const hoverMarker = async () => {
    await page.mouse.move(x + 40, y + 40);
    await page.mouse.move(x, y - 10);
  };

  // Retried, because the facilities load and the view flies to the marker first.
  await expect(async () => {
    await hoverMarker();
    await expect(facilityTooltip).toBeVisible({ timeout: 500 });
  }).toPass({ timeout: 30_000 });

  await page.getByLabel("Show/Hide Layers").click();
  const layer = page.getByRole("checkbox", { name: "Stormwater Facilities" });
  await expect(layer).toBeChecked();
  await layer.uncheck();

  await hoverMarker();
  await page.waitForTimeout(500); // the map looks under the pointer on its next frame
  await expect(facilityTooltip).toBeHidden();
});

test("the facility results table shows formatted values", async ({ page }) => {
  await page.goto("/app/view-results");
  await page.getByText("BMP Facility Results View").click();

  const grid = page.getByRole("grid");
  await expect(
    grid.getByRole("columnheader", { name: "Captured Pct" }),
  ).toBeVisible();

  const row = grid.locator("[role=row][data-id]").first();
  await expect(row.locator("[data-field=captured_pct]")).toHaveText(
    /^\d+\.\d%$/,
  );
  await expect(row.locator("[data-field=subbasin]")).toHaveText(/^[^_]+$/);
  await expect(row.getByRole("link")).toHaveAttribute(
    "href",
    /^\/app\/bmp-detail\/.+/,
  );
});

test("a scenario's delineation and BMP can be drawn on the map", async ({
  page,
}) => {
  await page.goto("/app/create-scenario");
  await page.getByLabel("Scenario Name").fill("smoke test");
  await page.getByRole("button", { name: "Next" }).click();

  // The tab above the map that edits the drawn shape. It is disabled until a shape
  // exists. The delineation step and the BMP step each show their own.
  const editShape = page
    .getByRole("tab")
    .filter({ has: page.getByLabel("Edit") });
  await expect(editShape).toBeDisabled();
  await expect(map(page)).toBeVisible();
  await page.waitForTimeout(1000); // the map takes up the drawing mode

  // A triangle. A click on its first corner closes it.
  const { x, y } = await middleOf(map(page));
  const corners = [
    [-80, 60],
    [80, 60],
    [0, -60],
    [-80, 60],
  ];
  for (const [dx, dy] of corners) {
    await page.mouse.click(x + dx, y + dy);
    await page.waitForTimeout(500); // the map waits to tell a click from a double click
  }
  await expect(editShape).toBeEnabled();

  // "Next" goes on only when the delineation has a polygon and a name.
  await page.getByLabel("Delineation Name").fill("smoke delineation");
  await page.getByRole("button", { name: "Next" }).click();
  await expect(page.getByText("Draw a BMP facility on the map")).toBeVisible();

  await expect(editShape).toBeDisabled();
  await page.waitForTimeout(1000);
  await page.mouse.click(x, y);
  await expect(editShape).toBeEnabled();
});
