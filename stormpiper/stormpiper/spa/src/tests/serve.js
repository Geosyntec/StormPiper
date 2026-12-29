import { assert, vi } from "vitest";

// Replaces fetch with a table of responses, keyed by URL. A value is the JSON body of
// a 200, or a Response. A URL that is not in the table fails the test.
export function serve(routes) {
  const fetch = vi.fn(async (url) => {
    // `assert`, not `expect`: this check must not count as the test's own assertion.
    assert(url in routes, `the test has no response for ${url}`);
    const body = routes[url];
    return body instanceof Response ? body.clone() : Response.json(body);
  });
  vi.stubGlobal("fetch", fetch);
  return fetch;
}
