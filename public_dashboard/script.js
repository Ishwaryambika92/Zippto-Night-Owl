(function () {
  "use strict";

  const C = {
    orange: "#FF812D",
    cyan: "#19CBE0",
    green: "#16C79A",
    red: "#F05268",
    text: "#F8FAFC",
    muted: "#A8B5C8",
    grid: "rgba(168, 181, 200, 0.14)",
  };
  const CFG = { responsive: true, displayModeBar: false };

  const PAGE_META = {
    1: {
      title: "Executive Overview",
      sub: "Is midnight–4 AM delivery generating sustainable growth across Zippto’s four cities?",
      filters: ["period", "city", "week", "band"],
    },
    2: {
      title: "Unit Economics & City Profitability",
      sub: "Where does every rupee of midnight revenue go — and which cities lose the most?",
      filters: ["period", "city"],
    },
    3: {
      title: "Operations & Customer Retention",
      sub: "How do SLA attainment, actual delivery speed, refunds, and repeat loyalty compare?",
      filters: ["period", "city"],
    },
    4: {
      title: "Experiment & Data Quality",
      sub: "Did waiving the night delivery fee create profitable growth — and can we trust the data?",
      filters: ["group"],
    },
  };

  let DATA = null;
  let PRE = "", POST = "", NIGHT = "", DAY = "";
  let GM = 0.22, PKG = 7.0, FIXED_SN = 2300.0;
  let currentPage = 1;

  // Formatters
  const fmtInt = (n) => Math.round(n).toLocaleString("en-IN");
  const fmtM = (n) => `${n < 0 ? "-" : ""}₹${(Math.abs(n) / 1e6).toFixed(2)}M`;
  const fmtM1 = (n) => `${n < 0 ? "-" : ""}₹${(Math.abs(n) / 1e6).toFixed(1)}M`;
  const fmtK = (n, dp = 2) => `${n < 0 ? "-" : ""}₹${(Math.abs(n) / 1e3).toFixed(dp)}K`;
  const fmtRs = (n) => `${n < 0 ? "-" : ""}₹${Math.abs(n).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  const fmtPct = (n, dp = 2) => `${n.toFixed(dp)}%`;

  function emptyB() {
    return { ord: 0, gmv: 0, ref: 0, rcnt: 0, disc: 0, fee: 0, rider: 0, ot: 0, del_min: 0, prom_min: 0 };
  }
  function addB(acc, b) {
    if (!b) return acc;
    for (const k of Object.keys(acc)) acc[k] += b[k] || 0;
    return acc;
  }
  const pList = (p) => (p === "All" ? [PRE, POST] : [p]);
  const cList = (c) => (c === "All" ? ["Bengaluru", "Gurugram", "Hyderabad", "Mumbai"] : [c]);
  const bList = (b) => (b === "All" ? [NIGHT, DAY] : [b]);

  function sumMain(period, city, band, week = "All") {
    const acc = emptyB();
    if (week !== "All") {
      const w = Number(week);
      for (const c of cList(city))
        for (const b of bList(band))
          addB(acc, DATA.cube_week[`${c}|${w}|${b}`]);
      return acc;
    }
    for (const p of pList(period))
      for (const c of cList(city))
        for (const b of bList(band))
          addB(acc, DATA.cube_main[`${p}|${c}|${b}`]);
    return acc;
  }

  function sumStoreNights(period, city, band, week = "All") {
    if (band === DAY) return 0;
    if (week !== "All") {
      const w = Number(week);
      if (w < 9) return 0;
      return cList(city).length * 4 * 7; // 4 night-enabled stores per city × 7 days/week
    }
    let sn = 0;
    for (const p of pList(period))
      for (const c of cList(city))
        sn += DATA.store_nights[`${p}|${c}`] || 0;
    return sn;
  }

  function calcMetrics(b, sn) {
    const net_gmv = b.gmv + b.ref;
    const net_rev = GM * (net_gmv - b.disc) + b.fee;
    const pkg = b.ord * PKG;
    const fixed = sn * FIXED_SN;
    const total_cost = b.rider + pkg + fixed;
    const var_cm = net_rev - b.rider - pkg;
    const cm = net_rev - total_cost;
    return {
      ...b, net_gmv, net_rev, pkg, fixed, total_cost, var_cm, cm,
      gross_aov: b.ord ? b.gmv / b.ord : 0,
      cm_ord: b.ord ? cm / b.ord : 0,
      var_cm_ord: b.ord ? var_cm / b.ord : 0,
      rider_ord: b.ord ? b.rider / b.ord : 0,
      ontime_pct: b.ord ? (b.ot / b.ord) * 100 : 0,
      late_pct: b.ord ? ((b.ord - b.ot) / b.ord) * 100 : 0,
      avg_del: b.ord ? b.del_min / b.ord : 0,
      avg_prom: b.ord ? b.prom_min / b.ord : 0,
      refund_gmv_pct: b.gmv ? (Math.abs(b.ref) / b.gmv) * 100 : 0,
      refund_ord_pct: b.ord ? (b.rcnt / b.ord) * 100 : 0,
      breakeven_ord: (b.ord && var_cm > 0) ? Math.ceil(fixed / (var_cm / b.ord)) : 0,
    };
  }

  function sumCust(period, city, band) {
    const keyP = period === "All" ? POST : period;
    return DATA.cust_summary[`${keyP}|${city}|${band}`] || { c1: 0, c2: 0 };
  }

  function baseLayout(overrides = {}) {
    const isMob = window.innerWidth <= 640;
    const base = {
      paper_bgcolor: "rgba(0,0,0,0)",
      plot_bgcolor: "rgba(0,0,0,0)",
      font: { family: "Segoe UI, sans-serif", color: C.text, size: isMob ? 10 : 11 },
      margin: isMob ? { l: 40, r: 14, t: 16, b: 36 } : { l: 46, r: 16, t: 18, b: 36 },
      legend: { orientation: "h", y: isMob ? -0.28 : -0.24, x: 0, font: { color: C.muted, size: isMob ? 9.5 : 10.5 } },
      xaxis: { gridcolor: C.grid, tickfont: { color: C.muted, size: isMob ? 9.5 : 10.5 }, zerolinecolor: "#3A4666" },
      yaxis: { gridcolor: C.grid, tickfont: { color: C.muted, size: isMob ? 9.5 : 10.5 }, zerolinecolor: "#3A4666" },
      hoverlabel: { bgcolor: "#101A2B", bordercolor: C.orange, font: { color: C.text, size: 12 } },
    };
    return Object.assign(base, overrides);
  }

  const closedBandShape = [{
    type: "rect", xref: "x", yref: "paper",
    x0: 4, x1: 6, y0: 0, y1: 1,
    fillcolor: "rgba(148, 163, 184, 0.12)",
    line: { color: "rgba(148, 163, 184, 0.35)", width: 1, dash: "dot" },
    layer: "below",
  }];

  function populateSelect(id, options, def) {
    const el = document.getElementById(id);
    el.innerHTML = options.map(([val, lbl]) => `<option value="${val}">${lbl}</option>`).join("");
    el.value = def;
  }

  // ---------- PAGE 1 ----------
  function renderPage1() {
    const period = document.getElementById("f-period").value;
    const city = document.getElementById("f-city").value;
    const week = document.getElementById("f-week").value;
    const band = document.getElementById("f-band").value;

    const mAll = calcMetrics(sumMain(period, city, band, week), sumStoreNights(period, city, band, week));
    const ntPost = calcMetrics(sumMain(POST, city, NIGHT), sumStoreNights(POST, city, NIGHT));
    const dyPost = calcMetrics(sumMain(POST, city, DAY), 0);
    const ntShare = (ntPost.ord + dyPost.ord) ? (ntPost.ord / (ntPost.ord + dyPost.ord)) * 100 : 0;

    const scopeLbl = week !== "All" ? `Wk ${week}` : (period === "All" ? "16 wks" : period === POST ? "Post-launch" : "Pre-launch");
    document.getElementById("p1-scope-ord").textContent = scopeLbl;
    document.getElementById("p1-scope-gmv").textContent = scopeLbl;

    document.getElementById("p1-kpi-total-orders").textContent = fmtInt(mAll.ord);
    document.getElementById("p1-kpi-night-orders").textContent = fmtInt(ntPost.ord);
    document.getElementById("p1-kpi-day-orders").textContent = fmtInt(dyPost.ord);
    document.getElementById("p1-kpi-night-share").textContent = fmtPct(ntShare);
    document.getElementById("p1-kpi-net-gmv").textContent = fmtM(mAll.net_gmv);
    document.getElementById("p1-kpi-night-aov").textContent = `₹${ntPost.gross_aov.toFixed(2)}`;
    document.getElementById("p1-kpi-night-cmord").textContent = fmtRs(ntPost.cm_ord);

    // Donut (Post-launch is_since_launch = 1)
    Plotly.newPlot("p1-ch-donut", [{
      type: "pie", hole: 0.62,
      labels: ["Day (06–23)", "Night (00–03)"],
      values: [dyPost.ord, ntPost.ord],
      marker: { colors: [C.cyan, C.orange] },
      texttemplate: "%{value:,.0f} (%{percent})",
      textposition: "outside",
      textfont: { color: C.text, size: 10.5 },
      sort: false,
      hovertemplate: "<b>%{label}</b><br>Orders: %{value:,.0f}<br>Share: %{percent}<extra></extra>",
    }], baseLayout({
      margin: { l: 18, r: 18, t: 10, b: 38 },
      legend: { orientation: "h", x: 0.14, y: -0.14, font: { color: C.muted, size: 10.5 } },
      annotations: [{
        text: `${Math.round((ntPost.ord + dyPost.ord) / 1000)}K`,
        x: 0.5, y: 0.5, showarrow: false,
        font: { size: 22, color: C.text, family: "Segoe UI Semibold" },
      }],
    }), CFG);

    // Weekly trend
    const wks = Array.from({ length: 16 }, (_, i) => i + 1);
    const dayW = [], ntW = [], dayWG = [], ntWG = [];
    for (const w of wks) {
      const db = emptyB(), nb = emptyB();
      for (const c of cList(city)) {
        addB(db, DATA.cube_week[`${c}|${w}|${DAY}`]);
        addB(nb, DATA.cube_week[`${c}|${w}|${NIGHT}`]);
      }
      dayW.push(db.ord); dayWG.push(db.gmv + db.ref);
      ntW.push(w >= 9 ? nb.ord : null); ntWG.push(w >= 9 ? nb.gmv + nb.ref : null);
    }
    Plotly.newPlot("p1-ch-weekly", [
      { x: wks, y: dayW, customdata: dayWG, name: "Day (06–23 IST)", mode: "lines", line: { color: C.cyan, width: 2.5 }, hovertemplate: "Wk %{x} Day<br>Orders: %{y:,.0f}<br>Net GMV: ₹%{customdata:,.0f}<extra></extra>" },
      { x: wks, y: ntW, customdata: ntWG, name: "Night (00–03 IST)", mode: "lines", line: { color: C.orange, width: 2.5 }, hovertemplate: "Wk %{x} Night<br>Orders: %{y:,.0f}<br>Net GMV: ₹%{customdata:,.0f}<extra></extra>" },
    ], baseLayout({
      margin: { l: 46, r: 14, t: 10, b: 44 },
      xaxis: { gridcolor: C.grid, dtick: 2, range: [0.5, 16.5], title: { text: "" } },
      yaxis: { gridcolor: C.grid, tickformat: "~s" },
      shapes: [{ type: "line", x0: 9, x1: 9, yref: "paper", y0: 0, y1: 1, line: { color: "rgba(255,120,31,0.45)", width: 1, dash: "dash" } }],
      annotations: [{ x: 9, y: 0.96, yref: "paper", xanchor: "left", text: " Launch (W9)", showarrow: false, font: { color: C.orange, size: 9.5 } }],
    }), CFG);

    // Night vs Day CM
    const cmDay = calcMetrics(sumMain(period, city, DAY, week), 0);
    const cmNt = calcMetrics(sumMain(period, city, NIGHT, week), sumStoreNights(period, city, NIGHT, week));
    document.getElementById("p1-cmband-sub").textContent = `${scopeLbl} incl. ${fmtM(cmNt.fixed)} fixed night cost`;
    const xLoCm = Math.min(cmNt.cm * 1.5, -Math.max(Math.abs(cmDay.cm) * 0.34, 2e6));
    const xHiCm = Math.max(cmDay.cm * 1.44, 2e6);
    Plotly.newPlot("p1-ch-cmband", [{
      type: "bar", orientation: "h",
      y: ["Night (00–03)", "Day (06–23)"],
      x: [cmNt.cm, cmDay.cm],
      marker: { color: [cmNt.cm < 0 ? C.red : C.green, C.green] },
      text: [fmtK(cmNt.cm, 0), fmtM1(cmDay.cm)],
      textposition: "outside",
      constraintext: "none",
      cliponaxis: false,
      textfont: { color: C.text, size: 10.5 },
      hovertemplate: "<b>%{y}</b><br>CM: ₹%{x:,.2f}<extra></extra>",
    }], baseLayout({
      margin: { l: 86, r: 58, t: 14, b: 36 },
      xaxis: { gridcolor: C.grid, tickprefix: "₹", tickformat: "~s", nticks: 4, zeroline: true, zerolinecolor: "#3A4666", range: [xLoCm, xHiCm] },
    }), CFG);

    // City Net GMV Ranking
    const cRows = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"].map(c => {
      const m = calcMetrics(sumMain(period, c, band, week), sumStoreNights(period, c, band, week));
      return { city: c, gmv: m.net_gmv, ord: m.ord, aov: m.gross_aov };
    }).sort((a, b) => a.gmv - b.gmv);
    Plotly.newPlot("p1-ch-citygmv", [{
      type: "bar", orientation: "h",
      y: cRows.map(r => r.city),
      x: cRows.map(r => r.gmv),
      customdata: cRows.map(r => [r.ord, r.aov]),
      marker: { color: C.orange },
      text: cRows.map(r => fmtM1(r.gmv)),
      textposition: "outside",
      constraintext: "none",
      cliponaxis: false,
      textfont: { color: C.text, size: 10.5 },
      hovertemplate: "<b>%{y}</b><br>Net GMV: ₹%{x:,.2f}<br>Orders: %{customdata[0]:,.0f}<br>Gross AOV: ₹%{customdata[1]:.2f}<extra></extra>",
    }], baseLayout({
      margin: { l: 84, r: 44, t: 12, b: 34 },
      xaxis: { gridcolor: C.grid, tickprefix: "₹", tickformat: "~s", nticks: 4, range: [0, Math.max(...cRows.map(r => r.gmv), 1) * 1.44] },
    }), CFG);

    // Hourly Order Distribution (Area Chart)
    const hrs = Array.from({ length: 24 }, (_, h) => h);
    const ntH = [], dyH = [];
    for (const h of hrs) {
      const b = emptyB();
      if (week === "All") {
        for (const p of pList(period))
          for (const c of cList(city))
            addB(b, DATA.cube_hour[`${p}|${c}|${h}`]);
      } else {
        // Note: cube_hour is by (period, city, hour); show period scope when week='All'
        const pSel = Number(week) >= 9 ? POST : PRE;
        for (const c of cList(city))
          addB(b, DATA.cube_hour[`${pSel}|${c}|${h}`]);
      }
      ntH.push(h < 4 ? b.ord : null);
      dyH.push(h >= 6 ? b.ord : null);
    }
    Plotly.newPlot("p1-ch-hourly", [
      { x: hrs, y: dyH, name: "Day (06–23 IST)", type: "scatter", mode: "lines", fill: "tozeroy", connectgaps: false, line: { color: C.cyan, width: 2 }, fillcolor: "rgba(18,217,232,0.22)", hovertemplate: "Hour %{x:02d}:00 IST<br>Orders: %{y:,.0f}<extra></extra>" },
      { x: hrs, y: ntH, name: "Night (00–03 IST)", type: "scatter", mode: "lines", fill: "tozeroy", connectgaps: false, line: { color: C.orange, width: 2 }, fillcolor: "rgba(255,120,31,0.30)", hovertemplate: "Hour %{x:02d}:00 IST<br>Orders: %{y:,.0f}<extra></extra>" },
    ], baseLayout({
      margin: { l: 46, r: 16, t: 10, b: 44 },
      xaxis: { gridcolor: C.grid, dtick: 2, range: [-0.3, 23.3] },
      yaxis: { gridcolor: C.grid, tickformat: "~s" },
      shapes: closedBandShape,
      annotations: [{ x: 5, y: 0.9, yref: "paper", text: "Closed<br>(0 ord)", showarrow: false, font: { color: C.muted, size: 9 } }],
    }), CFG);
  }

  // ---------- PAGE 2 ----------
  function renderPage2() {
    const period = document.getElementById("f-period").value;
    const city = document.getElementById("f-city").value;

    const nt = calcMetrics(sumMain(period, city, NIGHT), sumStoreNights(period, city, NIGHT));
    const dy = calcMetrics(sumMain(period, city, DAY), 0);

    document.getElementById("p2-kpi-rev").textContent = fmtM(nt.net_rev);
    document.getElementById("p2-kpi-cm").textContent = fmtK(nt.cm);
    document.getElementById("p2-kpi-nt-cmord").textContent = fmtRs(nt.cm_ord);
    document.getElementById("p2-kpi-dy-cmord").textContent = fmtRs(dy.cm_ord);
    document.getElementById("p2-kpi-rider").textContent = fmtRs(nt.rider_ord);
    document.getElementById("p2-kpi-fixed").textContent = fmtM(nt.fixed);

    // 1. Complete Formula 1 Profit Bridge (GMV -> Discounts -> Net Rev -> Rider -> Pkg -> Fixed Store -> CM)
    const commNonRev = nt.net_rev - nt.gmv - nt.ref + nt.disc * GM; // fee portion vs margin wedge
    Plotly.newPlot("p2-ch-bridge", [{
      type: "waterfall",
      x: ["Gross GMV", "Refunds", "COGS/Disc Adj*", "Delivery Fee", "Rider Cost", "Packaging", "Fixed Store", "Night CM"],
      measure: ["absolute", "relative", "relative", "relative", "relative", "relative", "relative", "total"],
      y: [nt.gmv, nt.ref, (GM - 1) * (nt.net_gmv) - GM * nt.disc, nt.fee, -nt.rider, -nt.pkg, -nt.fixed, 0],
      text: [
        fmtM1(nt.gmv), fmtK(nt.ref, 0), fmtM1((GM - 1) * nt.net_gmv - GM * nt.disc),
        fmtK(nt.fee, 0), fmtM1(-nt.rider), fmtK(-nt.pkg, 0), fmtM1(-nt.fixed), fmtK(nt.cm, 0)
      ],
      textposition: "outside",
      textfont: { color: C.text, size: 9.5 },
      increasing: { marker: { color: C.green } },
      decreasing: { marker: { color: C.red } },
      totals: { marker: { color: nt.cm < 0 ? C.red : C.cyan } },
      connector: { line: { color: "#475569", width: 1 } },
      hovertemplate: "<b>%{x}</b><br>₹%{y:,.2f}<extra></extra>",
    }], baseLayout({
      margin: { l: 48, r: 12, t: 18, b: 54 },
      xaxis: { tickangle: -18, tickfont: { color: C.muted, size: 9.8 }, gridcolor: "rgba(0,0,0,0)" },
      yaxis: { gridcolor: C.grid, tickprefix: "₹", tickformat: "~s", range: [Math.min(nt.cm * 1.4, -2e6), Math.max(nt.gmv * 1.18, 1e6)] },
    }), CFG);

    // Mobile-readable vertical step breakdown for Night Profit Bridge
    const wfAdj = (GM - 1) * nt.net_gmv - GM * nt.disc;
    const wfItems = [
      ["Gross GMV", nt.gmv, C.cyan, fmtM1(nt.gmv), false],
      ["Refunds", nt.ref, C.red, fmtK(nt.ref, 0), false],
      ["COGS & Disc Adj*", wfAdj, C.red, fmtM1(wfAdj), false],
      ["Delivery Fee", nt.fee, C.green, `+${fmtK(nt.fee, 0)}`, false],
      ["Rider Cost", -nt.rider, C.red, fmtM1(-nt.rider), false],
      ["Packaging (₹7)", -nt.pkg, C.red, fmtK(-nt.pkg, 0), false],
      ["Fixed Store", -nt.fixed, C.orange, fmtM1(-nt.fixed), false],
      ["Night CM", nt.cm, nt.cm < 0 ? C.red : C.green, fmtK(nt.cm, 0), true],
    ];
    const wfMax = Math.max(...wfItems.map(r => Math.abs(r[1])), 1);
    const wfMob = document.getElementById("p2-wf-mobile");
    if (wfMob) {
      wfMob.innerHTML = wfItems.map(([lbl, val, clr, txt, isTot]) => {
        const pct = Math.min(Math.max((Math.abs(val) / wfMax) * 100, 2.5), 100).toFixed(1);
        return `<div class="wf-mrow${isTot ? " total" : ""}"><div class="wf-mhead"><span>${lbl}</span><strong style="color:${clr}">${txt}</strong></div><div class="wf-mbar-bg"><div class="wf-mbar-fill" style="width:${pct}%;background:${clr}"></div></div></div>`;
      }).join("");
    }

    // 2. Total Night CM by City
    const cities = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"];
    const cCm = cities.map(c => ({ city: c, ...calcMetrics(sumMain(period, c, NIGHT), sumStoreNights(period, c, NIGHT)) }))
      .sort((a, b) => b.cm - a.cm);
    const maxNeg = Math.min(...cCm.map(r => r.cm), -10000);
    Plotly.newPlot("p2-ch-citycm", [{
      type: "bar", orientation: "h",
      y: cCm.map(r => r.city),
      x: cCm.map(r => r.cm),
      marker: { color: C.red },
      text: cCm.map(r => fmtK(r.cm, 1)),
      textposition: "outside",
      constraintext: "none",
      cliponaxis: false,
      textfont: { color: C.text, size: 10.2 },
      hovertemplate: "<b>%{y}</b><br>Night CM: ₹%{x:,.2f}<extra></extra>",
    }], baseLayout({
      margin: { l: 84, r: 30, t: 12, b: 36 },
      xaxis: { gridcolor: C.grid, tickprefix: "₹", tickformat: "~s", nticks: 4, range: [maxNeg * 1.62, 0] },
    }), CFG);

    // 3. Hour-band Waterfall
    Plotly.newPlot("p2-ch-waterfall", [{
      type: "waterfall",
      x: ["Day (06–23)", "Night (00–03)", "Total"],
      measure: ["relative", "relative", "total"],
      y: [dy.cm, nt.cm, 0],
      text: [fmtM1(dy.cm), fmtM1(nt.cm), fmtM1(dy.cm + nt.cm)],
      textposition: "outside", textfont: { color: C.text, size: 11 },
      increasing: { marker: { color: C.green } },
      decreasing: { marker: { color: C.red } },
      totals: { marker: { color: C.cyan } },
      connector: { line: { color: "#475569", width: 1 } },
    }], baseLayout({
      margin: { l: 48, r: 12, t: 16, b: 36 },
      yaxis: { gridcolor: C.grid, tickprefix: "₹", tickformat: "~s", range: [0, Math.max(dy.cm * 1.22, 1e6)] },
    }), CFG);

    // 4. Net Rev vs Total Cost
    Plotly.newPlot("p2-ch-revcost", [
      { type: "bar", name: "Net Revenue (F1)", x: ["Day", "Night"], y: [dy.net_rev, nt.net_rev], marker: { color: C.orange }, text: [fmtM1(dy.net_rev), fmtM1(nt.net_rev)], textposition: "outside", textfont: { color: C.text, size: 10.5 } },
      { type: "bar", name: "Total Cost (F1)", x: ["Day", "Night"], y: [dy.total_cost, nt.total_cost], marker: { color: C.cyan }, text: [fmtM1(dy.total_cost), fmtM1(nt.total_cost)], textposition: "outside", textfont: { color: C.text, size: 10.5 } },
    ], baseLayout({
      barmode: "group", margin: { l: 46, r: 12, t: 16, b: 50 },
      yaxis: { gridcolor: C.grid, tickprefix: "₹", tickformat: "~s", range: [0, Math.max(dy.net_rev * 1.22, 1e6)] },
      legend: { orientation: "h", y: -0.25, x: 0, font: { color: C.muted, size: 10 } },
    }), CFG);

    // 5. Cost Breakdown
    Plotly.newPlot("p2-ch-costbrk", [
      { type: "bar", name: "Rider", x: ["Day", "Night"], y: [dy.rider, nt.rider], marker: { color: C.orange } },
      { type: "bar", name: "Packaging", x: ["Day", "Night"], y: [dy.pkg, nt.pkg], marker: { color: C.cyan } },
      { type: "bar", name: "Fixed Store", x: ["Day", "Night"], y: [dy.fixed, nt.fixed], marker: { color: C.red } },
    ], baseLayout({
      barmode: "stack", margin: { l: 46, r: 12, t: 12, b: 52 },
      yaxis: { gridcolor: C.grid, tickprefix: "₹", tickformat: "~s" },
      legend: { orientation: "h", y: -0.25, x: 0, font: { color: C.muted, size: 10 } },
    }), CFG);

    // 6. Hourly Variable CM (Pre-Store, honest closed gap 04-05)
    const hrs = Array.from({ length: 24 }, (_, h) => h);
    const hVarCm = hrs.map(h => {
      const b = emptyB();
      for (const p of pList(period))
        for (const c of cList(city))
          addB(b, DATA.cube_hour[`${p}|${c}|${h}`]);
      if (!b.ord) return null;
      const ng = b.gmv + b.ref;
      const nr = GM * (ng - b.disc) + b.fee;
      return nr - b.rider - b.ord * PKG;
    });
    Plotly.newPlot("p2-ch-hourlycm", [{
      type: "bar", x: hrs, y: hVarCm,
      marker: { color: hrs.map(h => h < 4 ? C.orange : C.cyan) },
      hovertemplate: "Hour %{x:02d}:00 IST<br>Var CM: ₹%{y:,.0f}<extra></extra>",
    }], baseLayout({
      margin: { l: 48, r: 12, t: 14, b: 36 },
      xaxis: { gridcolor: C.grid, dtick: 4, range: [-0.6, 23.6] },
      yaxis: { gridcolor: C.grid, tickprefix: "₹", tickformat: "~s" },
      shapes: closedBandShape,
      annotations: [{ x: 5, y: 0.9, yref: "paper", text: "Closed", showarrow: false, font: { color: C.muted, size: 9 } }],
    }), CFG);

    // 7. Break-Even vs Actual
    const beRows = cities.map(c => ({ city: c, ...calcMetrics(sumMain(period, c, NIGHT), sumStoreNights(period, c, NIGHT)) }))
      .sort((a, b) => a.breakeven_ord - b.breakeven_ord);
    Plotly.newPlot("p2-ch-breakeven", [
      { type: "bar", orientation: "h", name: "Actual", y: beRows.map(r => r.city), x: beRows.map(r => r.ord), marker: { color: C.orange }, text: beRows.map(r => `${(r.ord / 1000).toFixed(1)}K`), textposition: "outside", textfont: { color: C.text, size: 9.5 } },
      { type: "bar", orientation: "h", name: "Break-Even", y: beRows.map(r => r.city), x: beRows.map(r => r.breakeven_ord), marker: { color: C.cyan }, text: beRows.map(r => `${(r.breakeven_ord / 1000).toFixed(1)}K`), textposition: "outside", textfont: { color: C.text, size: 9.5 } },
    ], baseLayout({
      barmode: "group", margin: { l: 82, r: 24, t: 28, b: 32 },
      xaxis: { gridcolor: C.grid, tickformat: "~s", range: [0, 14500] },
      legend: { orientation: "h", y: 1.15, x: 0, font: { color: C.muted, size: 9.5 } },
    }), CFG);

    // 8. Sensitivity Table
    document.querySelector("#p2-tbl-sens tbody").innerHTML = Object.entries(DATA.sensitivity_post_launch).map(([hb, v]) => `
      <tr>
        <td>${hb.replace(" IST", "")}</td>
        <td class="num">${fmtRs(v.f1)}</td>
        <td class="num">${fmtRs(v.f1b)}</td>
        <td class="num">${fmtRs(v.f2)}</td>
      </tr>
    `).join("");
  }

  // ---------- PAGE 3 ----------
  function renderPage3() {
    const period = document.getElementById("f-period").value;
    const city = document.getElementById("f-city").value;

    const nt = calcMetrics(sumMain(period, city, NIGHT), sumStoreNights(period, city, NIGHT));
    const dy = calcMetrics(sumMain(period, city, DAY), 0);
    const ntC = sumCust(period, city, NIGHT);
    const dyC = sumCust(period, city, DAY);
    const ntRep = ntC.c1 ? (ntC.c2 / ntC.c1) * 100 : 0;
    const dyRep = dyC.c1 ? (dyC.c2 / dyC.c1) * 100 : 0;

    document.getElementById("p3-kpi-nt-ot").textContent = fmtPct(nt.ontime_pct);
    document.getElementById("p3-kpi-dy-ot").textContent = fmtPct(dy.ontime_pct);
    document.getElementById("p3-kpi-nt-min").textContent = nt.avg_del.toFixed(2);
    document.getElementById("p3-kpi-dy-min").textContent = dy.avg_del.toFixed(2);
    document.getElementById("p3-kpi-nt-rep").textContent = fmtPct(ntRep);
    document.getElementById("p3-kpi-dy-rep").textContent = fmtPct(dyRep);

    Plotly.newPlot("p3-ch-ontimelate", [
      { type: "bar", name: "On-Time %", x: ["Day (10m SLA)", "Night (15m SLA)"], y: [dy.ontime_pct, nt.ontime_pct], marker: { color: C.cyan }, text: [fmtPct(dy.ontime_pct), fmtPct(nt.ontime_pct)], textposition: "inside", insidetextanchor: "middle", textfont: { color: "#0B1120", size: 11 } },
      { type: "bar", name: "Late %", x: ["Day (10m SLA)", "Night (15m SLA)"], y: [dy.late_pct, nt.late_pct], marker: { color: C.red }, text: [fmtPct(dy.late_pct), fmtPct(nt.late_pct)], textposition: "inside", insidetextanchor: "middle", textfont: { color: C.text, size: 11 } },
    ], baseLayout({
      barmode: "stack", margin: { l: 44, r: 12, t: 10, b: 48 },
      yaxis: { gridcolor: C.grid, ticksuffix: "%", range: [0, 102] },
    }), CFG);

    Plotly.newPlot("p3-ch-actprom", [
      { type: "bar", name: "Actual Delivery (min)", x: ["Day (06–23)", "Night (00–03)"], y: [dy.avg_del, nt.avg_del], marker: { color: C.orange }, text: [dy.avg_del.toFixed(2), nt.avg_del.toFixed(2)], textposition: "inside", insidetextanchor: "end", textfont: { color: C.text, size: 11.5 } },
      { type: "scatter", mode: "lines+markers+text", name: "Promised SLA (min)", x: ["Day (06–23)", "Night (00–03)"], y: [dy.avg_prom, nt.avg_prom], line: { color: C.cyan, width: 2.5 }, marker: { color: C.cyan, size: 8 }, text: [dy.avg_prom.toFixed(2), nt.avg_prom.toFixed(2)], textposition: "top center", textfont: { color: C.cyan, size: 11.5 } },
    ], baseLayout({
      margin: { l: 42, r: 16, t: 28, b: 36 },
      yaxis: { gridcolor: C.grid, range: [0, 18.5] },
      legend: { orientation: "h", y: 1.15, x: 0, font: { color: C.muted, size: 10 } },
    }), CFG);

    const cities = ["Bengaluru", "Gurugram", "Hyderabad", "Mumbai"];
    const dyCty = cities.map(c => calcMetrics(sumMain(period, c, DAY), 0).ontime_pct);
    const ntCty = cities.map(c => calcMetrics(sumMain(period, c, NIGHT), 0).ontime_pct);
    Plotly.newPlot("p3-ch-cityot", [
      { type: "scatter", mode: "lines+markers+text", name: "Day", x: cities, y: dyCty, line: { color: C.orange, width: 2.5 }, marker: { size: 7 }, text: dyCty.map(v => fmtPct(v)), textposition: "top center", textfont: { color: C.text, size: 10 } },
      { type: "scatter", mode: "lines+markers+text", name: "Night", x: cities, y: ntCty, line: { color: C.cyan, width: 2.5 }, marker: { size: 7 }, text: ntCty.map(v => fmtPct(v)), textposition: "top center", textfont: { color: C.text, size: 10 } },
    ], baseLayout({
      margin: { l: 44, r: 16, t: 16, b: 48 },
      yaxis: { gridcolor: C.grid, ticksuffix: "%", range: [62, 86] },
    }), CFG);

    // Hourly Delivery Time — HONEST GAP AT 04-05 (NO INTERPOLATION)
    const hrs = Array.from({ length: 24 }, (_, h) => h);
    const hrMin = hrs.map(h => {
      const b = emptyB();
      for (const p of pList(period))
        for (const c of cList(city))
          addB(b, DATA.cube_hour[`${p}|${c}|${h}`]);
      return b.ord ? b.del_min / b.ord : null;
    });
    Plotly.newPlot("p3-ch-hourlydel", [{
      type: "scatter", mode: "lines+markers", x: hrs, y: hrMin,
      line: { color: C.orange, width: 2.5 },
      marker: { color: C.orange, size: 4 },
      connectgaps: false,
      hovertemplate: "Hour %{x:02d}:00 IST<br>Avg Delivery: %{y:.2f} min<extra></extra>",
    }], baseLayout({
      margin: { l: 44, r: 16, t: 12, b: 36 },
      xaxis: { gridcolor: C.grid, dtick: 4, range: [-0.4, 23.4] },
      yaxis: { gridcolor: C.grid, range: [8.5, 13.5] },
      shapes: closedBandShape,
      annotations: [{
        x: 5, y: 12.95, xref: "x", yref: "y",
        text: "Closed<br>(0 orders)",
        showarrow: false,
        font: { color: C.muted, size: 9.5 },
      }],
    }), CFG);

    Plotly.newPlot("p3-ch-refund", [
      { type: "bar", name: "Refund GMV %", x: ["Day", "Night"], y: [dy.refund_gmv_pct, nt.refund_gmv_pct], marker: { color: C.red }, text: [fmtPct(dy.refund_gmv_pct), fmtPct(nt.refund_gmv_pct)], textposition: "outside", textfont: { color: C.text, size: 10.5 } },
      { type: "bar", name: "Refunded Ord %", x: ["Day", "Night"], y: [dy.refund_ord_pct, nt.refund_ord_pct], marker: { color: C.orange }, text: [fmtPct(dy.refund_ord_pct), fmtPct(nt.refund_ord_pct)], textposition: "outside", textfont: { color: C.text, size: 10.5 } },
    ], baseLayout({
      barmode: "group", margin: { l: 42, r: 12, t: 16, b: 50 },
      yaxis: { gridcolor: C.grid, ticksuffix: "%", range: [0, 6] },
    }), CFG);

    const ntOrdPerCust = ntC.c1 ? nt.ord / ntC.c1 : 0;
    document.querySelector("#p3-tbl-ret tbody").innerHTML = `
      <tr>
        <td class="num">${fmtInt(ntC.c1)}</td>
        <td class="num">${fmtInt(ntC.c2)}</td>
        <td class="num">${fmtInt(ntC.c1 - ntC.c2)}</td>
        <td class="num">${fmtPct(ntRep)}</td>
        <td class="num">${ntOrdPerCust.toFixed(2)}</td>
        <td class="num">${fmtPct(dyRep)}</td>
      </tr>
    `;
  }

  // ---------- PAGE 4 ----------
  function renderPage4() {
    const grp = document.getElementById("f-group").value;
    const exp = DATA.experiment;
    const fd = exp.arms.free_delivery;
    const ct = exp.arms.control;

    document.getElementById("p4-kpi-fd").textContent = fd.orders_per_user.toFixed(4);
    document.getElementById("p4-kpi-ct").textContent = ct.orders_per_user.toFixed(4);
    document.getElementById("p4-kpi-lift").textContent = `+${exp.relative_lift_pbi_display_pct.toFixed(2)}%`;
    document.getElementById("p4-kpi-act").textContent = fmtPct(exp.overall_activation_pct);
    document.getElementById("p4-kpi-vcmdiff").textContent = fmtRs(exp.var_cm_diff_per_user);
    document.getElementById("p4-kpi-impact").textContent = fmtRs(exp.adjusted_arm_impact_pbi);

    const active = grp === "All" ? ["control", "free_delivery"] : [grp];

    Plotly.newPlot("p4-ch-ordusr", [{
      type: "bar", x: active, y: active.map(a => exp.arms[a].orders_per_user),
      marker: { color: active.map(a => a === "free_delivery" ? C.orange : C.cyan) },
      text: active.map(a => exp.arms[a].orders_per_user.toFixed(4)),
      textposition: "outside", textfont: { color: C.text, size: 11 },
    }], baseLayout({ margin: { l: 42, r: 12, t: 16, b: 36 }, yaxis: { gridcolor: C.grid, range: [0, 0.92] } }), CFG);

    Plotly.newPlot("p4-ch-varcm", [{
      type: "bar", orientation: "h", y: active, x: active.map(a => exp.arms[a].var_cm_per_user),
      marker: { color: active.map(a => a === "free_delivery" ? C.orange : C.cyan) },
      text: active.map(a => `₹${exp.arms[a].var_cm_per_user.toFixed(2)}`),
      textposition: "outside", textfont: { color: C.text, size: 11 },
    }], baseLayout({ margin: { l: 86, r: 50, t: 16, b: 36 }, xaxis: { gridcolor: C.grid, tickprefix: "₹", range: [0, 48] } }), CFG);

    const wks = exp.weekly.map(r => r.week);
    const novTraces = [];
    if (grp === "All" || grp === "control") novTraces.push({ type: "scatter", mode: "lines+markers", name: "control", x: wks, y: exp.weekly.map(r => r.control_ord_per_user), line: { color: C.cyan, width: 2.5 }, marker: { size: 5 } });
    if (grp === "All" || grp === "free_delivery") novTraces.push({ type: "scatter", mode: "lines+markers", name: "free_delivery", x: wks, y: exp.weekly.map(r => r.free_delivery_ord_per_user), line: { color: C.orange, width: 2.5 }, marker: { size: 5 } });
    Plotly.newPlot("p4-ch-novelty", novTraces, baseLayout({
      margin: { l: 44, r: 12, t: 12, b: 48 },
      xaxis: { gridcolor: C.grid, dtick: 1 },
      yaxis: { gridcolor: C.grid, range: [0.072, 0.115] },
    }), CFG);

    Plotly.newPlot("p4-ch-liftdecay", [{
      type: "bar", x: wks.map(w => `W${w}`), y: exp.weekly.map(r => r.lift_pct),
      marker: { color: exp.weekly.map(r => r.lift_pct < 0 ? C.red : r.lift_pct > 20 ? C.green : C.orange) },
      text: exp.weekly.map(r => `${r.lift_pct >= 0 ? "+" : ""}${r.lift_pct.toFixed(1)}%`),
      textposition: "outside", textfont: { color: C.text, size: 9.5 },
    }], baseLayout({
      margin: { l: 38, r: 12, t: 16, b: 36 },
      yaxis: { gridcolor: C.grid, ticksuffix: "%", range: [-6, 44] },
    }), CFG);

    document.querySelector("#p4-tbl-itt tbody").innerHTML = active.map(a => {
      const r = exp.arms[a];
      return `
        <tr>
          <td>${a}</td>
          <td class="num">${fmtInt(r.assigned_users)}</td>
          <td class="num">${fmtInt(r.users_1plus)}</td>
          <td class="num">${fmtInt(r.zero_order_users)}</td>
          <td class="num">${fmtInt(r.night_orders)}</td>
          <td class="num">₹${r.gross_aov.toFixed(2)}</td>
        </tr>
      `;
    }).join("");

    const dq = DATA.data_quality_audit;
    document.getElementById("p4-dq-body").innerHTML = `
      <tr><td>Total order rows</td><td class="num">${fmtInt(dq.raw_rows)}</td><td class="num">${fmtInt(dq.clean_total)}</td><td class="num c-orange">-${fmtInt(dq.raw_rows - dq.clean_total)}</td></tr>
      <tr><td>Duplicate order rows (Q10)</td><td class="num">${fmtInt(dq.duplicates_removed)}</td><td class="num">0</td><td class="num c-orange">-${fmtInt(dq.duplicates_removed)}</td></tr>
      <tr><td>Test orders quarantined</td><td class="num">${fmtInt(dq.test_rows_raw)} raw</td><td class="num">0</td><td class="num c-orange">${fmtInt(dq.test_orders_unique)} unique</td></tr>
      <tr><td>City spelling variants</td><td class="num">${dq.city_variants_raw}</td><td class="num">${dq.cities}</td><td class="num c-green">Standardized</td></tr>
      <tr><td>UTC timestamps (Q11)</td><td class="num">${fmtInt(dq.utc_rows_raw)} (${dq.utc_pct}%)</td><td class="num">0</td><td class="num c-orange">→ IST</td></tr>
      <tr><td>Final delivered / refunded / cancelled</td><td class="num">—</td><td class="num">${fmtInt(dq.delivered)}</td><td class="num c-muted">${fmtInt(dq.refunded)} ref • ${fmtInt(dq.cancelled)} can</td></tr>
    `;
  }

  function syncTopbar() {
    const meta = PAGE_META[currentPage];
    document.getElementById("topbar-title").textContent = meta.title;
    document.getElementById("topbar-sub").textContent = meta.sub;
    ["period", "city", "week", "band", "group"].forEach(k => {
      document.getElementById(`wrap-${k}`).classList.toggle("hidden", !meta.filters.includes(k));
    });
  }

  function showPage(num) {
    currentPage = num;
    document.querySelectorAll(".page").forEach(p => p.classList.toggle("active", p.id === `page-${num}`));
    document.querySelectorAll(".nav-btn").forEach(b => b.classList.toggle("active", Number(b.dataset.target) === num));
    document.getElementById("sidebar").classList.remove("open");
    document.getElementById("mobile-backdrop").classList.add("hidden");
    syncTopbar();
    if (num === 1) renderPage1();
    if (num === 2) renderPage2();
    if (num === 3) renderPage3();
    if (num === 4) renderPage4();
    attachTableLabels();
  }

  function attachTableLabels() {
    document.querySelectorAll(".data-table").forEach(tbl => {
      const headers = Array.from(tbl.querySelectorAll("thead th")).map(th => th.textContent.trim());
      tbl.querySelectorAll("tbody tr").forEach(tr => {
        Array.from(tr.children).forEach((td, i) => {
          if (headers[i]) td.setAttribute("data-label", headers[i]);
        });
      });
    });
  }

  function rerenderActive() {
    if (currentPage === 1) renderPage1();
    if (currentPage === 2) renderPage2();
    if (currentPage === 3) renderPage3();
    if (currentPage === 4) renderPage4();
    attachTableLabels();
  }

  function resetFilters() {
    document.getElementById("f-city").value = "All";
    document.getElementById("f-week").value = "All";
    document.getElementById("f-band").value = "All";
    document.getElementById("f-group").value = "All";
    document.getElementById("f-period").value = (currentPage === 2 || currentPage === 3) ? POST : "All";
    rerenderActive();
  }

  async function loadData() {
    if (window.ZIPPTO_DATA) return window.ZIPPTO_DATA;
    const res = await fetch("data/validated_dashboard_data.json");
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
  }

  async function init() {
    try {
      DATA = await loadData();
    } catch (err) {
      const eb = document.getElementById("error-banner");
      eb.textContent = `Unable to load validated data (${err.message}).`;
      eb.classList.remove("hidden");
      return;
    }

    PRE = DATA.meta.constants.PRE;
    POST = DATA.meta.constants.POST;
    NIGHT = DATA.meta.constants.NIGHT;
    DAY = DATA.meta.constants.DAY;
    GM = DATA.meta.gross_margin_rate;
    PKG = DATA.meta.packaging_cost_per_order;
    FIXED_SN = DATA.meta.fixed_cost_per_store_night;

    populateSelect("f-period", DATA.meta.periods.map(p => [p, p]), "All");
    populateSelect("f-city", DATA.meta.cities.map(c => [c, c]), "All");
    populateSelect("f-week", [["All", "All Weeks"], ...Array.from({ length: 16 }, (_, i) => [String(i + 1), `Week ${i + 1}`])], "All");
    populateSelect("f-band", DATA.meta.bands.map(b => [b, b]), "All");
    populateSelect("f-group", DATA.meta.exp_groups.map(g => [g, g]), "All");

    ["f-period", "f-city", "f-week", "f-band", "f-group"].forEach(id => {
      document.getElementById(id).addEventListener("change", rerenderActive);
    });
    document.getElementById("reset-filters-btn").addEventListener("click", resetFilters);

    document.querySelectorAll(".nav-btn").forEach(btn => {
      btn.addEventListener("click", () => {
        const tgt = Number(btn.dataset.target);
        // Set sensible default launch period per page (P1 = All, P2 & P3 = Post-Launch)
        if (tgt === 1) document.getElementById("f-period").value = "All";
        if (tgt === 2 || tgt === 3) document.getElementById("f-period").value = POST;
        showPage(tgt);
      });
    });

    const sb = document.getElementById("sidebar");
    const bd = document.getElementById("mobile-backdrop");
    const closeSb = () => {
      sb.classList.remove("open");
      bd.classList.add("hidden");
    };
    document.getElementById("menu-toggle").addEventListener("click", () => {
      sb.classList.toggle("open");
      bd.classList.toggle("hidden", !sb.classList.contains("open"));
    });
    const sbClose = document.getElementById("sidebar-close");
    if (sbClose) sbClose.addEventListener("click", closeSb);
    bd.addEventListener("click", closeSb);
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") closeSb();
    });

    let resizeTimer = null;
    window.addEventListener("resize", () => {
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(() => {
        document.querySelectorAll(`#page-${currentPage} .plot`).forEach(el => {
          if (window.Plotly && el.data) Plotly.Plots.resize(el);
        });
      }, 150);
    });

    showPage(1);
  }

  document.addEventListener("DOMContentLoaded", init);
})();
