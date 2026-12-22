import { fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { expect, test } from "vitest";

import { BMPDetailForm } from "../components/bmp-detail-page/bmp-detail-form";
import context from "./data/context.json";
import openapi from "./data/openapi.json";
import facilities from "./data/tmnt_facility.json";
import { serve } from "./serve";

// The files in ./data are responses of the seeded test database, cut down to the
// fields these tests use.
const facility = facilities.find((f) => f.node_id === "SWFA-100018");

// What PATCH /api/rest/tmnt_attr/{node_id} answers when the facility model refuses
// the values: the model's error text on one line.
const refusal = {
  detail:
    "1 validation error for SimpleTmntFacility captured_pct   Assertion failed, Error: This value must be a number between 0.0 - 100.0. [type=assertion_error, input_value=850, input_type=int]     For further information visit https://errors.pydantic.dev/2.12/v/assertion_error",
};

async function renderForm(patchResponse) {
  const fetch = serve({
    "/openapi.json": openapi,
    "/api/rest/reference/context": context,
    "/api/rest/tmnt_facility/SWFA-100018": facility,
    "/api/rest/tmnt_attr/SWFA-100018": patchResponse,
  });
  render(
    <MemoryRouter initialEntries={["/app/bmp-detail/SWFA-100018"]}>
      <Routes>
        <Route path="/app/bmp-detail/:id" element={<BMPDetailForm />} />
      </Routes>
    </MemoryRouter>,
  );
  await screen.findByText("SWFA-100018 Facility Details");
  return fetch;
}

function saveCapturedPct(value) {
  const input = screen.getByLabelText(/Captured Pct/);
  fireEvent.click(input);
  fireEvent.change(input, { target: { value } });
  fireEvent.click(screen.getByRole("button", { name: "Save" }));
}

test.each([
  ["Captured Pct", "91"],
  ["Retained Pct", "0"],
  ["Capital Cost", ""],
])("the form opens with %s set to %j", async (label, expected) => {
  await renderForm(facility);

  expect(screen.getByLabelText(label).value).toBe(expected);
});

test("a save sends the form to the API as JSON", async () => {
  const fetch = await renderForm(facility);

  saveCapturedPct("85");
  await screen.findByText("BMP Updated");

  const [url, request] = fetch.mock.calls.at(-1);
  expect(url).toBe("/api/rest/tmnt_attr/SWFA-100018");
  expect(request.method).toBe("PATCH");
  expect(request.headers["Content-type"]).toBe("application/json");
  expect(JSON.parse(request.body)).toMatchObject({
    node_id: "SWFA-100018",
    facility_type: "bioretention_with_no_infiltration_simple",
    captured_pct: "85",
    retained_pct: 0,
    capital_cost: null,
  });
});

test("a refused save shows what the facility model said", async () => {
  await renderForm(Response.json(refusal, { status: 422 }));

  saveCapturedPct("850");
  const dialog = within(await screen.findByRole("dialog"));

  expect(dialog.getByText("Error Saving BMP")).toBeTruthy();
  expect(dialog.getByText("1 validation error")).toBeTruthy();
  expect(
    dialog.getByText(
      "captured_pct Assertion failed, Error: This value must be a number between 0.0 - 100.0.",
    ),
  ).toBeTruthy();
});
