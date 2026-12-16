import test from "node:test";
import assert from "node:assert/strict";
import { api, needsNote, transitions, pct } from "../src/api.js";
test("workflow", () => {
  assert.deepEqual(transitions.Open, ["Assigned"]);
  assert.equal(needsNote("Resolved", "Closed"), false);
  assert.equal(needsNote("Resolved", "In Progress"), true);
  assert.equal(needsNote("In Progress", "Resolved"), true);
});
test("fractions and missing metrics", () => {
  assert.equal(pct(0.6342), "63.42%");
  assert.equal(pct(null), "—");
});
test("validation detail survives HTTP errors", async (t) => {
  t.mock.method(globalThis, "fetch", async () =>
    Response.json(
      { detail: [{ loc: ["body", "title"], msg: "required" }] },
      { status: 422 },
    ),
  );
  await assert.rejects(api("/tickets"), /title required/);
});
test("network errors surface", async (t) => {
  t.mock.method(globalThis, "fetch", async () => {
    throw Error();
  });
  await assert.rejects(api("/dashboard"), /Cannot reach/);
});
