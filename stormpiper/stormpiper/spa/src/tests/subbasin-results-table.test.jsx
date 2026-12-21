import { fireEvent, render, screen } from "@testing-library/react";
import { expect, test, vi } from "vitest";

import SubbasinResultsTable from "../components/results-viewer/subbasin-results-table";
import openapi from "./data/openapi.json";
import subbasins from "./data/subbasin_wq.json";
import { serve } from "./serve";

// The app reads its result groups and fields from CSV files that the browser fetches
// on load. These rows stand in for them; the results page adds `displayName`.
const { groups, fields } = vi.hoisted(() => ({
  groups: [
    { group: "runoff", display_name: "Runoff" },
    { group: "poc_load_reduction", display_name: "Annual Load Reductions" },
  ],
  fields: [
    {
      group: "runoff",
      field: "runoff_depth_inches",
      displayName: "Runoff Depth (inches)",
    },
    {
      group: "runoff",
      field: "runoff_volume_cuft",
      displayName: "Runoff Volume (cuft)",
    },
    {
      group: "poc_load_reduction",
      field: "TSS_load_lbs_reduced",
      displayName: "TSS Load (lbs reduced)",
    },
    {
      group: "poc_load_reduction",
      field: "TSS_load_pct_reduced",
      displayName: "TSS Load (pct reduced)",
    },
  ],
}));
vi.mock("../assets/data/csv_assets", () => ({
  result_groups_csv: Promise.resolve(groups),
  result_fields_csv: Promise.resolve(fields),
}));

async function renderTable() {
  serve({
    "/openapi.json": openapi,
    "/api/rest/subbasin/wq/?epoch=1980s": subbasins,
  });
  render(<SubbasinResultsTable fieldList={fields} />);
  await screen.findByText("FL 01");
}

const headers = () =>
  screen.getAllByRole("columnheader").map((h) => h.textContent);
const cell = (id, field) =>
  document.querySelector(`[data-id="${id}"] [data-field="${field}"]`);

test("the table opens on the first group of the result groups file", async () => {
  await renderTable();

  expect(headers()).toEqual([
    "Watershed",
    "Subbasin",
    "Epoch",
    "Runoff Depth (inches)",
    "Runoff Volume (cuft)",
  ]);
});

test.each([
  ["basinname", "FLETT CREEK"],
  ["subbasin", "FL 01"],
  ["epoch", "1980s"],
  ["runoff_depth_inches", "12"],
  ["runoff_volume_cuft", "21,900,000"],
])("the first group shows %s as %j", async (field, expected) => {
  await renderTable();

  expect(cell("SB_FL_011980s", field).textContent).toBe(expected);
});

test("another group shows its own columns", async () => {
  await renderTable();

  fireEvent.click(screen.getByText("Annual Load Reductions"));
  await screen.findByText("TSS Load (lbs reduced)");

  expect(headers()).toEqual([
    "Watershed",
    "Subbasin",
    "Epoch",
    "TSS Load (lbs reduced)",
    "TSS Load (pct reduced)",
  ]);
  expect(cell("SB_FL_011980s", "TSS_load_lbs_reduced").textContent).toBe(
    "18,100",
  );
  expect(cell("SB_FL_011980s", "TSS_load_pct_reduced").textContent).toBe(
    "49.7%",
  );
});
