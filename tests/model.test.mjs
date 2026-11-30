import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { difference, profile, summary } from "../web/model.mjs";
const { records } = JSON.parse(
  readFileSync(new URL("../web/data/catalogue.json", import.meta.url)),
);
test("compares raw regional shares using percentage points", () => {
  const a = records.find((x) => x.code === "5913"),
    b = records.find((x) => x.code === "5921");
  assert.equal(difference(a, b), 14.4);
  assert.match(summary(a, b), /109 tested homes/);
  assert.equal(profile(b), "results/fraser-east-5921/");
});
test("all reported profiles have distinct usable paths", () => {
  const urls = records.map(profile);
  assert.equal(new Set(urls).size, records.length);
  for (const url of urls) assert.match(url, /^results\/[a-z0-9-]+-\d{4}\/$/);
});
