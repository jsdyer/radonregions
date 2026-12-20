export const brief = (region) =>
  region.name.replace(/ Health Service Delivery Area$/, "");
export const pct = (value) => value.toFixed(1) + "%";
export function difference(a, b) {
  return Math.round(Math.abs(a.above - b.above) * 10) / 10;
}
export function summary(a, b) {
  return (
    brief(a) +
    " reported " +
    pct(a.above) +
    " of " +
    a.tested +
    " tested homes above 200 Bq/m³. In " +
    brief(b) +
    ", the figure was " +
    pct(b.above) +
    " of " +
    b.tested +
    ". The gap was " +
    difference(a, b).toFixed(1) +
    " percentage points."
  );
}
export function profile(region) {
  const slug = brief(region)
    .normalize("NFKD")
    .replace(/\p{M}/gu, "")
    .replace(/[^\x00-\x7f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
  return "results/" + slug + "-" + region.code + "/";
}

const normal = (s) => s.normalize("NFKD").replace(/\p{M}/gu, "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
export function ranked(records, names, {query, province, minimum, level, order = "share"}) {
  const terms = normal(query).split(" ");
  return records.filter(r => {
    const text = normal([r.name, r.province, names.get(r.province), r.code].join(" "));
    return (!province || r.province === province) && r.tested >= minimum &&
      terms.every(word => text.includes(word));
  }).sort((a,b) => {
    const key = order==="size" ? "tested" : level;
    return (order==="name" ? 0 : b[key]-a[key]) || a.name.localeCompare(b.name, "en-CA");
  });
}
