import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { expect, test } from "vitest";

import FacilityResultsTable from "../components/results-viewer/facility-results-table";
import openapi from "./data/openapi.json";
import results from "./data/results_tmnt_facility.json";
import facilities from "./data/tmnt_facility.json";
import { serve } from "./serve";

// The files in ./data are responses of the seeded test database, cut down to the
// fields these tests use.

async function renderTable() {
  serve({
    "/openapi.json": openapi,
    "/api/rest/results/?ntype=tmnt_facility&epoch=1980s": results,
    "/api/rest/tmnt_facility/": facilities,
    "/api/rest/results/is_dirty": {
      is_dirty: false,
      last_updated: "2026-12-18 20:56:24.769931+00:00",
    },
  });
  render(
    <MemoryRouter>
      <FacilityResultsTable />
    </MemoryRouter>,
  );
  await screen.findByRole("grid");
}

const headers = () =>
  screen.getAllByRole("columnheader").map((h) => h.textContent);
const rows = () =>
  [...document.querySelectorAll("[role=row][data-id]")].map(
    (r) => r.dataset.id,
  );
const cell = (id, field) =>
  document.querySelector(`[data-id="${id}"] [data-field="${field}"]`);

test("the table opens on the overview columns", async () => {
  await renderTable();

  expect(headers()).toEqual([
    "Facility ID",
    "Watershed",
    "Subbasin",
    "Epoch",
    "Facility Type (Tacoma GIS)",
    "Facility Type (Modeled)",
    "Modeling Approach",
    "Captured Pct",
    "Treated Pct",
    "Retained Pct",
    "Bypassed Pct",
  ]);
});

test("the rows are in subbasin and facility order", async () => {
  await renderTable();

  expect(rows()).toEqual([
    "SWFA-1000181980s",
    "SWFA-1000191980s",
    "SWFA-1000261980s",
  ]);
});

test.each([
  ["node_id", "SWFA-100018"],
  ["basinname", "FOSS WATERWAY"],
  ["subbasin", "FS 05"],
  ["epoch", "1980s"],
  ["facilitytype", "Bioretention"],
  ["facility_type", "bioretention with no infiltration"],
  ["node_type", "simple facility"],
  ["captured_pct", "91.0%"],
  ["retained_pct", "0.0%"],
  ["bypassed_pct", "9.0%"],
])("the overview shows %s as %j", async (field, expected) => {
  await renderTable();

  expect(cell("SWFA-1000181980s", field).textContent).toBe(expected);
});

test("a facility ID links to the facility's page", async () => {
  await renderTable();

  const link = screen.getByRole("link", { name: "SWFA-100018" });

  expect(link.getAttribute("href")).toBe("/app/bmp-detail/SWFA-100018");
});

test("'Pollutant Load' shows the load columns", async () => {
  await renderTable();

  fireEvent.click(screen.getByText("Pollutant Load"));

  expect(headers().slice(0, 6)).toEqual([
    "Facility ID",
    "Watershed",
    "Subbasin",
    "Epoch",
    "TSS Load  (lbs inflow)",
    "TSS Load  (lbs removed)",
  ]);
  expect(cell("SWFA-1000181980s", "TSS_load_lbs_inflow").textContent).toBe(
    "56.6",
  );
});

test("the time of the last results update is shown", async () => {
  await renderTable();

  const line = await screen.findByText(/12\/18\/2026/);

  expect(line.textContent.replace(/\s/g, " ").trim()).toBe(
    "Results Last Updated: 12/18/2026 at 12:56:24 PM PST",
  );
});
