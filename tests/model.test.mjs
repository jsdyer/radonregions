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

import { ranked } from "../web/model.mjs";
test("rankings switch thresholds, respect samples and keep genuine zeroes", () => {
  const names = new Map([["ON","Ontario"]]);
  const find = changes => ranked(records,names,{query:"",province:"",minimum:0,level:"above",...changes});
  assert.equal(find({})[0].code,"4615");
  assert.equal(find({level:"high"})[0].high,Math.max(...records.map(r=>r.high)));
  assert.equal(find({query:"ontario durham"})[0].above,0);
  assert.deepEqual(find({query:"3530",minimum:96}),[]);
  assert.equal(find({query:"Dúrham",province:"ON",minimum:95}).length,1);
  assert.deepEqual(find({query:"Durham",province:"BC"}),[]);
  const extra={...records[0],code:"9999",name:"New survey region"};
  assert.equal(ranked([...records,extra],names,{query:"New survey",minimum:0,level:"above"})[0],extra);
});

test("sample ranking and alphabetic order retain the same filtered regions", () => {
  const input = { query:"", province:"ON", minimum:90, level:"high" };
  const selection = records.filter(r=>r.province==="ON" && r.tested>=90);
  const bySize = ranked(records,new Map(),{...input,order:"size"});
  const byName = ranked(records,new Map(),{...input,order:"name"});
  assert.equal(bySize[0].tested, Math.max(...selection.map(r=>r.tested)));
  assert.deepEqual(byName.map(r=>r.name),selection.map(r=>r.name).sort((a,b)=>a.localeCompare(b,"en-CA")));
  assert.deepEqual(new Set(bySize),new Set(byName));
});
