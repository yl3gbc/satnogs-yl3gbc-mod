"use strict";

const state = {
  local: null,
  signalLog: {enabled:false, available:false, rows:[]},
  stationId: "2729",
  selectedRows: [],
  saved: [],
  activeLayer: "monitor",
  chartMode: "snr",
  lang: "lv",
  translations: {},
  fallbackTranslations: {},
  localeCache: {},
  remote: null,
};

const el = (id) => document.getElementById(id);

const CHART_MODES = {
  snr: {
    title: "chart_title_snr",
    empty: "chart_empty_snr",
  },
  rf: {
    title: "chart_title_rf",
    empty: "chart_empty_rf",
  },
  packets: {
    title: "chart_title_packets",
    empty: "chart_empty_packets",
  },
  status: {
    title: "chart_title_status",
    empty: "chart_empty_status",
  },
  elevation: {
    title: "chart_title_elevation",
    empty: "chart_empty_elevation",
  },
};


function packetCountFromObservation(row) {
  const keys = [
    "packet_count",
    "packets",
    "decoded_packets",
    "decoded_packet_count",
    "decoded_data_count",
    "demoddata_count",
    "data_count",
    "frame_count",
    "frames"
  ];

  for (const key of keys) {
    const value = row?.[key];

    if (Array.isArray(value)) {
      return value.length;
    }

    if (typeof value === "number" && Number.isFinite(value)) {
      return Math.max(0, Math.trunc(value));
    }

    if (
      typeof value === "string" &&
      /^\d+$/.test(value.trim())
    ) {
      return Number(value.trim());
    }

    if (value && typeof value === "object") {
      for (const nestedKey of ["count", "total", "length"]) {
        const nested = value[nestedKey];

        if (
          typeof nested === "number" &&
          Number.isFinite(nested)
        ) {
          return Math.max(0, Math.trunc(nested));
        }
      }
    }
  }

  if (Array.isArray(row?.data)) {
    return row.data.length;
  }

  if (Array.isArray(row?.demoddata)) {
    return row.demoddata.length;
  }

  return null;
}


function normalizeObservationStatus(row) {
  const raw = String(
    observationValue(
      row,
      ["status", "vetted_status", "rating"],
      ""
    )
  ).trim().toLowerCase();

  if (raw.includes("good")) {
    return "GOOD";
  }

  if (raw.includes("bad")) {
    return "BAD";
  }

  if (
    raw.includes("unknown") ||
    raw.includes("unvetted") ||
    raw.includes("undetermined")
  ) {
    return "UNKNOWN";
  }

  return raw ? raw.toUpperCase() : "UNKNOWN";
}


function completedObservationRows(rows) {
  const now = Date.now();

  return (rows || []).filter((row) => {
    const endRaw = observationValue(
      row,
      ["end", "end_time"],
      ""
    );

    if (!endRaw) {
      return true;
    }

    const end = new Date(endRaw).getTime();

    return Number.isNaN(end) || end <= now;
  });
}


function prepareChartCanvas() {
  const canvas = el("snr-chart");
  const empty = el("chart-empty");

  if (!canvas || !empty) {
    return null;
  }

  empty.classList.add("hidden");
  canvas.classList.remove("hidden");

  const rect = canvas.getBoundingClientRect();

  const width = Math.max(
    320,
    Math.floor(rect.width || 760)
  );

  const height = Math.max(
    230,
    Math.floor(rect.height || 260)
  );

  const dpr = Math.max(
    1,
    window.devicePixelRatio || 1
  );

  canvas.width = Math.floor(width * dpr);
  canvas.height = Math.floor(height * dpr);

  const ctx = canvas.getContext("2d");

  ctx.setTransform(
    dpr,
    0,
    0,
    dpr,
    0,
    0
  );

  ctx.clearRect(
    0,
    0,
    width,
    height
  );

  const styles =
    getComputedStyle(document.documentElement);

  return {
    canvas,
    ctx,
    width,
    height,
    accent:
      styles.getPropertyValue("--cyan").trim() ||
      "#3ee9da",
    text:
      styles.getPropertyValue("--text").trim() ||
      "#d8edf2",
    muted: "#7896a4",
    grid: "rgba(120,150,164,.18)"
  };
}


function showChartEmpty(key) {
  const canvas = el("snr-chart");
  const empty = el("chart-empty");

  if (canvas) {
    canvas.classList.add("hidden");
  }

  if (empty) {
    empty.textContent = t(key);
    empty.classList.remove("hidden");
  }
}


function drawBarChart(
  items,
  valueKey,
  labelKey
) {
  const chart = prepareChartCanvas();

  if (!chart) {
    return;
  }

  const {
    ctx,
    width,
    height,
    accent,
    text,
    muted,
    grid
  } = chart;

  const margin = {
    top: 24,
    right: 20,
    bottom: 58,
    left: 46
  };

  const plotW =
    width -
    margin.left -
    margin.right;

  const plotH =
    height -
    margin.top -
    margin.bottom;

  const values =
    items.map(
      (item) =>
        Number(item[valueKey]) || 0
    );

  const maxValue =
    Math.max(1, ...values);

  ctx.font =
    "11px system-ui, sans-serif";

  ctx.textBaseline =
    "middle";

  ctx.strokeStyle =
    grid;

  ctx.fillStyle =
    muted;

  ctx.lineWidth = 1;

  for (
    let step = 0;
    step <= 4;
    step += 1
  ) {
    const y =
      margin.top +
      (plotH * step) / 4;

    const value =
      Math.round(
        maxValue *
        (1 - step / 4)
      );

    ctx.beginPath();

    ctx.moveTo(
      margin.left,
      y
    );

    ctx.lineTo(
      width - margin.right,
      y
    );

    ctx.stroke();

    ctx.textAlign = "right";

    ctx.fillText(
      String(value),
      margin.left - 8,
      y
    );
  }

  const slot =
    plotW /
    Math.max(
      items.length,
      1
    );

  const barWidth =
    Math.max(
      8,
      Math.min(
        42,
        slot * 0.58
      )
    );

  items.forEach(
    (item, index) => {
      const value =
        Number(item[valueKey]) || 0;

      const barH =
        (value / maxValue) *
        plotH;

      const x =
        margin.left +
        slot * index +
        (slot - barWidth) / 2;

      const y =
        margin.top +
        plotH -
        barH;

      ctx.fillStyle =
        accent;

      ctx.fillRect(
        x,
        y,
        barWidth,
        barH
      );

      ctx.fillStyle =
        text;

      ctx.textAlign =
        "center";

      ctx.fillText(
        String(value),
        x + barWidth / 2,
        Math.max(
          margin.top + 8,
          y - 10
        )
      );

      ctx.save();

      ctx.translate(
        x + barWidth / 2,
        margin.top +
        plotH +
        12
      );

      ctx.rotate(-0.42);

      ctx.fillStyle =
        muted;

      ctx.textAlign =
        "right";

      const label =
        String(
          item[labelKey] ?? "—"
        );

      ctx.fillText(
        label.length > 18
          ? `${label.slice(0, 17)}…`
          : label,
        0,
        0
      );

      ctx.restore();
    }
  );
}


function drawStatusChart(rows) {
  const completed =
    completedObservationRows(rows);

  if (!completed.length) {
    showChartEmpty(
      "chart_status_empty"
    );

    return;
  }

  const counts = {
    GOOD: 0,
    BAD: 0,
    UNKNOWN: 0
  };

  for (const row of completed) {
    const status =
      normalizeObservationStatus(row);

    if (status === "GOOD") {
      counts.GOOD += 1;
    } else if (status === "BAD") {
      counts.BAD += 1;
    } else {
      counts.UNKNOWN += 1;
    }
  }

  drawBarChart(
    [
      {
        label: "GOOD",
        value: counts.GOOD
      },
      {
        label: "BAD",
        value: counts.BAD
      },
      {
        label: "UNKNOWN",
        value: counts.UNKNOWN
      }
    ],
    "value",
    "label"
  );
}


function drawPacketsChart(rows) {
  const items =
    completedObservationRows(rows)
      .map((row) => ({
        row,
        packets:
          packetCountFromObservation(row)
      }))
      .filter(
        (item) =>
          item.packets !== null
      )
      .slice(0, 12)
      .reverse()
      .map((item) => ({
        label:
          satelliteFromObservation(
            item.row
          ),
        value:
          item.packets
      }));

  if (!items.length) {
    showChartEmpty(
      "chart_packets_unavailable"
    );

    return;
  }

  drawBarChart(
    items,
    "value",
    "label"
  );
}


function drawElevationChart(rows) {
  const items =
    completedObservationRows(rows)
      .map((row) => ({
        row,
        elevation: Number(
          observationValue(row, ["max_altitude"], NaN)
        )
      }))
      .filter((item) => Number.isFinite(item.elevation))
      .slice(0, 12)
      .reverse()
      .map((item) => ({
        label: satelliteFromObservation(item.row),
        value: item.elevation
      }));

  if (!items.length) {
    showChartEmpty("chart_empty_elevation");
    return;
  }

  drawBarChart(items, "value", "label");
}


function drawRfChart(rows) {
  const items=completedObservationRows(rows).map(row=>({
    row,log:signalLogForObservation(row)
  })).filter(x=>x.log).map(x=>({
    label:satelliteFromObservation(x.row),
    signal:Number.parseFloat(x.log.signal),
    noise:Number.parseFloat(x.log.noise)
  })).filter(x=>
    Number.isFinite(x.signal) &&
    Number.isFinite(x.noise)
  ).slice(0,12).reverse();

  if(!items.length){
    showChartEmpty("chart_empty_rf");
    return;
  }

  const c=prepareChartCanvas();
  if(!c)return;

  const {ctx,width,height,accent,text,muted,grid}=c;
  const q={top:24,right:20,bottom:58,left:54};
  const w=width-q.left-q.right;
  const h=height-q.top-q.bottom;

  const values=items.flatMap(x=>[x.signal,x.noise]);
  let lo=Math.min(...values);
  let hi=Math.max(...values);

  if(lo===hi){lo-=1;hi+=1;}
  const pad=(hi-lo)*0.12;
  lo-=pad; hi+=pad;

  const X=i=>q.left+w*i/Math.max(items.length-1,1);
  const Y=v=>q.top+(hi-v)*h/(hi-lo);

  ctx.font="11px system-ui,sans-serif";
  ctx.textBaseline="middle";

  for(let n=0;n<=4;n++){
    const y=q.top+h*n/4;
    const v=hi-(hi-lo)*n/4;
    ctx.strokeStyle=grid;
    ctx.beginPath();
    ctx.moveTo(q.left,y);
    ctx.lineTo(width-q.right,y);
    ctx.stroke();
    ctx.fillStyle=muted;
    ctx.textAlign="right";
    ctx.fillText(v.toFixed(1),q.left-8,y);
  }

  for(const [key,color] of [
    ["signal",accent],
    ["noise",text]
  ]){
    ctx.strokeStyle=color;
    ctx.lineWidth=2;
    ctx.beginPath();
    items.forEach((x,i)=>{
      const a=X(i),b=Y(x[key]);
      i ? ctx.lineTo(a,b) : ctx.moveTo(a,b);
    });
    ctx.stroke();

    items.forEach((x,i)=>{
      ctx.fillStyle=color;
      ctx.beginPath();
      ctx.arc(X(i),Y(x[key]),3,0,Math.PI*2);
      ctx.fill();
    });
  }
}

function drawSnrChart(rows) {
  const items=completedObservationRows(rows).map(row=>({
    row,log:signalLogForObservation(row)
  })).filter(x=>x.log).map(x=>({
    label:satelliteFromObservation(x.row),
    value:Number.parseFloat(x.log["SNR_burst(P95)"])
  })).filter(x=>Number.isFinite(x.value)).slice(0,12).reverse();
  if(!items.length){showChartEmpty("chart_empty_snr");return;}
  const c=prepareChartCanvas(); if(!c)return;
  const {ctx,width,height,accent,text,muted,grid}=c;
  const q={top:24,right:20,bottom:58,left:50};
  const w=width-q.left-q.right,h=height-q.top-q.bottom;
  let lo=Math.min(...items.map(x=>x.value));
  let hi=Math.max(...items.map(x=>x.value));
  if(lo===hi){lo-=1;hi+=1;}
  const pad=(hi-lo)*0.12; lo-=pad; hi+=pad;
  const X=i=>q.left+w*i/Math.max(items.length-1,1);
  const Y=v=>q.top+(hi-v)*h/(hi-lo);
  ctx.font="11px system-ui,sans-serif";ctx.textBaseline="middle";
  for(let n=0;n<=4;n++){const y=q.top+h*n/4,v=hi-(hi-lo)*n/4;
    ctx.strokeStyle=grid;ctx.beginPath();ctx.moveTo(q.left,y);ctx.lineTo(width-q.right,y);ctx.stroke();
    ctx.fillStyle=muted;ctx.textAlign="right";ctx.fillText(v.toFixed(1),q.left-8,y);}
  ctx.strokeStyle=accent;ctx.lineWidth=2;ctx.beginPath();
  items.forEach((x,i)=>{const a=X(i),b=Y(x.value);i?ctx.lineTo(a,b):ctx.moveTo(a,b);});ctx.stroke();
  items.forEach((x,i)=>{const a=X(i),b=Y(x.value);ctx.fillStyle=accent;ctx.beginPath();ctx.arc(a,b,3,0,Math.PI*2);ctx.fill();
    ctx.fillStyle=text;ctx.textAlign="center";ctx.fillText(x.value.toFixed(1),a,b-12);});
}

function renderActiveChart(
  rows = state.selectedRows
) {
  const config =
    CHART_MODES[
      state.chartMode
    ] ||
    CHART_MODES.snr;

  const title =
    el("chart-title");

  if (title) {
    title.textContent =
      t(config.title);
  }

  if (state.chartMode === "snr") {
    drawSnrChart(rows);
    return;
  }

  if (state.chartMode === "rf") {
    drawRfChart(rows);
    return;
  }

  if (
    state.chartMode ===
    "status"
  ) {
    drawStatusChart(rows);
    return;
  }

  if (
    state.chartMode ===
    "packets"
  ) {
    drawPacketsChart(rows);
    return;
  }

  if (state.chartMode === "elevation") {
    drawElevationChart(rows);
    return;
  }

  showChartEmpty(
    config.empty
  );
}

function selectChartMode(mode) {
  if (!Object.hasOwn(CHART_MODES, mode)) {
    mode = "snr";
  }

  state.chartMode = mode;

  for (
    const button of
    document.querySelectorAll("[data-chart]")
  ) {
    button.classList.toggle(
      "active",
      button.dataset.chart === mode
    );
  }

  renderActiveChart(
    state.selectedRows
  );
}


const LANGUAGE_LOCALES = {
  lv:"lv-LV", lt:"lt-LT", et:"et-EE", uk:"uk-UA", en:"en-GB",
  pl:"pl-PL", it:"it-IT", es:"es-ES", el:"el-GR", ru:"ru-RU",
};

function formatTranslation(text, values = {}) {
  let result = String(text ?? "");
  for (const [key, value] of Object.entries(values)) {
    result = result.replaceAll(`{${key}}`, String(value));
  }
  return result;
}

function t(key, values = {}) {
  const value =
    state.translations[key] ??
    state.fallbackTranslations[key] ??
    key;

  return formatTranslation(value, values);
}

async function fetchLocale(lang) {
  if (state.localeCache[lang]) return state.localeCache[lang];

  const response = await fetch(
    `/static/locales/${encodeURIComponent(lang)}.json?v=20260812-0040`,
    { cache: "no-store" }
  );

  if (!response.ok) {
    throw new Error(`Locale ${lang}: HTTP ${response.status}`);
  }

  const data = await response.json();
  state.localeCache[lang] = data;
  return data;
}

function applyTranslations() {
  document.documentElement.lang = state.lang;

  for (const node of document.querySelectorAll("[data-i18n]")) {
    node.textContent = t(node.dataset.i18n);
  }

  for (const node of document.querySelectorAll("[data-i18n-html]")) {
    node.innerHTML = t(node.dataset.i18nHtml);
  }

  for (const node of document.querySelectorAll("[data-i18n-placeholder]")) {
    node.placeholder = t(node.dataset.i18nPlaceholder);
  }

  for (const button of document.querySelectorAll("[data-lang]")) {
    button.classList.toggle("active", button.dataset.lang === state.lang);
  }

  const refresh = el("refresh-button");
  if (refresh) {
    refresh.title = t("refresh_data");
    refresh.setAttribute("aria-label", t("refresh_data"));
  }
}

async function setLanguage(lang, persist = true) {
  if (!Object.hasOwn(LANGUAGE_LOCALES, lang)) lang = "en";

  try {
    if (!state.fallbackTranslations || !Object.keys(state.fallbackTranslations).length) {
      state.fallbackTranslations = await fetchLocale("en");
    }

    state.translations =
      lang === "en"
        ? state.fallbackTranslations
        : { ...state.fallbackTranslations, ...(await fetchLocale(lang)) };

    state.lang = lang;

    if (persist) {
      localStorage.setItem("yl3gbc-monitor-language", lang);
    }

    applyTranslations();
    selectChartMode(state.chartMode);
    renderSavedStations();

    if (state.local) renderLocalSystem(state.local);
    if (state.remote) renderRemote(state.remote);

  } catch (error) {
    console.error("Language load failed:", error);
  }
}


function safeText(value, fallback = "—") {
  if (value === null || value === undefined || value === "") return fallback;
  return String(value);
}

function bytesText(value) {
  if (!Number.isFinite(Number(value))) return "—";
  const units = ["B", "KB", "MB", "GB", "TB"];
  let current = Number(value);
  let index = 0;
  while (current >= 1024 && index < units.length - 1) { current /= 1024; index += 1; }
  return `${current.toFixed(index > 1 ? 1 : 0)} ${units[index]}`;
}

function statusText(value) {
  const raw=String(value || "unknown").trim().toLowerCase();
  const known=["future","online","offline","good","bad","unknown","failed"];
  if (!known.includes(raw)) return String(value || t("status_unknown"));
  return t(`status_${raw}`);
}

function frequencyText(value) {
  if (value === null || value === undefined || value === "") return "—";
  if (!Number.isFinite(Number(value))) return "—";
  const hz = Number(value);
  if (hz <= 0) return "—";
  if (hz >= 1e9) return `${(hz / 1e9).toFixed(6)} GHz`;
  if (hz >= 1e6) return `${(hz / 1e6).toFixed(4)} MHz`;
  if (hz >= 1e3) return `${(hz / 1e3).toFixed(1)} kHz`;
  return `${hz} Hz`;
}

function dateText(value) {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return safeText(value);
  return new Intl.DateTimeFormat(LANGUAGE_LOCALES[state.lang] || "en-GB", {
    timeZone: "UTC", month: "2-digit", day: "2-digit", hour: "2-digit",
    minute: "2-digit", second: "2-digit", hour12: false,
  }).format(date).replace(",", "");
}

function stationValue(station, keys, fallback = "—") {
  if (!station) return fallback;
  for (const key of keys) {
    const value = station[key];
    if (value === undefined || value === null || value === "") continue;
    if (typeof value === "object") {
      for (const nestedKey of ["name", "username", "callsign", "id"]) {
        if (value[nestedKey] !== undefined && value[nestedKey] !== null && value[nestedKey] !== "") return value[nestedKey];
      }
      continue;
    }
    return value;
  }
  return fallback;
}

function observationValue(row, keys, fallback = "—") { return stationValue(row, keys, fallback); }

function satelliteFromObservation(row) {
  const dbName = observationValue(
    row,
    ["satnogs_db_name"],
    ""
  );

  if (dbName) {
    return String(dbName).trim();
  }

  const fallback = observationValue(
    row,
    ["satellite_name", "satellite", "name", "tle0"],
    "Nezināms"
  );

  const cleaned = String(fallback)
    .replace(/^0\s*/, "")
    .trim();

  if (/^OBJECT\s+/i.test(cleaned)) {
    return "Nezināms";
  }

  return cleaned;
}

function updateClock() {
  const now = new Date();

  const pad = (value) =>
    String(value).padStart(2, "0");

  const utcDate =
    `${now.getUTCFullYear()}-` +
    `${pad(now.getUTCMonth() + 1)}-` +
    `${pad(now.getUTCDate())}`;

  const utcTime =
    `${pad(now.getUTCHours())}:` +
    `${pad(now.getUTCMinutes())}:` +
    `${pad(now.getUTCSeconds())}`;

  const localDate =
    `${now.getFullYear()}-` +
    `${pad(now.getMonth() + 1)}-` +
    `${pad(now.getDate())}`;

  const localTime =
    `${pad(now.getHours())}:` +
    `${pad(now.getMinutes())}:` +
    `${pad(now.getSeconds())}`;

  const zone =
    Intl.DateTimeFormat()
      .resolvedOptions()
      .timeZone || "Local";

  if (el("utc-date")) {
    el("utc-date").textContent = utcDate;
  }

  if (el("utc-clock")) {
    el("utc-clock").textContent = utcTime;
  }

  if (el("local-date")) {
    el("local-date").textContent = localDate;
  }

  if (el("local-clock")) {
    el("local-clock").textContent = localTime;
  }

  if (el("local-zone")) {
    el("local-zone").textContent = zone;
  }

  const stationZone=state.remote?.station_timezone;
  const block=el("station-time-block");
  if (block && stationZone) {
    try {
      const parts=new Intl.DateTimeFormat("en-CA",{
        timeZone:stationZone,year:"numeric",month:"2-digit",
        day:"2-digit",hour:"2-digit",minute:"2-digit",
        second:"2-digit",hourCycle:"h23"
      }).formatToParts(now);
      const v=Object.fromEntries(parts.map(x=>[x.type,x.value]));
      const sd=`${v.year}-${v.month}-${v.day}`;
      const st=`${v.hour}:${v.minute}:${v.second}`;
      const same=sd===localDate && st===localTime;
      block.hidden=same;
      el("station-date-clock").textContent=sd;
      el("station-clock").textContent=st;
      el("station-zone").textContent=stationZone;
    } catch (_) { block.hidden=true; }
  } else if (block) {
    block.hidden=true;
  }
}

function monitorDefaultStation(fallback="2729") {
  const saved=localStorage.getItem("yl3gbc-monitor-default-station");
  return /^\d+$/.test(saved || "") ? saved : String(fallback);
}

function loadSavedStations(defaultId) {
  let saved=[];
  try {
    const value=JSON.parse(
      localStorage.getItem("yl3gbc-monitor-stations") || "[]"
    );
    if (Array.isArray(value))
      saved=value.map(String).filter(id => /^\d+$/.test(id));
  } catch (_) { saved=[]; }

  state.defaultStationId=monitorDefaultStation(defaultId);
  state.stationId=state.defaultStationId;
  state.saved=[
    ...new Set([state.defaultStationId,...saved])
  ].slice(0,12);
  renderSavedStations();
}

function saveStationId(stationId) {
  state.saved = [...new Set([stationId, ...state.saved])].slice(0, 12);
  localStorage.setItem("yl3gbc-monitor-stations", JSON.stringify(state.saved));
  renderSavedStations();
}

function removeStationId(stationId) {
  const def=String(state.defaultStationId || monitorDefaultStation(state.local?.default_station_id || "2729"));
  stationId=String(stationId);
  if (stationId === def) return;
  state.saved=state.saved.filter(id => String(id) !== stationId);
  localStorage.setItem("yl3gbc-monitor-stations",JSON.stringify(state.saved));
  localStorage.removeItem(`yl3gbc-monitor-pass-${stationId}`);
  renderSavedStations();
  if (String(state.stationId) === stationId) selectStation(def);
}

function setDefaultStationId(stationId) {
  stationId=String(stationId);
  if (!/^\d+$/.test(stationId)) return;
  state.defaultStationId=stationId;
  localStorage.setItem("yl3gbc-monitor-default-station",stationId);
  state.saved=[...new Set([stationId,...state.saved])].slice(0,12);
  localStorage.setItem("yl3gbc-monitor-stations",JSON.stringify(state.saved));
  renderSavedStations();
  updateStationTypeUI();
}

function stationKind(id = state.stationId) {
  const current = String(id || "");
  const def = String(state.defaultStationId || monitorDefaultStation(state.local?.default_station_id || "2729"));
  if (current === def) return "default";
  if (state.saved.includes(current)) return "saved";
  return "temporary";
}

function updateStationTypeUI() {
  const kind = stationKind();
  const keys = {
    default: "default_station",
    temporary: "temporary_station",
    saved: "saved_station"
  };
  el("station-type-badge").textContent = t(keys[kind]);
  el("save-station-button").hidden = kind !== "temporary";
  el("set-default-button").hidden = kind === "default";
}

function renderSavedStations() {
  const holder = el("saved-stations");
  holder.replaceChildren();
  updateStationTypeUI();
  for (const stationId of state.saved) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = `station-chip${stationId === state.stationId ? " active" : ""}`;
    const isDefault = stationId === String(state.defaultStationId || monitorDefaultStation(state.local?.default_station_id || "2729"));
    button.innerHTML = isDefault
      ? `<small>${escapeHtml(t("my_station"))}</small>&nbsp; ${stationId}`
      : `${escapeHtml(t("station_short"))}&nbsp; ${stationId} <span class="station-remove">×</span>`;
    button.addEventListener("click", (event) => {
      if (!isDefault && event.target.closest?.(".station-remove")) {
        removeStationId(stationId);
        return;
      }
      selectStation(stationId);
    });
    holder.append(button);
  }
}

async function fetchJson(url) {
  const response = await fetch(url, { cache: "no-store" });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(payload.error || `HTTP ${response.status}`);
  return payload;
}

function signalLogForObservation(row) {
  const id=String(
    observationValue(row, ["id","observation_id"], "")
  );
  if (!id) return null;
  return (state.signalLog?.rows || []).find(
    x => String(x.observation || "") === id
  ) || null;
}

async function loadLocalSystem() {
  try {
    const payload = await fetchJson("/api/local");
    state.local = payload;
    state.signalLog = payload.local_signal_log_enabled
      ? await fetchJson("/api/signal-log").catch(
          () => ({enabled:false, available:false, rows:[]})
        )
      : {
          enabled:false,
          available:payload.local_signal_log_available,
          rows:[]
        };

    if (!state.saved.length)
      loadSavedStations(String(payload.default_station_id || "2729"));
    renderLocalSystem(payload);
    el("local-dot").className =
      payload.local_signal_log_enabled ? "ok" : "off";
    el("local-status").textContent = t(
      payload.local_signal_log_enabled
        ? "local_log_on"
        : "local_log_off"
    );
  } catch (error) {
    el("local-dot").className = "error";
    el("local-status").textContent = t("local_status_unavailable", { error: error.message });
  }
}

function renderLocalSystem(payload) {
  el("satyaml-count").textContent = safeText(payload.satyaml_count, "0");
  const memory = payload.system?.memory;
  const disk = payload.system?.station_disk;
  if (memory) {
    el("memory-percent").textContent = `${memory.percent}%`;
    el("memory-bar").style.width = `${Math.min(memory.percent, 100)}%`;
    el("memory-percent").title = `${bytesText(memory.used)} / ${bytesText(memory.total)}`;
  }
  if (disk) {
    el("disk-percent").textContent = `${disk.percent}%`;
    el("disk-bar").style.width = `${Math.min(disk.percent, 100)}%`;
    el("disk-percent").title = `${bytesText(disk.used)} / ${bytesText(disk.total)}`;
  }
  if (payload.image_count === null) {
    el("image-count").textContent = t("not_connected");
    el("image-note").textContent = t("directory_not_found");
  } else {
    el("image-count").textContent = String(payload.image_count);
    el("image-note").textContent = t("saved_images");
  }
  el("last-update").textContent = t("updated", { time: dateText(payload.generated_at) });
}

async function selectStation(stationId) {
  if (!/^\d{1,9}$/.test(stationId)) {
    el("network-status").textContent = t("station_id_number");
    el("network-dot").className = "error";
    return;
  }
  state.stationId = stationId;
  el("station-id").value = stationId;
  renderSavedStations();
  el("remote-name").textContent = `${t("station")} ${stationId}`;
  el("remote-id").textContent = stationId;
  el("network-link").href = `https://network.satnogs.org/stations/${stationId}/`;
  el("network-dot").className = "";
  el("network-status").textContent = t("station_loading", { id: stationId });
  el("remote-state").className = "remote-state";
  el("remote-state").textContent = t("waiting");
  if (!state.selectedRows.length) {
    el("remote-table").innerHTML =
      '<tr><td colspan="7" class="empty-row">Dati tiek ielādēti…</td></tr>';
    el("local-table").innerHTML =
      '<tr><td colspan="8" class="empty-row">Dati tiek ielādēti…</td></tr>';
  }

  try {
    const payload = await fetchJson(`/api/station?id=${encodeURIComponent(stationId)}`);
    renderRemote(payload);
    el("network-dot").className = "ok";
    el("network-status").textContent = t("station_received", { id: stationId });
  } catch (error) {
    el("network-dot").className = "error";
    el("network-status").textContent = t("station_not_received", { id: stationId });
    el("remote-message").textContent = error.message;
    el("remote-table").innerHTML = '<tr><td colspan="7" class="empty-row">SatNOGS Network dati pašlaik nav pieejami. Izmanto saiti uz publisko stacijas lapu.</td></tr>';
    el("local-table").innerHTML = '<tr><td colspan="8" class="empty-row">SatNOGS Network dati pašlaik nav pieejami.</td></tr>';
  }
}


function rememberedPass(stationId) {
  const key = `yl3gbc-monitor-pass-${stationId}`;
  try {
    const row = JSON.parse(localStorage.getItem(key) || "null");
    if (!row) return null;
    const end = new Date(observationValue(row, ["end","end_time"], "")).getTime();
    if (!Number.isFinite(end) || end <= Date.now()) {
      localStorage.removeItem(key);
      return null;
    }
    return row;
  } catch (_) {
    return null;
  }
}

function rememberPass(stationId, row) {
  if (!row) return;
  localStorage.setItem(
    `yl3gbc-monitor-pass-${stationId}`,
    JSON.stringify(row)
  );
}

function orbitDuration(ms) {
  const sec=Math.max(0,Math.floor(ms/1000));
  const h=String(Math.floor(sec/3600)).padStart(2,"0");
  const m=String(Math.floor((sec%3600)/60)).padStart(2,"0");
  const ss=String(sec%60).padStart(2,"0");
  return `${h}:${m}:${ss}`;
}

function setOrbitPass(pass, station) {
  if (!pass) {
    state.orbitPass=null;
    el("pass-countdown").textContent="—";
    el("az-now").textContent="—";
    el("elev-now").textContent="—";
    return;
  }
  state.orbitPass={
    tle1:observationValue(pass,["tle1"],""),
    tle2:observationValue(pass,["tle2"],""),
    lat:stationValue(station,["lat","latitude"],""),
    lon:stationValue(station,["lng","lon","longitude"],""),
    alt:stationValue(station,["altitude","elevation","alt"],0),
    start:new Date(observationValue(pass,["start","start_time"],"")).getTime(),
    end:new Date(observationValue(pass,["end","end_time"],"")).getTime()
  };
}

let orbitBusy=false;

function updatePassCountdown() {
  const p=state.orbitPass;
  if (!p) return;
  const now=Date.now();

  if (now < p.start) {
    el("pass-countdown").textContent=
      `${t("aos_in")} ${orbitDuration(p.start-now)}`;
    el("latest-state-badge").textContent=t("next");
  } else if (now < p.end) {
    el("pass-countdown").textContent=
      `${t("los_in")} ${orbitDuration(p.end-now)}`;
    el("latest-state-badge").textContent=t("status_online");
    el("latest-meta").textContent=
      `LOS ${new Date(p.end).toISOString().replace("T"," ").slice(0,19)} UTC`;
  } else {
    el("pass-countdown").textContent="—";
    if (!p.finished) {
      p.finished=true;
      refreshAll();
    }
  }
}

async function updateOrbitLook() {
  const p=state.orbitPass;
  if (!p || orbitBusy || !p.tle1 || !p.tle2 || p.lat==="" || p.lon==="") return;
  orbitBusy=true;
  try {
    const q=new URLSearchParams({
      tle1:p.tle1,tle2:p.tle2,lat:p.lat,lon:p.lon,alt:p.alt
    });
    const o=await fetchJson(`/api/orbit?${q}`);
    el("az-now").textContent=`${Number(o.azimuth).toFixed(2)}°`;
    el("elev-now").textContent=`${Number(o.elevation).toFixed(2)}°`;
  } catch (_) {
    el("az-now").textContent="—"; el("elev-now").textContent="—";
  } finally { orbitBusy=false; }
}

function renderRemote(payload) {
  state.remote = payload;
  const station = payload.station || {};
  const rows = payload.observations || [];
  const jobRows = payload.jobs || payload.future_observations || [];
  state.selectedRows = rows;
  const stationName = stationValue(station, ["name", "station_name"], `${t("station")} ${payload.station_id}`);
  const status = String(stationValue(station, ["status"], "Nezināms"));
  el("remote-name").textContent = stationName;
  el("remote-id").textContent = payload.station_id;
  el("remote-owner").textContent = safeText(stationValue(station, ["owner", "owner_name", "user"]));
  el("remote-callsign").textContent =
    safeText(stationValue(
      station,
      ["callsign", "station_callsign", "name"]
    ));

  const qth = stationValue(
    station,
    ["location", "qth", "city", "town"],
    ""
  );
  el("remote-qth").textContent = qth || "";
  el("remote-qth").parentElement.style.display =
    qth ? "" : "none";

  const lat = stationValue(station, ["lat", "latitude"], "");
  const lon = stationValue(station, ["lng", "lon", "longitude"], "");
  el("remote-coordinates").textContent =
    lat !== "" && lon !== "" ? `${lat}, ${lon}` : "—";
  el("remote-locator").textContent = safeText(stationValue(station, ["qthlocator", "qth_locator", "locator"]));
  el("remote-client").textContent = safeText(stationValue(station, ["client_version", "client"]));
  const utcNow = new Date(payload.generated_at || Date.now());
el("remote-date").textContent =
  `${String(utcNow.getUTCDate()).padStart(2,"0")}.` +
  `${String(utcNow.getUTCMonth()+1).padStart(2,"0")}.` +
  `${utcNow.getUTCFullYear()}`;
el("remote-observation-count").textContent = String(jobRows.length);
el("remote-observations-total").textContent = safeText(stationValue(station, ["observations"]));
const knownPackets = rows.map(packetCountFromObservation).filter(v => v !== null);
el("remote-packets-today").textContent =
  knownPackets.length ? String(knownPackets.reduce((a,b) => a+b, 0)) : "—";
  el("network-link").href = payload.public_url;
  el("remote-state").textContent = statusText(status);
  el("remote-state").className = `remote-state ${status.toLowerCase().includes("online") ? "online" : status.toLowerCase().includes("offline") ? "offline" : ""}`;
  el("remote-message").textContent = payload.partial_error ? t("partial_data") : "";

  const now = Date.now();
  const completed = rows.filter(row => {
    const end = new Date(
      observationValue(row, ["end","end_time"], "")
    ).getTime();
    return Number.isFinite(end) && end <= now;
  }).sort((a,b) => {
    const at = new Date(
      observationValue(a, ["end","end_time"], "")
    ).getTime();
    const bt = new Date(
      observationValue(b, ["end","end_time"], "")
    ).getTime();
    return bt - at;
  });
  const latestCompleted = completed[0] || null;
  const latestSignal =
    completed.find(row => signalLogForObservation(row))
    || null;
  const timed = jobRows.map(row => ({
    row,
    start: new Date(observationValue(row, ["start","start_time"], "")).getTime(),
    end: new Date(observationValue(row, ["end","end_time"], "")).getTime()
  })).filter(x => Number.isFinite(x.start) && Number.isFinite(x.end));

  let active = timed.filter(x => x.start <= now && x.end > now)
    .sort((a,b) => a.start-b.start)[0]?.row;
  const next = timed.filter(x => x.start > now)
    .sort((a,b) => a.start-b.start)[0]?.row;

  const remembered = rememberedPass(payload.station_id);
  if (!active && remembered) {
    const rs = new Date(
      observationValue(remembered, ["start","start_time"], "")
    ).getTime();
    const re = new Date(
      observationValue(remembered, ["end","end_time"], "")
    ).getTime();
    if (rs <= now && now < re) active = remembered;
  }

  if (active) rememberPass(payload.station_id, active);
  else if (next) rememberPass(payload.station_id, next);

  const pass = active || next;
  const satelliteLabel = el("latest-satellite-label");
  satelliteLabel.dataset.i18n =
    active ? "active_satellite" : "next_satellite";
  satelliteLabel.textContent = t(satelliteLabel.dataset.i18n);
  setOrbitPass(pass, station);
  updatePassCountdown();
  updateOrbitLook();

  if (pass) {
    const id = observationValue(pass, ["id","observation_id"], "—");
    const when = new Date(observationValue(pass, [active ? "end" : "start"], ""));
    const max = observationValue(pass, ["max_altitude"], "—");
    el("latest-state-badge").textContent = active ? "ONLINE" : t("next");
    el("latest-satellite").textContent = satelliteFromObservation(pass);
    el("latest-meta").textContent = `${active ? "LOS" : "AOS"} ${when.toISOString().replace("T"," ").slice(0,19)} UTC`;
    const freq = frequencyText(
      observationValue(pass, ["frequency","downlink_low"], null)
    );
    const mode = observationValue(
      pass, ["mode","transmitter_mode"], "—"
    );
    el("latest-details").innerHTML =
      `FREQ ${freq} · ${mode} · MAX ELEV ${max}° · ` +
      `NORAD ${safeText(observationValue(pass, ["norad_cat_id","norad"]))}<br>` +
      `${t("observation")} ${safeText(id)}`;

    const img=el("satellite-image"), ph=el("satellite-image-placeholder");
    const url=observationValue(pass, ["satnogs_db_image"], "");
    img.onerror=()=>{img.hidden=true; ph.hidden=false;};
    if(url){img.src=url; img.hidden=false; ph.hidden=true;}
    else{img.removeAttribute("src"); img.hidden=true; ph.hidden=false;}
  } else {
    el("latest-satellite").textContent="—";
    el("latest-meta").textContent="— UTC";
    el("latest-details").textContent="NORAD —";
  }

  const logRow = active
    ? signalLogForObservation(active)
    : null;

  if (logRow) {
    el("latest-signal").textContent = logRow.signal || "—";
    el("latest-noise").textContent =
      `${t("noise")}: ${logRow.noise || "—"}`;
    el("latest-snr").textContent =
      logRow["SNR_burst(P95)"] || "—";
    el("latest-snr-range").textContent =
      `AVG ${logRow.SNR_vid || "—"} · P99 ${logRow["SNR_peak(P99)"] || "—"}`;
  } else {
    el("latest-signal").textContent = "—";
    el("latest-noise").textContent = t("artifacts_next");
    el("latest-snr").textContent = "—";
    el("latest-snr-range").textContent = t("artifacts_next");
  }

  const packetLogRow = active
    ? signalLogForObservation(active)
    : null;
  const localPackets = Number.parseInt(
    packetLogRow?.dekodetas_paketes ?? "", 10
  );
  const networkPackets = active
    ? packetCountFromObservation(active)
    : null;
  const packetValues = [networkPackets, localPackets]
    .filter(value => Number.isFinite(value));
  const latestPacketCount = packetValues.length
    ? Math.max(...packetValues)
    : null;

  el("latest-packets").textContent =
    latestPacketCount === null ? "—" : String(latestPacketCount);
  el("packet-note").textContent =
    latestPacketCount === null
      ? t("chart_packets_unavailable")
      : t("packets_from_observation");

  renderSelectedTable(rows);
  renderRemoteTable(rows);
  renderActiveChart(rows);
}

function renderSelectedTable(rows) {
  const query = el("local-filter").value.trim().toLowerCase();
  const filtered = completedObservationRows(rows).filter((row) => {
    if (!query) return true;
    const observationId = observationValue(row, ["id", "observation_id"], "");
    return [satelliteFromObservation(row), observationValue(row, ["norad_cat_id", "norad"], ""), observationId]
      .some((value) => String(value || "").toLowerCase().includes(query));
  }).slice(0, 80);
  const tbody = el("local-table");
  tbody.replaceChildren();
  if (!filtered.length) {
    tbody.innerHTML = `<tr><td colspan="8" class="empty-row">${escapeHtml(t("no_observations"))}</td></tr>`;
    return;
  }
  for (const row of filtered) {
    const observationId = observationValue(row, ["id", "observation_id"], "");
    const logRow = signalLogForObservation(row);
    const lp = Number.parseInt(logRow?.dekodetas_paketes ?? "", 10);
    const networkPackets = packetCountFromObservation(row);
    const packetValues = [networkPackets, lp]
      .filter(value => Number.isFinite(value));
    const packetCount = packetValues.length
      ? Math.max(...packetValues)
      : null;
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${dateText(observationValue(row, ["start", "start_time"]))}</td>
      <td class="sat-cell">${escapeHtml(satelliteFromObservation(row))}</td>
      <td>${escapeHtml(observationValue(row, ["norad_cat_id", "norad"], "—"))}</td>
      <td>${observationId ? `<a href="https://network.satnogs.org/observations/${encodeURIComponent(observationId)}/" target="_blank" rel="noopener">${escapeHtml(observationId)}</a>` : "—"}</td>
      <td>${escapeHtml(logRow?.signal || "—")}</td>
      <td>${escapeHtml(logRow?.noise || "—")}</td>
      <td>${escapeHtml(logRow?.["SNR_burst(P95)"] || "—")}</td>
      <td>${packetCount === null ? "—" : escapeHtml(packetCount)}</td>`;
    tbody.append(tr);
  }
}

function renderRemoteTable(rows) {
  const completedRows = completedObservationRows(rows);
  const tbody = el("remote-table");
  tbody.replaceChildren();
  if (!completedRows.length) {
    tbody.innerHTML = `<tr><td colspan="7" class="empty-row">${escapeHtml(t("no_public_observations"))}</td></tr>`;
    return;
  }
  for (const row of completedRows.slice(0, 25)) {
    const observationId = observationValue(row, ["id", "observation_id"], "");
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${observationId ? `<a href="https://network.satnogs.org/observations/${encodeURIComponent(observationId)}/" target="_blank" rel="noopener">${escapeHtml(observationId)}</a>` : "—"}</td>
      <td>${dateText(observationValue(row, ["start", "start_time"]))}</td>
      <td class="sat-cell">${escapeHtml(satelliteFromObservation(row))}</td>
      <td>${escapeHtml(observationValue(row, ["norad_cat_id", "norad"], "—"))}</td>
      <td>${frequencyText(observationValue(row, ["frequency", "downlink_low"], null))}</td>
      <td>${escapeHtml(observationValue(row, ["mode", "transmitter_mode"], "—"))}</td>
      <td>${escapeHtml(statusText(
        observationValue(row, ["status"], "unknown")
      ))}</td>`;
    tbody.append(tr);
  }
}

function escapeHtml(value) {
  return String(value ?? "—").replaceAll("&", "&amp;").replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;").replaceAll('"', "&quot;").replaceAll("'", "&#039;");
}

function selectLayer(layer) {
  if (!["monitor", "tracker", "archive"].includes(layer)) return;
  state.activeLayer = layer;
  for (const panel of document.querySelectorAll("[data-layer-panel]")) {
    const active = panel.dataset.layerPanel === layer;
    panel.hidden = !active;
    panel.classList.toggle("active", active);
  }
  for (const button of document.querySelectorAll("[data-layer]")) {
    button.classList.toggle("active", button.dataset.layer === layer);
  }
  history.replaceState(null, "", `#${layer}`);
}

async function refreshAll() {
  el("refresh-button").disabled = true;
  await loadLocalSystem();
  await selectStation(state.stationId || state.local?.default_station_id || "2729");
  el("refresh-button").disabled = false;
}

el("station-form").addEventListener("submit", (event) => {
  event.preventDefault();
  selectStation(el("station-id").value.trim());
});
el("refresh-button").addEventListener("click", refreshAll);
el("save-station-button").addEventListener("click", () => {
  saveStationId(state.stationId);
  updateStationTypeUI();
});
el("set-default-button").addEventListener("click", () => {
  setDefaultStationId(state.stationId);
});
el("local-filter").addEventListener("input", () => renderSelectedTable(state.selectedRows));
for (const button of document.querySelectorAll("[data-layer]")) button.addEventListener("click", () => selectLayer(button.dataset.layer));
for (const button of document.querySelectorAll("[data-lang]")) button.addEventListener("click", () => setLanguage(button.dataset.lang));
for (const button of document.querySelectorAll("[data-chart]")) button.addEventListener("click", () => selectChartMode(button.dataset.chart));


window.addEventListener(
  "resize",
  () => {
    if (
      state.chartMode === "status" ||
      state.chartMode === "packets"
    ) {
      renderActiveChart(
        state.selectedRows
      );
    }
  }
);

async function startMonitor() {
  updateClock();
  setInterval(updateClock, 1000);
  setInterval(updatePassCountdown, 1000);
  setInterval(updateOrbitLook, 5000);

  const savedLanguage =
    localStorage.getItem("yl3gbc-monitor-language") || "en";

  await setLanguage(savedLanguage, false);

  loadSavedStations("2729");
  selectLayer(location.hash.replace("#", "") || "monitor");
  selectChartMode(state.chartMode);

  await refreshAll();
  setInterval(refreshAll, 60000);
}

startMonitor();
