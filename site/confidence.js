/* Archived diagnostics have their own date selector, independent of today's data. */
(() => {
  "use strict";
  const el = id => document.getElementById(id);
  const dates = el("qcDate");
  let series;
  function paint() {
    if (!series) return;
    const t = T[lang], es = lang === "es", end = dates.value;
    const rows = series.get(end);
    const number = x => num(x,1);
    const percent = x => x == null ? "—" : number(x) + " %";
    const total = rows.reduce((n,r)=>n+r.area,0);
    const start = new Date(end+"T12:00:00Z");
    start.setUTCDate(start.getUTCDate()-11);
    const label = day => new Date(day).toLocaleDateString(es?"es-AR":"en-GB",
      {timeZone:"UTC",day:"numeric",month:"short",year:"numeric"});
    for (const opt of dates.options) opt.textContent = label(opt.value);
    el("qcWindow").textContent = label(start)+" – "+label(end);
    el("qcTotal").textContent = number(total)+" km²";
    const img = el("qcRaster");
    img.alt = t.qcAlt+" · "+label(end);
    img.src = "data/confidence/"+end+".png";
    el("qcTif").href = "https://raw.githubusercontent.com/ammarmahfoud90/parana-crecida/main/docs/vh-confidence/"+end+".tif";
    el("qcRows").replaceChildren();
    el("qcBar").replaceChildren();
    rows.forEach((r,i)=>{
      const tr = document.createElement("tr"), th = document.createElement("th");
      th.scope = "row";
      th.append(document.createElement("i"),t.qcClasses[i]);
      tr.append(th);
      for(const value of [number(r.area),percent(r.coverage),percent(r.agreement)]){
        const td = document.createElement("td");
        td.textContent = value;
        tr.append(td);
      }
      el("qcRows").append(tr);
      const bar = document.createElement("span");
      bar.style.width = (100*r.area/total)+"%";
      el("qcBar").append(bar);
    });
    const sparse = rows.some(r=>r.coverage<20);
    const note = el("qcFinding");
    note.classList.toggle("sparse",sparse);
    const [low,,high] = rows;
    note.textContent = sparse ? t.qcSparse :
      es ? "En la parte comparable, Sentinel‑2 detectó agua en el "+percent(low.agreement)+" de la clase baja y en el "+percent(high.agreement)+" de la alta." :
      "Within the comparable area, Sentinel‑2 detected water in "+percent(low.agreement)+" of low-confidence detections and "+percent(high.agreement)+" of high-confidence ones.";
  }
  dates.addEventListener("change",paint);
  new MutationObserver(paint).observe(document.documentElement,{attributes:true,attributeFilter:["lang"]});
  const fail = () => { el("qcError").hidden=false; };
  el("qcRaster").onerror=fail;
  el("qcRaster").onload=()=>{el("qcError").hidden=true;};
  fetch("data/confidence/agreement.csv").then(r=>{
    if (!r.ok) throw Error(r.status);
    return r.text();
  }).then(csv=>{
    series = new Map();
    for(const line of csv.trim().split(/\r?\n/).slice(1)){
      const [end,rank,area,,,,coverage,agreement] = line.split(",");
      if(!series.has(end)) series.set(end,[]);
      series.get(end)[Number(rank)-1] = {area:+area,coverage:+coverage,agreement:agreement===""?null:+agreement};
    }
    for(const end of series.keys()) dates.add(new Option(end,end));
    dates.value="2026-05-26";
    paint();
  }).catch(()=>{ el("qcBody").hidden=true; dates.disabled=true; fail(); });
})();
