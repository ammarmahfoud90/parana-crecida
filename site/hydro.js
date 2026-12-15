// The gauge page supplies T, lang, num, shortDate and longDate.
window.hydroPanel = (() => {
  const byId = id => document.getElementById(id);
  const first = byId("hydroGauge"), second = byId("hydroCompare");
  const chart = byId("hydroChart"), cursor = byId("hydroCursor");
  const series = new Map();
  const dayMs = 86400000;
  let end, days = [], period = 180, selected, failed = false;
  let move = () => {};

  // Read the published file, including empty percentile fields and quoted names.
  function parse(csv, gauges, lastDay) {
    const rows = csv.trim().split(/\r?\n/);
    const header = rows.shift().replace(/^\uFEFF/, "").split(",");
    const cols = ["day", "series_id", "value", "unit", "percentile_for_day_of_year"].map(k => header.indexOf(k));
    if (cols.includes(-1)) throw Error("CSV schema");
    const available = new Map(gauges.filter(g => g.unit === "m").map(g => [g.series_id, g]));
    for (const row of rows) {
      const cells = row.split(/,(?=(?:[^"]*"[^"]*")*[^"]*$)/);
      const [day, id, raw, unit, pct] = cols.map(i => cells[i]);
      if (!available.has(id) || unit !== "m" || !raw?.trim() || !Number.isFinite(+raw)) continue;
      if (!/^\d{4}-\d\d-\d\d$/.test(day) || !Number.isFinite(Date.parse(day))) continue;
      if (!series.has(id)) series.set(id, { gauge: available.get(id), data: new Map() });
      const rank = pct?.trim() && +pct >= 0 && +pct <= 100 ? +pct : null;
      series.get(id).data.set(day, { level: +raw, rank });
      if (!end || day > end) end = day;
    }
    if (!series.size) throw Error("Empty series");
    if (lastDay > end) end = lastDay;
  }

  function element(tag, text, parent) {
    const el = document.createElement(tag);
    el.textContent = text;
    parent.appendChild(el);
    return el;
  }

  function svg(tag, attrs, text) {
    const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [name, value] of Object.entries(attrs)) node.setAttribute(name, value);
    if (text !== undefined) node.textContent = text;
    chart.appendChild(node);
    return node;
  }

  function active() {
    return [first.value, second.value].filter(Boolean).map(id => series.get(id));
  }

  function read(i) {
    const t = T[lang], box = byId("hydroReadout");
    selected = days[i];
    cursor.value = String(i);
    box.replaceChildren();
    element("strong", longDate(selected), box);
    const labels = [longDate(selected)];
    for (const { gauge, data } of active()) {
      const row = data.get(selected);
      const level = row ? num(row.level, "m") + " m" : t.noData;
      const rank = Number.isFinite(row?.rank) ? "P" + row.rank.toLocaleString(t.locale) : t.noData;
      const group = element("div", "", box);
      element("span", gauge.name, group);
      element("b", level, group);
      element("span", t.hydroRank + " · " + rank, group);
      if (Number.isFinite(gauge.record_max) && gauge.record_max_year) {
        element("small", t.hydroRecord + " · " + num(gauge.record_max, "m") + " m (" + gauge.record_max_year + ")", group);
      }
      labels.push([gauge.name, level, rank].join(" "));
    }
    cursor.setAttribute("aria-valuetext", labels.join(", "));
    move(i);
  }

  function draw() {
    if (!days.length) return;
    const t = T[lang], list = active(), compare = list.length === 2;
    const w = Math.max(260, Math.round(chart.parentElement.clientWidth)), h = 256;
    const x = i => 44 + i * (w - 58) / (days.length - 1);
    const paths = list.map(({data}) => days.map(day => data.get(day)?.[compare ? "rank" : "level"]));
    const g = list[0].gauge;
    const lines = compare ? [] : [[g.alert, t.hydroAlert, "#a46100"], [g.evacuation, t.hydroEvac, "#ad3433"]]
      .filter(([value]) => Number.isFinite(value));
    const values = paths[0].filter(Number.isFinite).concat(lines.map(l => l[0]));
    const low = values.length ? Math.min(...values) : 0;
    const high = values.length ? Math.max(...values) : 1;
    const pad = Math.max(.1, (high - low) / 10);
    const min = compare ? 0 : low - pad, max = compare ? 100 : high + pad;
    const y = value => 14 + (max - value) * (h - 50) / (max - min);
    const keys = byId("hydroKeys");
    keys.replaceChildren();
    chart.replaceChildren();
    chart.setAttribute("viewBox", "0 0 " + w + " " + h);
    const unit = compare ? t.hydroRank : t.hydroLevel;
    svg("title", {id:"hydroDesc"}, [unit, ...list.map(s => s.gauge.name), longDate(days[0]), longDate(end)].join(", "));
    element("strong", unit, keys);
    for (let k = 0; k <= 4; k++) {
      const tick = min + (max - min) * k / 4;
      svg("line", {x1:44, x2:w-14, y1:y(tick), y2:y(tick), stroke:"#dce7e7"});
      svg("text", {x:37, y:y(tick)+4, "text-anchor":"end"}, compare ? tick : num(tick, "m"));
    }
    const ticks = w < 500 ? 3 : 5;
    for (let k = 0; k < ticks; k++) {
      const i = Math.round(k * (days.length - 1) / (ticks - 1));
      svg("text", {x:x(i), y:h-9, "text-anchor": k === 0 ? "start" : k === ticks-1 ? "end" : "middle"}, shortDate(days[i]));
    }
    for (const [value, label, color] of lines) {
      element("span", label + " " + num(value, "m") + " m", keys).style.borderColor = color;
      svg("line", {x1:44,x2:w-14,y1:y(value),y2:y(value),stroke:color,"stroke-dasharray":"5 4"});
    }
    const points = paths.map((values, n) => {
      const color = n ? "#7544b5" : "#00796f";
      element("span", list[n].gauge.name, keys).style.borderColor = color;
      let path = "";
      values.forEach((value, i) => {
        if (!Number.isFinite(value)) return;
        const connected = Number.isFinite(values[i-1]);
        path += (connected ? "L" : "M") + x(i).toFixed(2) + " " + y(value).toFixed(2);
        if (!connected && !Number.isFinite(values[i+1])) svg("circle", {cx:x(i),cy:y(value),r:2.5,fill:color});
      });
      svg("path", {d:path,fill:"none",stroke:color,"stroke-width":2.5,"stroke-linejoin":"round","stroke-dasharray":n ? "7 3" : "none"});
      return svg("circle", {r:5,fill:color,stroke:"white","stroke-width":2});
    });
    const guide = svg("line", {y1:10,y2:h-34,stroke:"#455f67","stroke-dasharray":"3 4"});
    move = i => {
      guide.setAttribute("x1", x(i));
      guide.setAttribute("x2", x(i));
      points.forEach((dot,n) => {
        const value = paths[n][i];
        dot.setAttribute("visibility", Number.isFinite(value) ? "visible" : "hidden");
        dot.setAttribute("cx", x(i));
        if (Number.isFinite(value)) dot.setAttribute("cy", y(value));
      });
    };
    chart.onpointerdown = event => {
      const rect = chart.getBoundingClientRect();
      const fraction = ((event.clientX - rect.left) * w / rect.width - 44) / (w - 58);
      read(Math.round(Math.max(0, Math.min(1, fraction)) * (days.length - 1)));
    };
    read(days.includes(selected) ? days.indexOf(selected) : days.length - 1);
  }

  function refresh() {
    const t = T[lang];
    if (failed) { byId("hydroMessage").textContent = t.hydroError; return; }
    if (!series.size) return;
    if (first.value === second.value) second.value = "";
    for (const option of second.options) option.disabled = option.value === first.value;
    for (const button of document.querySelectorAll("[data-days]")) {
      button.setAttribute("aria-pressed", String(+button.dataset.days === period));
    }
    days = Array.from({length: period}, (_, i) =>
      new Date(Date.parse(end) - (period - i - 1) * dayMs).toISOString().slice(0, 10));
    cursor.max = String(period - 1);
    byId("hydroStart").textContent = longDate(days[0]);
    byId("hydroEnd").textContent = longDate(end);
    byId("hydroContext").textContent = second.value ? t.hydroRelative : t.hydroAbsolute;
    const csv = ["day,series_id,level_m,percentile_for_day_of_year"];
    for (const { gauge, data } of active()) {
      for (const day of days) {
        const r = data.get(day);
        csv.push([day, gauge.series_id, r?.level, r?.rank].join(","));
      }
    }
    const file = byId("downloadSeries");
    file.href = "data:text/csv;charset=utf-8," + encodeURIComponent(csv.join("\r\n"));
    file.download = "parana-" + active().map(s => s.gauge.series_id).join("-") + "-" + end + ".csv";
    draw();
  }

  first.onchange = second.onchange = refresh;
  cursor.oninput = () => read(Number(cursor.value));
  byId("hydroLatest").onclick = () => read(days.length-1);
  for (const button of document.querySelectorAll("[data-days]")) {
    button.onclick = () => { period = +button.dataset.days; refresh(); };
  }
  if ("ResizeObserver" in window) new ResizeObserver(draw).observe(chart.parentElement);
  else window.addEventListener("resize", draw);

  return {
    has: id => series.has(id),
    select(id) {
      first.value = id;
      second.value = "";
      selected = end;
      refresh();
      byId("hydro").focus();
    },
    translate: refresh,
    async load(data) {
      try {
        const response = await fetch("data/csv/river_daily.csv", {cache:"no-cache"});
        if (!response.ok) throw Error("CSV");
        parse(await response.text(), data.gauges, data.last_data_day);
      } catch {
        failed = true;
        refresh();
        return;
      }
      for (const g of data.gauges) {
        if (!series.has(g.series_id)) continue;
        for (const select of [first, second]) select.add(new Option(g.name, g.series_id));
      }
      first.value = series.has("26261") ? "26261" : first.options[0].value;
      byId("hydroMessage").hidden = true;
      byId("hydroBody").hidden = byId("downloadSeries").hidden = false;
      refresh();
      byId("list").replaceChildren(...data.gauges.map(gaugeItem));
    }
  };
})();
