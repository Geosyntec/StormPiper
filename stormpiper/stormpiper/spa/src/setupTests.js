import { cleanup } from "@testing-library/react";
import { afterEach } from "vitest";

// The app shows dates in the viewer's time zone. Tests use Tacoma's.
process.env.TZ = "America/Los_Angeles";

// jsdom lays nothing out, so every element is 0 wide and a data grid draws only its
// first three columns. Give elements a width that fits all of them.
for (const name of ["clientWidth", "offsetWidth"]) {
  Object.defineProperty(HTMLElement.prototype, name, { value: 5000 });
}

afterEach(cleanup);
