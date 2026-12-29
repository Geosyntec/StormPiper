import { fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { expect, test, vi } from "vitest";

import ScenarioCreatePage from "../components/scenario-module/scenario-create-page";
import context from "./data/context.json";
import openapi from "./data/openapi.json";
import refusal from "./data/scenario_refusal.json";
import { serve } from "./serve";

// jsdom cannot draw the map, so the steps that need a drawing are skipped.
vi.mock("../components/scenario-module/scenario-create-map", () => ({
  default: () => null,
}));

// Names a scenario, goes to the last page of the stepper and presses
// "Create Scenario". `answer` is what POST /api/rest/scenario/ gives back.
async function createScenario(answer) {
  serve({
    "/openapi.json": openapi,
    "/api/rest/reference/context": context,
    "/api/rest/scenario/": answer,
  });
  render(
    <MemoryRouter initialEntries={["/app/create-scenario"]}>
      <Routes>
        <Route
          path="/app/create-scenario"
          element={<ScenarioCreatePage setDrawerButtonList={() => {}} />}
        />
        <Route path="/app/scenario/:id" element={<p>the new scenario</p>} />
      </Routes>
    </MemoryRouter>,
  );

  fireEvent.change(screen.getByLabelText(/Scenario Name/), {
    target: { value: "new scenario" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Next" }));
  await screen.findByLabelText(/Delineation Name/);
  fireEvent.click(screen.getByRole("button", { name: "Skip" }));
  await screen.findByText(/Draw a BMP facility/);
  fireEvent.click(screen.getByRole("button", { name: "Skip" }));
  fireEvent.click(await screen.findByText("Create Scenario"));
}

test("a scenario the API accepts opens its page", async () => {
  await createScenario({ id: "00000000-0000-4000-8000-000000000004" });

  expect(await screen.findByText("the new scenario")).toBeTruthy();
});

test("a scenario the API refuses shows what the API said", async () => {
  await createScenario(Response.json(refusal, { status: 422 }));

  const dialog = within(await screen.findByRole("dialog"));

  expect(dialog.getByText("Error Creating Scenario")).toBeTruthy();
  expect(dialog.getByText("1 validation error")).toBeTruthy();
  expect(
    dialog.getByText(
      "Assertion failed, retained must equal captured for retention BMPs",
    ),
  ).toBeTruthy();
});

test("an answer that is not JSON still shows that the scenario was not created", async () => {
  await createScenario(new Response("Internal Server Error", { status: 500 }));

  const dialog = within(await screen.findByRole("dialog"));

  expect(dialog.getByText("Error Creating Scenario")).toBeTruthy();
});
