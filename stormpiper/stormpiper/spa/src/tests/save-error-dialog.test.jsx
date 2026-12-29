import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";

import { SaveErrorDialog } from "../components/base/save-error-dialog";
import refusal from "./data/scenario_refusal.json";

// ./data/scenario_refusal.json is the body of the 422 that POST /api/rest/scenario/
// gives for a retention BMP whose retained and captured percentages differ.

function renderDialog(message) {
  render(
    <SaveErrorDialog
      open={true}
      onClose={() => {}}
      title="Error Saving"
      message={message}
    />,
  );
  return [...screen.getByRole("dialog").querySelectorAll("p, span")].map(
    (line) => line.textContent.trim(),
  );
}

test.each([
  [
    "the facility model's refusal",
    refusal.detail,
    [
      "Error Saving",
      "1 validation error",
      "Assertion failed, retained must equal captured for retention BMPs",
    ],
  ],
  [
    "any other text",
    "Record not found for id=no-such-scenario",
    ["Error Saving", "Record not found for id=no-such-scenario"],
  ],
])("the dialog shows %s", (_, message, expected) => {
  expect(renderDialog(message)).toEqual(expected);
});
