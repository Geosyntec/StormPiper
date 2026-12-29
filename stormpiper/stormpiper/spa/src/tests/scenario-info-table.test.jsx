import {
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { expect, test, vi } from "vitest";

import { ScenarioInfoTable } from "../components/scenario-module/scenario-info-table";
import refusal from "./data/scenario_refusal.json";
import { serve } from "./serve";

const SOLVED = "00000000-0000-4000-8000-000000000003";
const EMPTY = "00000000-0000-4000-8000-000000000000";

// Rows as the scenario page hands them over: the fields of GET /api/rest/scenario/,
// with each key of `info` copied to an `info-` key.
const scenarios = [
  {
    id: SOLVED,
    name: "tmnt scenario",
    "info-description": "Two bioretention cells and a swale on the east side",
    "info-purpose": "grant application",
    updated_by: "editor@example.com",
    time_created: "2026-12-18T20:56:24.799117Z",
    time_updated: "2026-12-18T21:10:02.000000Z",
    result_time_updated: "2023-07-25T16:27:25.953137Z",
  },
  {
    id: EMPTY,
    name: "empty scenario",
    updated_by: null,
    time_created: "2026-12-18T20:56:24.799117Z",
    time_updated: null,
    result_time_updated: null,
  },
];

function renderTable() {
  const props = { dataRefresher: vi.fn(), focusScenarioSetter: vi.fn() };
  render(
    <MemoryRouter>
      <ScenarioInfoTable data={scenarios} {...props} />
    </MemoryRouter>,
  );
  return props;
}

const row = (id) => document.querySelector(`[data-id="${id}"]`);
const cell = (id, field) => row(id).querySelector(`[data-field="${field}"]`);
const text = (element) => element.textContent.replace(/[^\S\n]/g, " ");

test("the table shows its columns", () => {
  renderTable();

  const headers = screen.getAllByRole("columnheader").map((h) => h.textContent);

  expect(headers).toEqual([
    "Name",
    "Description",
    "Purpose",
    "Updated By",
    "Results Last Solved At",
    "Actions",
  ]);
});

test.each([
  [SOLVED, "name", "tmnt scenario"],
  [
    SOLVED,
    "info-description",
    "Two bioretention cells and a swale ... view more",
  ],
  [SOLVED, "info-purpose", "grant application"],
  [SOLVED, "updated_by", "editor@example.com"],
  [SOLVED, "result_time_updated", "7/25/2023\n9:27:25 AM PDT"],
  [EMPTY, "info-description", " "],
  [EMPTY, "updated_by", ""],
  [EMPTY, "result_time_updated", ""],
])("row %s shows %s as %j", (id, field, expected) => {
  renderTable();

  expect(text(cell(id, field))).toBe(expected);
});

test("a scenario name links to its page", () => {
  renderTable();

  const link = screen.getByRole("link", { name: "tmnt scenario" });

  expect(link.getAttribute("href")).toBe(`/app/scenario/${SOLVED}`);
});

test("'view more' shows the whole description", () => {
  renderTable();

  fireEvent.click(screen.getByText("view more"));

  expect(text(cell(SOLVED, "info-description"))).toBe(
    "Two bioretention cells and a swale on the east side view less",
  );
});

test("pointing at a row focuses its scenario, until a row is selected", () => {
  const { focusScenarioSetter } = renderTable();

  fireEvent.mouseEnter(cell(SOLVED, "updated_by"));
  expect(focusScenarioSetter).toHaveBeenLastCalledWith(SOLVED);

  fireEvent.click(cell(SOLVED, "updated_by"));
  focusScenarioSetter.mockClear();
  fireEvent.mouseEnter(cell(EMPTY, "updated_by"));
  expect(focusScenarioSetter).not.toHaveBeenCalled();
});

test("clicking a row focuses its scenario, and clicking it again clears the focus", () => {
  const { focusScenarioSetter } = renderTable();

  fireEvent.click(cell(EMPTY, "updated_by"));
  expect(focusScenarioSetter).toHaveBeenLastCalledWith(EMPTY);

  fireEvent.click(cell(EMPTY, "updated_by"));
  expect(focusScenarioSetter).toHaveBeenLastCalledWith(null);

  fireEvent.click(cell(SOLVED, "updated_by"));
  expect(focusScenarioSetter).toHaveBeenLastCalledWith(SOLVED);
});

test("delete asks first, then deletes the scenario and refreshes", async () => {
  const fetch = serve({
    [`/api/rest/scenario/${SOLVED}`]: new Response(null, { status: 204 }),
  });
  const { dataRefresher } = renderTable();

  fireEvent.click(
    within(row(SOLVED)).getByRole("menuitem", { name: "Delete Entry" }),
  );
  const dialog = screen.getByRole("presentation");
  expect(dialog.textContent).toContain(
    "Are you sure you want to delete this scenario?tmnt scenario",
  );
  expect(fetch).not.toHaveBeenCalled();

  fireEvent.click(screen.getByRole("button", { name: "Confirm Delete" }));
  await waitFor(() => expect(dataRefresher).toHaveBeenCalled());

  expect(fetch.mock.calls).toEqual([
    [`/api/rest/scenario/${SOLVED}`, { method: "delete" }],
  ]);
  expect(row(SOLVED)).toBeNull();
});

test("copy posts the scenario again as JSON, with '(copy)' in its name", async () => {
  const fetch = serve({ "/api/rest/scenario/": { id: "a-new-id" } });
  const { dataRefresher } = renderTable();

  fireEvent.click(
    within(row(EMPTY)).getByRole("menuitem", { name: "Copy Entry" }),
  );
  await waitFor(() => expect(dataRefresher).toHaveBeenCalled());

  const [url, request] = fetch.mock.calls[0];
  expect(url).toBe("/api/rest/scenario/");
  expect(request.method).toBe("POST");
  expect(request.headers["Content-type"]).toBe("application/json");
  expect(JSON.parse(request.body).name).toBe("empty scenario (copy)");
});

test("a copy the API refuses shows what the API said", async () => {
  serve({ "/api/rest/scenario/": Response.json(refusal, { status: 422 }) });
  renderTable();

  fireEvent.click(
    within(row(EMPTY)).getByRole("menuitem", { name: "Copy Entry" }),
  );
  const dialog = within(await screen.findByRole("dialog"));

  expect(dialog.getByText("Error Copying Scenario")).toBeTruthy();
  expect(dialog.getByText("1 validation error")).toBeTruthy();
  expect(
    dialog.getByText(
      "Assertion failed, retained must equal captured for retention BMPs",
    ),
  ).toBeTruthy();
});
