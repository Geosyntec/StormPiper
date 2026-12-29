import { expect, test, vi } from "vitest";

import * as utils from "../utils/utils";

test.each([
  ["numFormatter", { value: 24912.0773400535 }, "24,900"],
  ["numFormatter", { value: 56.5864124633 }, "56.6"],
  ["numFormatter", { value: 0.0298193011 }, "0.03"],
  ["numFormatter", { value: 9.22178e-5 }, "0"],
  ["numFormatter", { value: null }, "0"],
  ["pctFormatter", { value: 91.0 }, "91.0%"],
  ["pctFormatter", { value: 49.66 }, "49.7%"],
  ["pctFormatter", { value: null }, "--"],
  [
    "strFormatter",
    { value: "bioretention_with_no_infiltration_simple" },
    "bioretention with no infiltration",
  ],
  ["strFormatter", { value: null }, " "],
  ["concFormatter", { value: 13.434257678243211, id: "TSS-mg/l" }, "13.4 mg/l"],
  ["concFormatter", { value: null, id: "TSS-mg/l" }, "0"],
  ["moneyFormatter", 450000.4, "$450,000"],
  ["moneyFormatter", null, "--"],
  ["dateFormatter", null, "--"],
  ["createDisplayName", "TSS_load_lbs_inflow", "TSS Load  (lbs inflow)"],
  ["createDisplayName", "TZn_conc_ug/l_effluent", "TZn Conc  (µg/l effluent)"],
  ["createDisplayName", "node_id", "node_id"],
])("%s(%j) gives %j", (name, value, expected) => {
  expect(utils[name](value)).toBe(expected);
});

// The two date forms the API sends. Some JavaScript engines put a narrow space
// (U+202F) before AM and PM, others a plain one.
test.each([
  ["2026-12-18 20:56:24.769931+00:00", "12/18/2026 at 12:56:24 PM PST"],
  ["2023-07-25T16:27:20.947414Z", "7/25/2023 at 9:27:20 AM PDT"],
])("dateFormatter(%j) gives %j", (value, expected) => {
  expect(utils.dateFormatter(value).replace(/\s/g, " ")).toBe(expected);
});

test.each([
  [["grey"], [128, 128, 128, 255]],
  [["firebrick"], [178, 34, 34, 255]],
  [
    ["rgb(68, 1, 84)", 0.7],
    [68, 1, 84, 179],
  ],
])("colorToList(...%j) gives %j", (args, expected) => {
  expect(utils.colorToList(...args)).toEqual(expected);
});

test.each([
  [401, "/app/scenario", ["/app"]],
  [401, "/app", []],
  [200, "/app/scenario", []],
])(
  "after a %i at %s, api_fetch sends the browser to %j",
  async (status, pathname, expected) => {
    const replace = vi.fn();
    vi.stubGlobal("location", { pathname, replace });
    vi.stubGlobal("fetch", async () => new Response("", { status }));

    const response = await utils.api_fetch("/api/rest/users/me");

    expect(response.status).toBe(status);
    expect(replace.mock.calls.flat()).toEqual(expected);
  },
);
