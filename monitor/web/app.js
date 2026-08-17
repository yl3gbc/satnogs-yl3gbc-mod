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
    `/static/locales/${encodeURIComponent(lang)}.json?v=20260816-0109`,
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


function utcLocal(value){
  if(!value) return "";
  const d=new Date(value);
  if(Number.isNaN(d.getTime())) return "";
  return d.toISOString().slice(0,19);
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

async function setSignalLogEnabled(enabled){
  await fetch("/api/signal-log",{
    method:"POST",
    headers:{"Content-Type":"application/json"},
    body:JSON.stringify({enabled})
  });
  await loadLocalSystem();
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

let trackerMap=null;
let trackerGroup=null;
let trackerBounds=null;
let trackerPassPoints=[];
let trackerLiveMarker=null;
let trackerCoverageCircle=null;
let trackerMode="full";
let trackerStationLatLng=null;
let trackerPassById=new Map();
let trackerSelectedObsId="";
let trackerSelectedStationId="";
let trackerSelectedPass=null;
let trackerNewScheduleMode=false;
let trackerWriteEnabled=false;
function saveTrackerSelection(id,pass=null){
  trackerSelectedObsId=String(id||"");
  if(pass) trackerSelectedPass=pass;
  if(!trackerSelectedStationId) return;
  const k="satnogs_tracker_obs_"+trackerSelectedStationId;
  const d=k+"_data";
  try{
    if(trackerSelectedObsId){
      localStorage.setItem(k,trackerSelectedObsId);
      if(pass) localStorage.setItem(d,JSON.stringify(pass));
    }else{
      trackerSelectedPass=null;
      localStorage.removeItem(k); localStorage.removeItem(d);
    }
  }catch(e){}
}
function loadTrackerSelection(id){
  const k="satnogs_tracker_obs_"+id;
  try{
    const raw=localStorage.getItem(k+"_data");
    trackerSelectedPass=raw?JSON.parse(raw):null;
    return localStorage.getItem(k)||"";
  }catch(e){trackerSelectedPass=null;return ""}
}
let trackerScrubbing=false;
let trackerCurrentStation=null;
let trackerLoadSeq=0;
let trackerCurrentObsId="";

function setTrackerMode(mode){
  if(!["now","full"].includes(mode)) return;
  trackerMode=mode;
  el("tracker-mode-now").classList.toggle("active",mode==="now");
  el("tracker-mode-full").classList.toggle("active",mode==="full");
  if(mode==="full" && trackerMap && trackerBounds)
    trackerMap.fitBounds(trackerBounds,{padding:[55,55],maxZoom:5});
  if(mode==="now"){trackerScrubbing=false;updateTrackerLive();}
}

function drawTrackerElevation(){
  const svg=el("tracker-elevation-chart");
  const pts=trackerPassPoints;
  if(!svg || pts.length<2) return;
  const t0=pts[0].epoch_ms;
  const t1=pts.at(-1).epoch_ms;
  const span=Math.max(1,t1-t0);
  const xy=pts.map(p=>{
    const x=((p.epoch_ms-t0)/span)*1000;
    const e=Math.max(0,Math.min(90,Number(p.elevation)||0));
    const y=210-(e/90)*190;
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  }).join(" ");
  let grid="";
  for(const deg of [0,30,60,90]){
    const y=210-(deg/90)*190;
    grid+=`<line class="tracker-elev-grid" x1="0" y1="${y}" x2="1000" y2="${y}"/>`;
    grid+=`<text x="6" y="${y-4}" fill="currentColor" font-size="18">${deg}°</text>`;
  }
  svg.innerHTML=grid+
    `<polyline class="tracker-elev-path" points="${xy}"/>`;
}

function updateTrackerElevationNow(){
  if(trackerScrubbing) return;
  const svg=el("tracker-elevation-chart"), pts=trackerPassPoints;
  if(!svg || pts.length<2) return;
  let dot=svg.querySelector(".tracker-elev-now");
  const now=Date.now(), first=pts[0], last=pts.at(-1);
  if(now<first.epoch_ms || now>last.epoch_ms){
    if(dot) dot.remove();
    el("tracker-elevation-value").textContent="—";
    return;
  }
  let i=1;
  while(i<pts.length && pts[i].epoch_ms<now) i++;
  const a=pts[i-1], b=pts[Math.min(i,pts.length-1)];
  const q=Math.max(0,Math.min(1,(now-a.epoch_ms)/
    Math.max(1,b.epoch_ms-a.epoch_ms)));
  const elev=Number(a.elevation)+(Number(b.elevation)-Number(a.elevation))*q;
  const x=((now-first.epoch_ms)/(last.epoch_ms-first.epoch_ms))*1000;
  const y=210-(Math.max(0,Math.min(90,elev))/90)*190;
  if(!dot){
    dot=document.createElementNS("http://www.w3.org/2000/svg","circle");
    dot.setAttribute("class","tracker-elev-now");
    dot.setAttribute("r","8");
    svg.appendChild(dot);
  }
  dot.setAttribute("cx",x); dot.setAttribute("cy",y);
  el("tracker-elevation-value").textContent=elev.toFixed(1)+"°";
}

function showTrackerScrub(q){
  const pts=trackerPassPoints;
  if(!pts.length || !trackerMap || !trackerGroup) return;
  q=Math.max(0,Math.min(1,q));
  const pos=q*(pts.length-1), i=Math.floor(pos);
  const a=pts[i], b=pts[Math.min(i+1,pts.length-1)];
  const f=pos-i;
  const mix=k=>Number(a[k])+(Number(b[k])-Number(a[k]))*f;
  const lat=mix("lat"), lon=mix("lon"), elev=mix("elevation");
  const az=mix("azimuth"), h=mix("altitude_km");
  const R=6371, radiusKm=h>0?R*Math.acos(R/(R+h)):0;
  const ms=Number(a.epoch_ms)+(Number(b.epoch_ms)-Number(a.epoch_ms))*f;
  if(!trackerLiveMarker){
    const icon=L.divIcon({className:"tracker-live-icon",html:"🛰️",
      iconSize:[32,32],iconAnchor:[16,16]});
    trackerLiveMarker=L.marker([lat,lon],{icon}).addTo(trackerGroup);
  } else trackerLiveMarker.setLatLng([lat,lon]);
  if(!trackerCoverageCircle)
    trackerCoverageCircle=L.circle([lat,lon],{radius:radiusKm*1000,
      weight:2,fillOpacity:.08,interactive:false}).addTo(trackerGroup);
  else {trackerCoverageCircle.setLatLng([lat,lon]);trackerCoverageCircle.setRadius(radiusKm*1000)}
  el("tracker-az-now").textContent=az.toFixed(1)+"°";
  el("tracker-elev-now").textContent=elev.toFixed(1)+"°";
  el("tracker-elevation-value").textContent=elev.toFixed(1)+"°";
  el("tracker-scrubber-time").textContent=new Date(ms).toISOString().slice(11,19)+" UTC";
  el("tracker-time-progress").style.width=(q*100)+"%";
  el("tracker-time-now").style.left=(q*100)+"%";
  el("tracker-time-now").hidden=false;
  const svg=el("tracker-elevation-chart");
  let dot=svg?.querySelector(".tracker-elev-now");
  if(svg && !dot){
    dot=document.createElementNS("http://www.w3.org/2000/svg","circle");
    dot.setAttribute("class","tracker-elev-now"); dot.setAttribute("r","8");
    svg.appendChild(dot);
  }
  if(dot){dot.setAttribute("cx",q*1000);dot.setAttribute("cy",210-(elev/90)*190);}
}

function updateTrackerTimeline(){
  if(trackerScrubbing) return;
  const pts=trackerPassPoints;
  if(!pts.length) return;
  const aos=pts[0];
  const los=pts.at(-1);
  const maxp=pts.reduce((a,b)=>
    Number(b.elevation)>Number(a.elevation)?b:a);
  const utc=ms=>new Date(ms).toISOString().slice(11,19)+" UTC";
  el("tracker-time-aos").textContent=utc(aos.epoch_ms);
  el("tracker-time-max").textContent=utc(maxp.epoch_ms);
  const maxq=(maxp.epoch_ms-aos.epoch_ms)/
    Math.max(1,los.epoch_ms-aos.epoch_ms);
  el("tracker-time-maxmark").style.left=(maxq*100)+"%";
  el("tracker-time-los").textContent=utc(los.epoch_ms);

  const now=Date.now();
  const span=Math.max(1,los.epoch_ms-aos.epoch_ms);
  const q=Math.max(0,Math.min(1,(now-aos.epoch_ms)/span));
  el("tracker-time-progress").style.width=(q*100)+"%";
  el("tracker-time-now").style.left=(q*100)+"%";
  el("tracker-time-now").hidden=
    now<aos.epoch_ms || now>los.epoch_ms;
}

function updateTrackerLive(){
  if(trackerScrubbing) return;
  if(trackerScrubbing) return;
  if(!trackerMap || !trackerGroup || !trackerPassPoints.length) return;
  const now=Date.now(), pts=trackerPassPoints;
  if(now<pts[0].epoch_ms){
    if(trackerMode==="now"){
      const b=L.latLngBounds([[pts[0].lat,pts[0].lon]]);
      if(trackerStationLatLng) b.extend(trackerStationLatLng);
      trackerMap.fitBounds(b,{padding:[55,55],maxZoom:5});
    }
  }
  if(now<pts[0].epoch_ms || now>pts.at(-1).epoch_ms){
    if(now>pts.at(-1).epoch_ms && trackerMode==="now")
      setTrackerMode("full");
    if(trackerLiveMarker){trackerLiveMarker.remove();trackerLiveMarker=null}
    if(trackerCoverageCircle){trackerCoverageCircle.remove();trackerCoverageCircle=null}
    el("tracker-az-now").textContent="—";
    el("tracker-elev-now").textContent="—";
    return;
  }
  let i=1;
  while(i<pts.length && pts[i].epoch_ms<now) i++;
  const a=pts[Math.max(0,i-1)], b=pts[Math.min(i,pts.length-1)];
  const d=Math.max(1,b.epoch_ms-a.epoch_ms);
  const q=Math.max(0,Math.min(1,(now-a.epoch_ms)/d));
  const az=Number(a.azimuth)+
    (Number(b.azimuth)-Number(a.azimuth))*q;
  const elev=Number(a.elevation)+
    (Number(b.elevation)-Number(a.elevation))*q;
  el("tracker-az-now").textContent=az.toFixed(1)+"°";
  el("tracker-elev-now").textContent=elev.toFixed(1)+"°";
  const lat=a.lat+(b.lat-a.lat)*q;
  const lon=a.lon+(b.lon-a.lon)*q;
  const h=Math.max(0,
    Number(a.altitude_km||0)+
    (Number(b.altitude_km||0)-Number(a.altitude_km||0))*q);
  const R=6371;
  const radiusKm=h>0 ? R*Math.acos(R/(R+h)) : 0;
  if(!trackerLiveMarker){
    const icon=L.divIcon({className:"tracker-live-icon",
      html:"🛰️",iconSize:[32,32],iconAnchor:[16,16]});
    trackerLiveMarker=L.marker([lat,lon],{icon}).addTo(trackerGroup);
  } else trackerLiveMarker.setLatLng([lat,lon]);
  if(!trackerCoverageCircle){
    trackerCoverageCircle=L.circle([lat,lon],{
      radius:radiusKm*1000,weight:2,fillOpacity:.08,interactive:false
    }).addTo(trackerGroup);
  }else{
    trackerCoverageCircle.setLatLng([lat,lon]);
    trackerCoverageCircle.setRadius(radiusKm*1000);
  }
  if(trackerMode==="now"){
    const b=trackerCoverageCircle.getBounds();
    if(trackerStationLatLng) b.extend(trackerStationLatLng);
    trackerMap.fitBounds(b,{padding:[35,35],maxZoom:5,animate:false});
  }
}

function renderTrackerJob(pass){
  const set=(id,v)=>{const x=el(id);if(x)x.textContent=v};
  const input=(id,v)=>{const x=el(id);if(x)x.value=v??""};
  const utcLocal=v=>{
    if(!v)return "";
    const d=new Date(v);
    return Number.isNaN(d.getTime())?"":d.toISOString().slice(0,19);
  };
  if(!pass){
    set("tracker-job-status","—");
    for(const id of ["station","transmitter","start","end","frequency"])
      set("tracker-job-"+id,"—");
    return;
  }
  const obs=observationValue(pass,["id","observation_id"],"—");
  const scheduleBtn=el("tracker-job-schedule");
  if(scheduleBtn){
    scheduleBtn.disabled=false;
    scheduleBtn.title="Izveidot jaunu SatNOGS observation";
  }
  const start=observationValue(pass,["start","start_time"],"");
  const end=observationValue(pass,["end","end_time"],"");
  set("tracker-job-status",`OBS ${obs}`);
  set("tracker-job-station",`STATION ${observationValue(pass,["ground_station"],"—")}`);
  set("tracker-job-transmitter",`TX ${observationValue(pass,["transmitter","transmitter_uuid"],"—")}`);
  set("tracker-job-start",`START ${start?new Date(start).toISOString().slice(0,19).replace("T"," ")+" UTC":"—"}`);
  set("tracker-job-end",`END ${end?new Date(end).toISOString().slice(0,19).replace("T"," ")+" UTC":"—"}`);
  const freq=observationValue(pass,["frequency","center_frequency"],"");
  set("tracker-job-frequency",`FREQ ${frequencyText(freq||null)}`);
  if(!trackerNewScheduleMode){
    input("tracker-schedule-station",observationValue(pass,["ground_station"],""));
    input("tracker-schedule-transmitter",observationValue(pass,["transmitter","transmitter_uuid"],""));
    input("tracker-schedule-start",utcLocal(start));
    input("tracker-schedule-end",utcLocal(end));
    input("tracker-schedule-frequency",freq);
    validateTrackerSchedule();
    updateTrackerSchedulePreview();
  }
}

async function loadTrackerPass(pass,station){
  const loadSeq=++trackerLoadSeq;
  renderTrackerJob(pass);
  const empty=el("tracker-map-empty");
  if(!pass){empty.hidden=false;return}
  const start=new Date(observationValue(pass,["start","start_time"],"")).getTime();
  const end=new Date(observationValue(pass,["end","end_time"],"")).getTime();
  const q=new URLSearchParams({tle1:observationValue(pass,["tle1"],""),
    tle2:observationValue(pass,["tle2"],""),lat:stationValue(station,["lat"],""),
    lon:stationValue(station,["lng","lon"],""),alt:stationValue(station,["altitude"],0),
    start_ms:start,end_ms:end,step:10});
  try{
    const o=await fetchJson(`/api/orbit-pass?${q}`);
    if(loadSeq!==trackerLoadSeq) return;
    const pts=o.points||[];
    trackerPassPoints=pts;
    drawTrackerElevation();
    const stLat=Number(stationValue(station,["lat","latitude"],NaN));
    const stLon=Number(stationValue(station,["lng","lon","longitude"],NaN));
    trackerStationLatLng=
      Number.isFinite(stLat)&&Number.isFinite(stLon)?[stLat,stLon]:null;
    trackerLiveMarker=null;
    trackerCoverageCircle=null;
    if(!trackerMap){
      trackerMap=L.map("tracker-map",{worldCopyJump:true});
      L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        {maxZoom:19,noWrap:true,attribution:"© OpenStreetMap"}).addTo(trackerMap);
    }
    if(trackerGroup) trackerGroup.remove();
    trackerGroup=L.layerGroup().addTo(trackerMap);
    const route=pts.map(x=>[x.lat,x.lon]);
    L.polyline(route,{weight:4}).addTo(trackerGroup);
    const mark=(x,label,dir)=>L.circleMarker([x.lat,x.lon],{radius:7,weight:3})
      .bindTooltip(label,{permanent:true,direction:dir}).addTo(trackerGroup);
    const st={lat:+stationValue(station,["lat"],0),lon:+stationValue(station,["lng"],0)};
    mark(st,"STACIJA","left"); mark(pts[0],"AOS","bottom");
    mark(o.max,"MAX","right"); mark(pts.at(-1),"LOS","top");
    trackerBounds=L.latLngBounds(route.concat([[st.lat,st.lon]]));
    setTimeout(()=>{
      trackerMap.invalidateSize();
      trackerMap.fitBounds(trackerBounds,{padding:[55,55],maxZoom:5});
    },100);
    trackerCurrentObsId=String(
      observationValue(pass,["id","observation_id"],""));
    el("tracker-satellite").textContent=satelliteFromObservation(pass);
    el("tracker-obs").textContent=`OBS ${observationValue(pass,["id","observation_id"],"—")}`;
    el("tracker-aos").textContent=`AOS ${pts[0].time} · ${pts[0].elevation}°`;
    el("tracker-max").textContent=`MAX ${o.max.time} · ${o.max.elevation}°`;
    el("tracker-los").textContent=`LOS ${pts.at(-1).time} · ${pts.at(-1).elevation}°`;
    empty.hidden=true;
    updateTrackerLive();
  }catch(e){
    if(loadSeq!==trackerLoadSeq) return;
    empty.textContent=String(e);empty.hidden=false;
  }
}

async function updateTrackerWaterfall(){
  const id=trackerCurrentObsId;
  if(!id) return;
  try{
    const d=await fetchJson(`/api/waterfall-live-data?obs=${id}&rows=120&bins=256`);
    if(id!==trackerCurrentObsId) return;
    const canvas=el("tracker-waterfall-canvas"), empty=el("tracker-waterfall-empty");
    const ctx=canvas.getContext("2d");
    if(d.mode==="FINAL" && d.waterfall){
      empty.hidden=true;
      el("tracker-waterfall-status").textContent="FINAL";
      el("tracker-waterfall-freq").textContent=`OBS ${id}`;
      el("tracker-waterfall-rate").textContent="—"; el("tracker-waterfall-rows").textContent="—";
      if(canvas.dataset.finalUrl===d.waterfall) return;
      canvas.dataset.finalUrl=d.waterfall;
      canvas.style.height="auto";
      const im=new Image();
      im.onload=()=>{if(id!==trackerCurrentObsId)return;canvas.width=im.naturalWidth;canvas.height=im.naturalHeight;ctx.drawImage(im,0,0)};
      im.src=d.waterfall; return;
    }
    if(!d.live || !d.power?.length){empty.hidden=false;el("tracker-waterfall-status").textContent="WAITING";return}
    delete canvas.dataset.finalUrl; empty.hidden=true;
    canvas.style.height="320px";
    const rows=d.power,h=rows.length,w=rows[0].length; canvas.width=w;canvas.height=h;
    let lo=Infinity,hi=-Infinity; for(const r of rows)for(const v of r){if(v<lo)lo=v;if(v>hi)hi=v}
    const img=ctx.createImageData(w,h),span=Math.max(1,hi-lo);
    for(let y=0;y<h;y++)for(let x=0;x<w;x++){const q=Math.max(0,Math.min(1,(rows[y][x]-lo)/span)),i=(y*w+x)*4;img.data[i]=255*q;img.data[i+1]=255*Math.sqrt(q);img.data[i+2]=255*(1-q);img.data[i+3]=255}
    ctx.putImageData(img,0,0); el("tracker-waterfall-status").textContent="LIVE";
    el("tracker-waterfall-freq").textContent=(d.center_freq/1e6).toFixed(3)+" MHz";
    el("tracker-waterfall-rate").textContent=(d.sample_rate/1000).toFixed(1)+" kHz"; el("tracker-waterfall-rows").textContent=rows.length+" rows";
  }catch(e){}
}

function renderTrackerPassChoices(timed,pass){
  const sel=el("tracker-pass-select");
  if(!sel) return;
  trackerPassById=new Map();
  const rows=[...timed].sort((a,b)=>a.start-b.start);
  const autoId=String(observationValue(
    pass,["id","observation_id"],""));
  const ids=new Set(rows.map(x=>String(observationValue(
    x.row,["id","observation_id"],""))));
  if(trackerSelectedObsId && !ids.has(trackerSelectedObsId))
    saveTrackerSelection("");
  const wanted=trackerSelectedObsId||autoId;
  sel.innerHTML="";
  for(const x of rows){
    const id=String(observationValue(
      x.row,["id","observation_id"],""));
    if(!id) continue;
    trackerPassById.set(id,x.row);
    const o=document.createElement("option");
    o.value=id;
    const aos=new Date(x.start).toISOString().slice(11,19);
    o.textContent=`${satelliteFromObservation(x.row)} · ${aos} UTC · OBS ${id}`;
    sel.appendChild(o);
    if(id===wanted) sel.value=id;
  }
}

function renderRemote(payload) {
  state.remote = payload;
  const station = payload.station || {};
  trackerCurrentStation=station;
  const trackerStationId=String(payload.station_id||"");
  if(trackerSelectedStationId!==trackerStationId){
    trackerSelectedStationId=trackerStationId;
    trackerSelectedObsId=loadTrackerSelection(trackerStationId);
  }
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

  if(active && !trackerSelectedObsId)
    saveTrackerSelection(observationValue(
      active,["id","observation_id"],""),active);

  const pass = active || next;
  const trackerTimed=[...timed];
  const trackerIds=new Set(trackerTimed.map(x=>String(
    observationValue(x.row,["id","observation_id"],""))));
  const addTrackerRow=row=>{
    if(!row) return;
    const id=String(observationValue(row,["id","observation_id"],""));
    if(!id || trackerIds.has(id)) return;
    const start=new Date(observationValue(row,["start","start_time"],"")).getTime();
    const end=new Date(observationValue(row,["end","end_time"],"")).getTime();
    if(Number.isFinite(start)&&Number.isFinite(end)){
      trackerTimed.push({row,start,end}); trackerIds.add(id);
    }
  };
  addTrackerRow(latestCompleted);
  addTrackerRow(trackerSelectedPass);
  if(trackerSelectedObsId)
    addTrackerRow(rows.find(r=>String(observationValue(
      r,["id","observation_id"],""))===trackerSelectedObsId));

  renderTrackerPassChoices(trackerTimed,pass);
  const trackerPass =
    trackerPassById.get(trackerSelectedObsId) || pass;
  const satelliteLabel = el("latest-satellite-label");
  satelliteLabel.dataset.i18n =
    active ? "active_satellite" : "next_satellite";
  satelliteLabel.textContent = t(satelliteLabel.dataset.i18n);
  setOrbitPass(pass, station);
  updatePassCountdown();
  updateOrbitLook();
  loadTrackerPass(trackerPass, station);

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
  if(layer==="tracker" && trackerMap)
    setTimeout(()=>{
      trackerMap.invalidateSize();
      if(trackerBounds)
        setTimeout(()=>{
      trackerMap.invalidateSize();
      trackerMap.fitBounds(trackerBounds,{padding:[55,55],maxZoom:5});
    },100);
    },80);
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


const trackerScrubber=el("tracker-scrubber");
if(trackerScrubber)
  trackerScrubber.addEventListener("input",()=>{
    trackerScrubbing=true;
    showTrackerScrub(Number(trackerScrubber.value)/1000);
  });

function updateTrackerSchedulePreview(){
  const start=el("tracker-schedule-start")?.value||"";
  const end=el("tracker-schedule-end")?.value||"";
  const payload={
    start:start.replace("T"," "),
    end:end.replace("T"," "),
    ground_station:Number(el("tracker-schedule-station")?.value),
    transmitter_uuid:(el("tracker-schedule-transmitter")?.value||"").trim()
  };
  const freq=Number(el("tracker-schedule-frequency")?.value);
  if(freq>0) payload.center_frequency=freq;
  const out=el("tracker-schedule-payload");
  if(out) out.textContent=JSON.stringify([payload],null,2);
  return payload;
}

function validateTrackerSchedule(){
  const station=Number(el("tracker-schedule-station")?.value);
  const tx=(el("tracker-schedule-transmitter")?.value||"").trim();
  const start=el("tracker-schedule-start")?.value||"";
  const end=el("tracker-schedule-end")?.value||"";
  const freq=Number(el("tracker-schedule-frequency")?.value);
  const a=Date.parse(start+"Z"), b=Date.parse(end+"Z");
  const now=Date.now();
  const ok=station>0 && tx && Number.isFinite(a) &&
    Number.isFinite(b) && a>now && b>a && freq>0;
  const status=el("tracker-job-status");
  if(status) status.dataset.scheduleValid=ok?"1":"0";
  const out=el("tracker-schedule-validity");
  if(out) out.textContent=ok?"VALID":"INVALID";
  const submit=el("tracker-schedule-submit");
  if(submit) submit.disabled=!ok || !trackerWriteEnabled;
  return ok;
}

for(const id of ["tracker-schedule-station",
  "tracker-schedule-transmitter","tracker-schedule-start",
  "tracker-schedule-end","tracker-schedule-frequency"]){
  el(id)?.addEventListener("input",()=>{validateTrackerSchedule();updateTrackerSchedulePreview();});
}

let adminLockUntil=0;

function renderAdminLock(){
  if(adminLockUntil<=Date.now()) return false;
  const sec=Math.ceil((adminLockUntil-Date.now())/1000);
  const mm=String(Math.floor(sec/60)).padStart(2,"0");
  const ss=String(sec%60).padStart(2,"0");
  el("admin-status").textContent=`ADMIN LOCKED · ${mm}:${ss}`;
  el("admin-password").hidden=true;
  el("admin-login").hidden=true;
  el("admin-logout").hidden=true;
  return true;
}

async function refreshAdminStatus(){
  try{
    const d=await fetchJson("/api/admin/status");
    trackerWriteEnabled=!!d.write_enabled;
    adminLockUntil=d.login_locked
      ? Date.now()+(Number(d.retry_after)||0)*1000 : 0;
    if(!renderAdminLock()){
      el("admin-status").textContent=
        `ADMIN: ${d.authenticated?"ON":"OFF"} · WRITE: ${d.write_enabled?"ON":"OFF"}`;
      el("admin-password").hidden=d.authenticated;
      el("admin-login").hidden=d.authenticated;
      el("admin-logout").hidden=!d.authenticated;
    }
    validateTrackerSchedule();
  }catch(e){
    el("admin-status").textContent="ADMIN: ERROR";
  }
}
el("admin-login")?.addEventListener("click",async()=>{
  const password=el("admin-password").value;
  const r=await fetch("/api/admin/login",{method:"POST",
    headers:{"Content-Type":"application/json"},
    body:JSON.stringify({password})});
  const d=await r.json();
  if(!r.ok){
    if(r.status===429 && d.retry_after){
      adminLockUntil=Date.now()+Number(d.retry_after)*1000;
      renderAdminLock();
    }else{
      const left=d.attempts_left!==undefined
        ? ` · ATLIKUŠI ${d.attempts_left}` : "";
      el("admin-status").textContent=
        `${d.error||"LOGIN FAILED"}${left}`;
    }
    return;
  }
  el("admin-password").value="";
  await refreshAdminStatus();
});

setInterval(()=>{
  if(adminLockUntil>0 && !renderAdminLock()){
    adminLockUntil=0;
    refreshAdminStatus();
  }
},1000);
el("admin-logout")?.addEventListener("click",async()=>{
  await fetch("/api/admin/logout",{method:"POST"});
  await refreshAdminStatus();
});
refreshAdminStatus();

function beginNewTrackerSchedule(){
  trackerNewScheduleMode=true;
  const form=el("tracker-schedule-form");
  if(!form) return;
  form.hidden=false;
  el("tracker-schedule-station").value=
    trackerSelectedStationId||"";
  el("tracker-schedule-transmitter").value="";
  el("tracker-schedule-start").value="";
  el("tracker-schedule-end").value="";
  el("tracker-schedule-frequency").value="";
  el("tracker-schedule-payload").textContent="—";
  validateTrackerSchedule();
}

const trackerScheduleBtn=el("tracker-job-schedule");
if(trackerScheduleBtn)
  trackerScheduleBtn.addEventListener(
    "click",beginNewTrackerSchedule);

async function findNextTrackerPass(){
  const out=el("tracker-schedule-validity");
  const btn=el("tracker-schedule-find");
  const pass=trackerPassById.get(trackerSelectedObsId) ||
    trackerSelectedPass;
  if(!pass || !trackerCurrentStation){
    if(out) out.textContent="NAV IZVĒLĒTS SATELĪTS";
    return;
  }
  let tle1=observationValue(pass,["tle1"],"");
  let tle2=observationValue(pass,["tle2"],"");
  const norad=String(observationValue(
    pass,["norad_cat_id","norad"],"")).trim();

  if(norad){
    try{
      const current=await fetchJson(
        `/api/tle-current?norad=${encodeURIComponent(norad)}`);
      tle1=current.tle1||tle1;
      tle2=current.tle2||tle2;
    }catch(e){}
  }

  const tx=String(observationValue(
    pass,["transmitter","transmitter_uuid"],"")).trim();
  const freq=Number(observationValue(
    pass,["frequency","center_frequency"],0));

  if(out) out.textContent=
    `OBS ${observationValue(pass,["id","observation_id"],"—")} · `+
    `${satelliteFromObservation(pass)} · `+
    `TLE1 ${tle1?"OK":"NAV"} · TLE2 ${tle2?"OK":"NAV"} · `+
    `TX ${tx||"NAV"} · FREQ ${freq||"NAV"}`;
  if(!tle1 || !tle2 || !tx || !(freq>0)){
    if(out) out.textContent="TRŪKST TLE / TX / FREQ";
    return;
  }

  const jobs=state.remote?.jobs ||
    state.remote?.future_observations || [];
  let startMs=null, skipped=0;
  btn.disabled=true;
  if(out) out.textContent="MEKLĒ...";

  try{
    for(let n=0;n<12;n++){
      const q=new URLSearchParams({
        tle1,tle2,
        lat:stationValue(trackerCurrentStation,["lat"],""),
        lon:stationValue(trackerCurrentStation,["lng","lon"],""),
        alt:stationValue(trackerCurrentStation,["altitude"],0),
        horizon:stationValue(trackerCurrentStation,["min_horizon"],0),
        hours:24
      });
      if(startMs!==null) q.set("start_ms",String(startMs));
      const found=await fetchJson(`/api/next-pass?${q}`);
      const a=Date.parse(found.aos), b=Date.parse(found.los);

      const conflict=jobs.some(j=>{
        const x=Date.parse(observationValue(j,["start","start_time"],""));
        const y=Date.parse(observationValue(j,["end","end_time"],""));
        return Number.isFinite(x)&&Number.isFinite(y) && a<y && b>x;
      });

      if(!conflict){
        el("tracker-schedule-transmitter").value=tx;
        el("tracker-schedule-start").value=utcLocal(found.aos);
        el("tracker-schedule-end").value=utcLocal(found.los);
        el("tracker-schedule-frequency").value=freq;
        validateTrackerSchedule();
        updateTrackerSchedulePreview();
        if(out) out.textContent=
          `PASS FOUND · MAX ${found.max.elevation}° · SKIPPED ${skipped}`;
        return;
      }
      skipped++;
      startMs=b+60000;
    }
    if(out) out.textContent="BRĪVS PĀRLIDOJUMS NAV ATRASTS";
  }catch(e){
    if(out) out.textContent=String(e.message||e);
  }finally{
    btn.disabled=false;
  }
}

el("tracker-schedule-find")?.addEventListener(
  "click",findNextTrackerPass);

const trackerScheduleSubmit=el("tracker-schedule-submit");
if(trackerScheduleSubmit)
  trackerScheduleSubmit.addEventListener("click",async()=>{
    if(!validateTrackerSchedule()) return;
    const payload=updateTrackerSchedulePreview();
    const out=el("tracker-schedule-validity");
    trackerScheduleSubmit.disabled=true;
    if(out) out.textContent="SENDING...";
    try{
      const r=await fetch("/api/observation/schedule",{
        method:"POST",
        headers:{"Content-Type":"application/json"},
        body:JSON.stringify(payload)
      });
      const data=await r.json();
      if(!r.ok) throw new Error(data.error||("HTTP "+r.status));
      if(out) out.textContent="SCHEDULED";
    }catch(e){
      if(out) out.textContent=String(e.message||e);
    }finally{
      validateTrackerSchedule();
    }
  });

const trackerPassSelect=el("tracker-pass-select");
if(trackerPassSelect)
  trackerPassSelect.addEventListener("change",()=>{
    const id=trackerPassSelect.value;
    const pass=trackerPassById.get(id);
    if(!pass || !trackerCurrentStation) return;
    saveTrackerSelection(id,pass);
    loadTrackerPass(pass,trackerCurrentStation);
  });

const trackerModeNowBtn=el("tracker-mode-now");
const trackerModeFullBtn=el("tracker-mode-full");
if(trackerModeNowBtn)
  trackerModeNowBtn.addEventListener("click",()=>setTrackerMode("now"));
if(trackerModeFullBtn)
  trackerModeFullBtn.addEventListener("click",()=>setTrackerMode("full"));
setInterval(()=>{updateTrackerLive();updateTrackerTimeline();updateTrackerElevationNow();updateTrackerWaterfall();},1000);

el("local-log-off")?.addEventListener("click",()=>setSignalLogEnabled(false));
el("local-log-on")?.addEventListener("click",()=>setSignalLogEnabled(true));
