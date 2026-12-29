import { fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { expect, test, vi } from "vitest";

import ScenarioDetailPage from "../components/scenario-module/scenario-detail-page";
import refusal from "./data/scenario_refusal.json";
import { serve } from "./serve";

// jsdom cannot draw the map.
vi.mock("../components/scenario-module/scenario-create-map", () => ({
  default: () => null,
}));

const URL = "/api/rest/scenario/00000000-0000-4000-8000-000000000000";

// GET /api/rest/scenario/{id} for the seeded scenario that has no input.
const scenario = {
  id: "00000000-0000-4000-8000-000000000000",
  name: "empty scenario",
  info: null,
  input: null,
  structural_tmnt: null,
  structural_tmnt_result: null,
  delin_load: null,
  input_time_updated: null,
  result_time_updated: null,
};

test("a refused save shows what the API said", async () => {
  serve({ [URL]: scenario });
  render(
    <MemoryRouter
      initialEntries={["/app/scenario/00000000-0000-4000-8000-000000000000"]}
    >
      <Routes>
        <Route
          path="/app/scenario/:id"
          element={<ScenarioDetailPage setDrawerButtonList={() => {}} />}
        />
      </Routes>
    </MemoryRouter>,
  );
  await screen.findByDisplayValue("empty scenario");

  serve({ [URL]: Response.json(refusal, { status: 422 }) });
  fireEvent.click(screen.getByRole("button", { name: "Edit" }));
  fireEvent.click(await screen.findByRole("button", { name: "Save" }));
  const dialog = within(await screen.findByRole("dialog"));

  expect(
    dialog.getByText(
      "Assertion failed, retained must equal captured for retention BMPs",
    ),
  ).toBeTruthy();
  expect(dialog.getByText("1 validation error")).toBeTruthy();
  expect(dialog.getByText("Error Saving Scenario")).toBeTruthy();
});
