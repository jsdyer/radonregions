import { brief, pct, profile, summary, ranked } from "./model.mjs?v=strata";
const el = (id) => document.getElementById(id);
const cell = (tag, text) => {
  const n = document.createElement(tag);
  n.textContent = text;
  return n;
};
async function start() {
  const response = await fetch("./data/catalogue.json");
  if (!response.ok) throw Error();
  const { records, people_above_200_pct: people } = await response.json();
  const lookup = new Map(records.map((r) => [r.code, r]));
  const keys = ["tested", "below", "mid", "high", "above", "csv_n", "censored"];
  const names = new Map(Array.from(el("province").options, o => [o.value,o.textContent]));
  const rows = new Map(Array.from(el("ranked").children, li => [li.dataset.code,li]));
  const limit = Number(el("regions").dataset.limit);
  let expanded = false;
  function sample(r) {
    const card = cell("article","");
    card.className = "sample";
    const value = cell("strong",pct(r.above));
    value.className = "metric";
    const track = cell("span","");
    track.className = "track";
    track.setAttribute("aria-hidden","true");
    const bar = cell("i","");
    bar.style.width = r.above+"%";
    track.append(bar);
    const highTrack = cell("span","");
    highTrack.className = "track high-track";
    highTrack.setAttribute("aria-hidden","true");
    const highBar = cell("i","");
    highBar.style.width = r.high+"%";
    highTrack.append(highBar);
    const context = cell("p",names.get(r.province)+" · "+pct(people[r.province])+
      " of residents were estimated to live in homes above 200 Bq/m³.");
    context.className = "weighted";
    card.append(cell("h3",brief(r)+" · "+r.province),value," above 200 Bq/m³",track,
      cell("strong",pct(r.high))," above 600 Bq/m³",highTrack,
      cell("span",r.tested+" homes tested"),context);
    return card;
  }
  function draw() {
    el("against").textContent="Compare puts your choice alongside "+brief(lookup.get(el("a").value))+".";
    el("against").hidden=false;
    const level = el("level").value;
    const invalid = !el("minimum").validity.valid;
    const matched = invalid ? [] : ranked(records,names,{
      query:el("find").value, province:el("province").value,
      minimum:Number(el("minimum").value), level, order:el("order").value
    });
    const shown = expanded ? matched : matched.slice(0,limit);
    el("found").textContent = invalid ? "Enter a whole number of homes, starting at zero." :
      !matched.length ? "No matching regions. Try fewer words or reset the filters." :
      "Share above "+(level==="above"?"200":"600")+" Bq/m³ · "+shown.length+" of "+matched.length+" matching regions";
    el("ranked").replaceChildren(...shown.map(r=>{
      const row = rows.get(r.code);
      row.hidden = false;
      row.querySelector("strong").textContent = pct(r[level]);
      row.querySelector("i").style.width = r[level]+"%";
      const button = row.querySelector("button");
      button.hidden = false;
      button.setAttribute("aria-label","Compare "+brief(r)+" ("+r.province+") with "+brief(lookup.get(el("a").value===r.code ? el("b").value : el("a").value)));
      return row;
    }));
    el("more").hidden = matched.length<=limit;
    el("more").textContent = expanded ? "Show first "+limit : "Show all "+matched.length+" matches";
    el("more").setAttribute("aria-expanded",String(expanded));
  }
  function show() {
    const pair = ["a", "b"].map((id) => lookup.get(el(id).value));
    el("pair").textContent = pair.map(brief).join(" and ");
    el("summary").textContent =
      pair[0] === pair[1]
        ? "Both selections refer to the same region. Choose another region to compare its survey results."
        : summary(...pair);
    el("samples").replaceChildren(...Array.from(new Set(pair),sample));
    const query = new URLSearchParams({a:pair[0].code,b:pair[1].code});
    el("share").href="?"+query+"#compare";
    draw();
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
  const defaults = [el("a").value,el("b").value];
  function restore() {
    const params = new URLSearchParams(location.search);
    ["a","b"].forEach((id,i)=>{el(id).value=lookup.has(params.get(id)) ? params.get(id) : defaults[i];});
    show();
  }
  function compare(scroll) {
    show();
    const u = new URL(el("share").href);
    if (location.href!==u.href) history.pushState(null,"",u);
    if (scroll) el("compare").focus();
  }
  el("swap").addEventListener("click",()=>{
    const first=el("a").value;
    el("a").value=el("b").value;
    el("b").value=first;
    compare(false);
  });
  el("compare-form").addEventListener("submit", e=>{e.preventDefault();compare(false);});
  for(const id of ["a","b"]) el(id).addEventListener("change",()=>compare(false));
  el("filters").addEventListener("input",()=>{expanded=false;draw();});
  el("reset").onclick=()=>{
    for(const id of ["find","province","minimum"]) el(id).value="";
    el("level").value="above";
    el("order").value="share";
    expanded=false;
    draw();
    el("find").focus();
  };
  el("more").onclick=()=>{
    expanded=!expanded;
    draw();
    const index=expanded ? limit : 0;
    el("ranked").children[index]?.querySelector("a").focus();
  };
  el("ranked").addEventListener("click",e=>{
    if (!e.target.closest("button")) return;
    const code=e.target.closest("li").dataset.code;
    if (el("a").value!==code) el("b").value=el("a").value;
    el("a").value=code;
    compare(true);
  });
  window.addEventListener("popstate",restore);
  restore();
  el("filters").hidden=false;
  el("compare-form").hidden=false;
  el("share").hidden=false;
  if (location.hash==="#compare" || (!location.hash && new URLSearchParams(location.search).has("a"))) el("compare").scrollIntoView();
}
start().catch(() => {
  el("summary").append(
    " The full comparison could not load. Browse the saved regional profiles below.",
  );
});
