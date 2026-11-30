import { brief, pct, profile, summary } from "./model.mjs";
const el = (id) => document.getElementById(id);
const cell = (tag, text) => {
  const n = document.createElement(tag);
  n.textContent = text;
  return n;
};
async function start() {
  const response = await fetch("./data/catalogue.json");
  if (!response.ok) throw Error();
  const { records } = await response.json();
  const lookup = new Map(records.map((r) => [r.code, r]));
  const keys = ["tested", "below", "mid", "high", "above", "csv_n", "censored"];
  function show() {
    const pair = ["a", "b"].map((id) => lookup.get(el(id).value));
    el("pair").textContent = pair.map(brief).join(" and ");
    el("summary").textContent =
      pair[0] === pair[1]
        ? "Both selections refer to the same region. Choose another region to compare its survey results."
        : summary(...pair);
    const head = el("bands").querySelector("thead tr");
    head.replaceChildren(
      ...["Measurement", ...pair.map(brief)].map((v) => {
        const c = cell("th", v);
        c.scope = "col";
        return c;
      }),
    );
    el("bands")
      .querySelectorAll("tbody tr")
      .forEach((row, i) => {
        const key = keys[i];
        while (row.children.length > 1) row.lastElementChild.remove();
        row.append(
          ...pair.map((r) =>
            cell(
              "td",
              ["tested", "csv_n", "censored"].includes(key)
                ? r[key]
                : pct(r[key]),
            ),
          ),
        );
      });
    const links = el("profile-links");
    links.replaceChildren();
    for (const r of new Set(pair)) {
      if (links.childNodes.length) links.append(" · ");
      const a = cell("a", brief(r) + " survey profile");
      a.href = profile(r);
      links.append(a);
    }
  }
  const params = new URLSearchParams(location.search);
  for (const id of ["a", "b"])
    if (lookup.has(params.get(id))) el(id).value = params.get(id);
  show();
  el("compare-form").addEventListener("submit", (e) => {
    e.preventDefault();
    show();
    const u = new URL(location.href);
    u.search = new URLSearchParams({ a: el("a").value, b: el("b").value });
    history.replaceState(null, "", u);
  });
}
start().catch(() => {
  el("summary").append(
    " The full comparison could not load. Browse the saved regional profiles below.",
  );
});
