(function () {
  let metaItems = [];
  const chartCache = {};
  let activeCat = "equity";
  let activeKey = "GLOBAL_W1DOW";
  let activeRange = "3m";
  let activeBars = [];
  let chart = null;
  let candleSeries = null;
  let areaSeries = null;
  let activeSeriesKind = "candlestick";

  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c];
    });
  }

  function formatNum(val, decimals) {
    if (typeof val !== "number" || Number.isNaN(val)) return "-";
    return val.toLocaleString("en-US", {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals
    });
  }

  function getDecimals(dataset) {
    if (!dataset) return 2;
    if (dataset.symbol === "EURUSD=X" || dataset.symbol === "GBPUSD=X") return 4;
    if (dataset.chartType === "area" || dataset.category === "policy" || dataset.category === "bond" || dataset.category === "rate") return 2;
    return 2;
  }

  function getThemeColors() {
    const isDark = document.documentElement.getAttribute("data-theme") === "dark";
    return isDark
      ? {
          bg: "transparent",
          text: "#9ca3b2",
          grid: "rgba(35, 40, 54, 0.55)",
          border: "#232836",
          monthLine: "rgba(148, 163, 184, 0.34)",
          up: "#10b981",
          down: "#ef4444",
          areaLine: "#38bdf8",
          areaTop: "rgba(56, 189, 248, 0.28)",
          areaBottom: "rgba(56, 189, 248, 0.02)",
          crosshair: "#475569",
          crosshairLabel: "#232836"
        }
      : {
          bg: "transparent",
          text: "#5c6472",
          grid: "rgba(227, 230, 237, 0.7)",
          border: "#e3e6ed",
          monthLine: "rgba(71, 85, 105, 0.26)",
          up: "#059669",
          down: "#dc2626",
          areaLine: "#2563eb",
          areaTop: "rgba(37, 99, 235, 0.22)",
          areaBottom: "rgba(37, 99, 235, 0.01)",
          crosshair: "#94a3b8",
          crosshairLabel: "#e3e6ed"
        };
  }

  function syncGlobeForItem(item) {
    if (!item || !window.SentryRadarGlobe) return;
    const mode = item.globeMode || (item.category === "commodity" ? "free" : "country");
    if (mode === "pair" && Array.isArray(item.globePair) && item.globePair.length === 2) {
      window.SentryRadarGlobe.focusPair(item.globePair[0], item.globePair[1]);
    } else if (mode === "country" && item.globeCode) {
      window.SentryRadarGlobe.focusCountry(item.globeCode);
    } else {
      window.SentryRadarGlobe.setFreeRotate();
    }
  }

  function shiftIsoDate(isoDate, monthsDelta, yearsDelta) {
    const parts = String(isoDate).split("-");
    const y = Number(parts[0]);
    const m = Number(parts[1]) - 1;
    const d = Number(parts[2]);
    const dt = new Date(Date.UTC(y - (yearsDelta || 0), m - (monthsDelta || 0), d));
    return dt.toISOString().slice(0, 10);
  }

  function getRangeBars(dataset) {
    if (!dataset) return [];
    const daily = Array.isArray(dataset.daily_bars) ? dataset.daily_bars : (dataset.bars || []);
    const weekly = Array.isArray(dataset.weekly_bars) && dataset.weekly_bars.length ? dataset.weekly_bars : daily;
    const monthly = Array.isArray(dataset.monthly_bars) && dataset.monthly_bars.length ? dataset.monthly_bars : weekly;

    if (activeRange === "max") {
      return monthly.slice();
    }

    const useWeekly = activeRange === "3y" || activeRange === "5y";
    const baseSeries = useWeekly ? weekly : daily;
    if (!baseSeries.length) return [];

    const lastTime = baseSeries[baseSeries.length - 1].time;
    let cutoff = lastTime;
    if (activeRange === "1m") cutoff = shiftIsoDate(lastTime, 1, 0);
    else if (activeRange === "3m") cutoff = shiftIsoDate(lastTime, 3, 0);
    else if (activeRange === "6m") cutoff = shiftIsoDate(lastTime, 6, 0);
    else if (activeRange === "1y") cutoff = shiftIsoDate(lastTime, 0, 1);
    else if (activeRange === "3y") cutoff = shiftIsoDate(lastTime, 0, 3);
    else if (activeRange === "5y") cutoff = shiftIsoDate(lastTime, 0, 5);

    const sliced = baseSeries.filter(function (bar) {
      return bar.time >= cutoff;
    });
    if (sliced.length >= 2) return sliced;
    return baseSeries.slice(-Math.min(2, baseSeries.length));
  }

  const COUNTRY_FLAGS = {
    KR: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="12" rx="1.5" fill="#fff"/><circle cx="9" cy="6" r="3" fill="#cd2e3a"/><path d="M6 6a3 3 0 0 0 6 0z" fill="#0047a0"/></svg>',
    US: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="12" rx="1.5" fill="#b91c1c"/><path d="M0 2h18v1.5H0zm0 3.5h18V7H0zm0 3.5h18v1.5H0z" fill="#fff"/><rect width="8" height="6.5" rx="1" fill="#1e3a8a"/></svg>',
    JP: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="12" rx="1.5" fill="#fff"/><circle cx="9" cy="6" r="3.2" fill="#bc002d"/></svg>',
    CN: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="12" rx="1.5" fill="#de2910"/><circle cx="4.5" cy="4.2" r="1.5" fill="#ffde00"/><circle cx="7.4" cy="2.5" r="0.55" fill="#ffde00"/><circle cx="8.2" cy="4.0" r="0.55" fill="#ffde00"/><circle cx="7.4" cy="5.6" r="0.55" fill="#ffde00"/></svg>',
    EU: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="12" rx="1.5" fill="#1d4ed8"/><circle cx="9" cy="6" r="3.5" fill="none" stroke="#facc15" stroke-width="1.2" stroke-dasharray="1 1.3"/></svg>',
    HK: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="12" rx="1.5" fill="#dc2626"/><circle cx="9" cy="6" r="2.3" fill="#fff"/></svg>',
    TW: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="12" rx="1.5" fill="#fe0000"/><rect width="9" height="6" rx="1" fill="#000095"/><circle cx="4.5" cy="3" r="1.6" fill="#fff"/></svg>',
    IN: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="4" fill="#ff9933"/><rect y="4" width="18" height="4" fill="#fff"/><rect y="8" width="18" height="4" fill="#138808"/><circle cx="9" cy="6" r="1.4" fill="#000080"/></svg>',
    AU: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="12" rx="1.5" fill="#012169"/><rect width="8" height="5.5" fill="#c8102e"/><path d="M4 0v5.5M0 2.75h8" stroke="#fff" stroke-width="1.2"/><circle cx="13.5" cy="4.5" r="1.1" fill="#fff"/><circle cx="13.5" cy="8.5" r="0.9" fill="#fff"/></svg>',
    NZ: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="12" rx="1.5" fill="#012169"/><rect width="8" height="5.5" fill="#c8102e"/><path d="M4 0v5.5M0 2.75h8" stroke="#fff" stroke-width="1.2"/><circle cx="13.5" cy="4.5" r="1" fill="#ef4444"/><circle cx="13.5" cy="8.5" r="1" fill="#ef4444"/></svg>',
    SG: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="6" fill="#ef3340"/><rect y="6" width="18" height="6" fill="#fff"/><circle cx="4.8" cy="3" r="1.6" fill="#fff"/><circle cx="5.4" cy="3" r="1.4" fill="#ef3340"/></svg>',
    ID: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="6" fill="#ce1126"/><rect y="6" width="18" height="6" fill="#fff"/></svg>',
    MY: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="12" rx="1.5" fill="#cc0001"/><path d="M0 2h18v1.5H0zm0 3.5h18V7H0zm0 3.5h18v1.5H0z" fill="#fff"/><rect width="8.5" height="6.5" fill="#010066"/><circle cx="4.2" cy="3.2" r="1.6" fill="#ffcc00"/></svg>',
    TH: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="12" fill="#a51931"/><rect y="2" width="18" height="8" fill="#f4f5f8"/><rect y="4" width="18" height="4" fill="#2d2a4a"/></svg>',
    PH: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="6" fill="#0038a8"/><rect y="6" width="18" height="6" fill="#ce1126"/><polygon points="0,0 8,6 0,12" fill="#fff"/><circle cx="2.8" cy="6" r="1.2" fill="#fcd116"/></svg>',
    CA: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="12" fill="#ff0000"/><rect x="4.5" width="9" height="12" fill="#fff"/><circle cx="9" cy="6" r="2.2" fill="#ff0000"/></svg>',
    MX: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="6" height="12" fill="#006847"/><rect x="6" width="6" height="12" fill="#fff"/><rect x="12" width="6" height="12" fill="#ce1126"/><circle cx="9" cy="6" r="1.4" fill="#854d0e"/></svg>',
    DE: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="4" fill="#111"/><rect y="4" width="18" height="4" fill="#dd0000"/><rect y="8" width="18" height="4" fill="#ffce00"/></svg>',
    GB: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="12" fill="#012169"/><path d="M0 0l18 12M18 0L0 12" stroke="#fff" stroke-width="2"/><path d="M0 0l18 12M18 0L0 12" stroke="#c8102e" stroke-width="1"/><path d="M9 0v12M0 6h18" stroke="#fff" stroke-width="3"/><path d="M9 0v12M0 6h18" stroke="#c8102e" stroke-width="1.8"/></svg>',
    FR: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="6" height="12" fill="#002395"/><rect x="6" width="6" height="12" fill="#fff"/><rect x="12" width="6" height="12" fill="#ed2939"/></svg>',
    NL: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="4" fill="#ae1c28"/><rect y="4" width="18" height="4" fill="#fff"/><rect y="8" width="18" height="4" fill="#21468b"/></svg>',
    ES: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="12" fill="#aa151b"/><rect y="3" width="18" height="6" fill="#f1bf00"/></svg>',
    IT: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="6" height="12" fill="#009246"/><rect x="6" width="6" height="12" fill="#fff"/><rect x="12" width="6" height="12" fill="#ce2b37"/></svg>',
    CH: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="12" fill="#d52b1e"/><path d="M9 2.5v7M5.5 6h7" stroke="#fff" stroke-width="2.2"/></svg>',
    SE: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="12" fill="#006aa7"/><path d="M6.5 0v12M0 6h18" stroke="#fecc00" stroke-width="2.2"/></svg>',
    NO: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="12" fill="#ba0c2f"/><path d="M6.5 0v12M0 6h18" stroke="#fff" stroke-width="2.8"/><path d="M6.5 0v12M0 6h18" stroke="#00205b" stroke-width="1.4"/></svg>',
    DK: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="12" fill="#c60c30"/><path d="M6.5 0v12M0 6h18" stroke="#fff" stroke-width="2"/></svg>',
    BE: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="6" height="12" fill="#111"/><rect x="6" width="6" height="12" fill="#fae042"/><rect x="12" width="6" height="12" fill="#ed2939"/></svg>',
    AT: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="4" fill="#ed2939"/><rect y="4" width="18" height="4" fill="#fff"/><rect y="8" width="18" height="4" fill="#ed2939"/></svg>',
    PL: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="6" fill="#fff"/><rect y="6" width="18" height="6" fill="#dc143c"/></svg>',
    CZ: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="6" fill="#fff"/><rect y="6" width="18" height="6" fill="#d7141a"/><polygon points="0,0 8.5,6 0,12" fill="#11457e"/></svg>',
    HU: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="4" fill="#ce2939"/><rect y="4" width="18" height="4" fill="#fff"/><rect y="8" width="18" height="4" fill="#477050"/></svg>',
    RO: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="6" height="12" fill="#002b7f"/><rect x="6" width="6" height="12" fill="#fcd116"/><rect x="12" width="6" height="12" fill="#ce1126"/></svg>',
    IS: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="12" fill="#02529c"/><path d="M6.5 0v12M0 6h18" stroke="#fff" stroke-width="2.6"/><path d="M6.5 0v12M0 6h18" stroke="#dc1e35" stroke-width="1.3"/></svg>',
    TR: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="12" fill="#e30a17"/><circle cx="7.5" cy="6" r="2.8" fill="#fff"/><circle cx="8.4" cy="6" r="2.2" fill="#e30a17"/><circle cx="11.4" cy="6" r="0.9" fill="#fff"/></svg>',
    RU: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="4" fill="#fff"/><rect y="4" width="18" height="4" fill="#0039a6"/><rect y="8" width="18" height="4" fill="#d52b1e"/></svg>',
    BR: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="12" fill="#009c3b"/><polygon points="9,1.5 16,6 9,10.5 2,6" fill="#ffdf00"/><circle cx="9" cy="6" r="2.4" fill="#002776"/></svg>',
    CL: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="6" fill="#fff"/><rect y="6" width="18" height="6" fill="#d52b1e"/><rect width="7" height="6" fill="#0039a6"/><circle cx="3.5" cy="3" r="1.2" fill="#fff"/></svg>',
    CO: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="18" height="6" fill="#fcd116"/><rect y="6" width="18" height="3" fill="#003893"/><rect y="9" width="18" height="3" fill="#ce1126"/></svg>',
    PE: '<svg class="flag-ico" viewBox="0 0 18 12" aria-hidden="true"><rect width="6" height="12" fill="#d91023"/><rect x="6" width="6" height="12" fill="#fff"/><rect x="12" width="6" height="12" fill="#d91023"/></svg>'
  };

  function getFlagHtml(item) {
    if (!item) return "";
    if (item.category !== "equity" && item.category !== "policy" && item.category !== "bond") return "";
    const code = item.globeCode || "";
    return COUNTRY_FLAGS[code] || "";
  }

  function formatDisplayTitle(item) {
    if (!item) return "";
    if (item.category === "policy") return item.country;
    if (item.category === "commodity" || item.category === "fx" || !item.country || item.globeMode === "free") return item.name;
    return item.name ? (item.country + " " + item.name) : item.country;
  }

  function updateIndexStats(dataset) {
    const statsEl = document.getElementById("index-stats");
    if (!statsEl || !dataset) return;

    const isPos = dataset.change >= 0;
    const sign = isPos ? "+" : "";
    const deltaClass = isPos ? "delta--up" : "delta--down";
    const decimals = getDecimals(dataset);
    const isRate = dataset.chartType === "area" || dataset.category === "policy" || dataset.category === "bond" || dataset.category === "rate";
    const titleLabel = formatDisplayTitle(dataset);

    if (isRate) {
      const bp = dataset.change * 100;
      statsEl.innerHTML =
        '<div class="index-stat-top">' +
          '<div class="index-stat-main">' +
            getFlagHtml(dataset) +
            '<span class="index-name">' + escapeHtml(titleLabel) + '</span>' +
            '<strong class="index-price">' + formatNum(dataset.last_close, 2) + '%</strong>' +
            '<span class="index-delta ' + deltaClass + '">' +
              sign + formatNum(dataset.change, 2) + "%p (" + sign + formatNum(bp, 1) + "bp)" +
            '</span>' +
          '</div>' +
        '</div>';
      return;
    }

    const unitHtml = dataset.unit ? '<span class="index-unit">' + escapeHtml(dataset.unit) + '</span>' : '';
    statsEl.innerHTML =
      '<div class="index-stat-top">' +
        '<div class="index-stat-main">' +
          getFlagHtml(dataset) +
          '<span class="index-name">' + escapeHtml(titleLabel) + '</span>' +
          '<strong class="index-price">' + formatNum(dataset.last_close, decimals) + '</strong>' +
          unitHtml +
          '<span class="index-delta ' + deltaClass + '">' +
            sign + formatNum(dataset.change, decimals) + " (" + sign + formatNum(dataset.change_pct, 2) + "%)" +
          '</span>' +
        '</div>' +
      '</div>';
  }

  function hideChartTooltip() {
    const tip = document.getElementById("chart-tooltip");
    if (tip) tip.style.display = "none";
  }

  function updateChartTooltip(dataset, bar, pointCoord) {
    const tip = document.getElementById("chart-tooltip");
    const wrap = document.querySelector(".chart-wrap");
    if (!tip || !wrap || !dataset || !bar || !pointCoord) {
      hideChartTooltip();
      return;
    }

    const decimals = getDecimals(dataset);
    const isRate = dataset.chartType === "area" || dataset.category === "policy" || dataset.category === "bond" || dataset.category === "rate";
    if (isRate) {
      tip.innerHTML =
        '<div class="chart-tooltip__date">기준일 ' + escapeHtml(bar.time) + '</div>' +
        '<div class="chart-tooltip__row"><span>금리</span><strong>' + formatNum(bar.close, 2) + '%</strong></div>';
    } else {
      const unitStr = dataset.unit ? " " + escapeHtml(dataset.unit) : "";
      tip.innerHTML =
        '<div class="chart-tooltip__date">기준일 ' + escapeHtml(bar.time) + '</div>' +
        '<div class="chart-tooltip__row"><span>시가</span><strong>' + formatNum(bar.open, decimals) + unitStr + '</strong></div>' +
        '<div class="chart-tooltip__row"><span>고가</span><strong>' + formatNum(bar.high, decimals) + unitStr + '</strong></div>' +
        '<div class="chart-tooltip__row"><span>저가</span><strong>' + formatNum(bar.low, decimals) + unitStr + '</strong></div>' +
        '<div class="chart-tooltip__row"><span>종가</span><strong>' + formatNum(bar.close, decimals) + unitStr + '</strong></div>';
    }

    tip.style.display = "block";
    const wrapW = wrap.clientWidth;
    const wrapH = wrap.clientHeight;
    const priceScaleW = chart ? (chart.priceScale("right").width() || 60) : 60;
    const maxRight = Math.max(40, wrapW - priceScaleW - 8);
    const tipW = tip.offsetWidth || 170;
    const tipH = tip.offsetHeight || 110;

    let left = pointCoord.x + 16;
    if (left + tipW > maxRight) {
      left = pointCoord.x - tipW - 16;
    }
    left = Math.max(8, Math.min(maxRight - tipW, left));

    let top = pointCoord.y - tipH * 0.5;
    top = Math.max(8, Math.min(wrapH - tipH - 32, top));

    tip.style.left = Math.round(left) + "px";
    tip.style.top = Math.round(top) + "px";
  }

  function drawPeriodLines() {
    const overlay = document.getElementById("chart-month-overlay");
    if (!overlay || !chart || !activeBars.length) return;
    const rect = overlay.getBoundingClientRect();
    const w = Math.max(1, rect.width);
    const h = Math.max(1, rect.height);
    const dpr = Math.min(window.devicePixelRatio || 1, 2);

    overlay.width = Math.round(w * dpr);
    overlay.height = Math.round(h * dpr);
    const ctx = overlay.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);

    const isMultiYear = activeRange === "3y" || activeRange === "5y" || activeRange === "max";
    const keySliceEnd = isMultiYear ? 4 : 7;

    const c = getThemeColors();
    const timeScale = chart.timeScale();
    const priceScaleWidth = chart.priceScale("right").width() || 60;
    const plotRight = w - priceScaleWidth;
    const plotBottom = Math.max(0, h - 26);

    ctx.strokeStyle = c.monthLine;
    ctx.lineWidth = 1.6;

    let prevKey = activeBars[0].time.slice(0, keySliceEnd);
    for (let i = 1; i < activeBars.length; i++) {
      const curKey = activeBars[i].time.slice(0, keySliceEnd);
      if (curKey !== prevKey) {
        prevKey = curKey;
        const x = timeScale.timeToCoordinate(activeBars[i].time);
        if (x !== null && x > 2 && x < plotRight - 2) {
          const px = Math.round(x) + 0.5;
          ctx.beginPath();
          ctx.moveTo(px, 0);
          ctx.lineTo(px, plotBottom);
          ctx.stroke();
        }
      }
    }
  }

  function renderChartFromDataset(dataset) {
    activeKey = dataset.key;
    activeBars = getRangeBars(dataset);
    updateIndexStats(dataset);
    hideChartTooltip();

    const container = document.getElementById("index-chart-canvas");
    if (!container) return;

    if (typeof window.LightweightCharts === "undefined") {
      container.innerHTML = '<div class="empty-state">차트 라이브러리를 불러오지 못했습니다.</div>';
      return;
    }

    const c = getThemeColors();
    if (!chart) {
      chart = window.LightweightCharts.createChart(container, {
        width: container.clientWidth,
        height: container.clientHeight || 380,
        layout: {
          background: { type: "solid", color: c.bg },
          textColor: c.text,
          fontFamily: "'Pretendard Variable', Pretendard, 'Noto Sans KR', sans-serif"
        },
        grid: {
          vertLines: { color: c.grid },
          horzLines: { color: c.grid }
        },
        rightPriceScale: {
          borderColor: c.border
        },
        timeScale: {
          borderColor: c.border,
          timeVisible: false
        },
        handleScroll: {
          mouseWheel: false,
          pressedMouseMove: false,
          horzTouchDrag: false,
          vertTouchDrag: false
        },
        handleScale: {
          axisPressedMouseMove: false,
          mouseWheel: false,
          pinch: false
        },
        crosshair: {
          vertLine: { color: c.crosshair, labelBackgroundColor: c.crosshairLabel },
          horzLine: { color: c.crosshair, labelBackgroundColor: c.crosshairLabel }
        }
      });

      candleSeries = chart.addCandlestickSeries({
        upColor: c.up,
        downColor: c.down,
        borderUpColor: c.up,
        borderDownColor: c.down,
        wickUpColor: c.up,
        wickDownColor: c.down
      });

      areaSeries = chart.addAreaSeries({
        lineColor: c.areaLine,
        topColor: c.areaTop,
        bottomColor: c.areaBottom,
        lineWidth: 2.2,
        visible: false
      });

      chart.subscribeCrosshairMove(function (param) {
        const cur = chartCache[activeKey];
        if (!cur || !param || !param.time || !param.point || param.point.x < 0 || param.point.y < 0 || !param.seriesData) {
          hideChartTooltip();
          return;
        }
        const activeSeriesObj = activeSeriesKind === "area" ? areaSeries : candleSeries;
        const point = param.seriesData.get(activeSeriesObj);
        if (point) {
          if (activeSeriesKind === "area") {
            const val = typeof point.value === "number" ? point.value : point.close;
            updateChartTooltip(cur, {
              time: String(param.time),
              open: val,
              high: val,
              low: val,
              close: val
            }, param.point);
          } else {
            updateChartTooltip(cur, {
              time: String(param.time),
              open: point.open,
              high: point.high,
              low: point.low,
              close: point.close
            }, param.point);
          }
        } else {
          hideChartTooltip();
        }
      });

      if (typeof ResizeObserver !== "undefined") {
        const ro = new ResizeObserver(function () {
          if (chart && container) {
            chart.applyOptions({
              width: container.clientWidth,
              height: container.clientHeight || 380
            });
            chart.timeScale().fitContent();
            window.requestAnimationFrame(drawPeriodLines);
          }
        });
        ro.observe(container);
      }
    }

    const isArea = dataset.chartType === "area" || dataset.category === "policy" || dataset.category === "bond" || dataset.category === "rate";
    activeSeriesKind = isArea ? "area" : "candlestick";

    if (isArea) {
      candleSeries.setData([]);
      candleSeries.applyOptions({ visible: false });
      areaSeries.applyOptions({
        visible: true,
        priceFormat: { type: "custom", formatter: function (p) { return p.toFixed(2) + "%"; } }
      });
      areaSeries.setData(activeBars.map(function (b) {
        return { time: b.time, value: b.close };
      }));
    } else {
      areaSeries.setData([]);
      areaSeries.applyOptions({ visible: false });
      const decimals = getDecimals(dataset);
      candleSeries.applyOptions({
        visible: true,
        priceFormat: { type: "price", precision: decimals, minMove: Math.pow(10, -decimals) }
      });
      candleSeries.setData(activeBars);
    }

    chart.priceScale("right").applyOptions({ autoScale: true });
    chart.timeScale().resetTimeScale();
    chart.timeScale().fitContent();
    window.requestAnimationFrame(drawPeriodLines);
  }

  function loadAndRenderSymbol(key) {
    activeKey = key;
    const metaMatch = metaItems.find(function (m) { return m.key === key; });
    if (metaMatch) syncGlobeForItem(metaMatch);

    if (chartCache[key]) {
      renderChartFromDataset(chartCache[key]);
      return;
    }

    fetch("data/indices/" + encodeURIComponent(key) + ".json")
      .then(function (resp) {
        if (!resp.ok) throw new Error("HTTP " + resp.status);
        return resp.json();
      })
      .then(function (dataset) {
        chartCache[key] = dataset;
        if (activeKey === key) {
          renderChartFromDataset(dataset);
        }
      })
      .catch(function () {
        const statsEl = document.getElementById("index-stats");
        if (statsEl) statsEl.textContent = "선택한 지수 데이터를 불러오지 못했습니다.";
      });
  }

  function renderSymbolTabs(cat) {
    const tabWrap = document.getElementById("index-tabs");
    if (!tabWrap) return;

    const filtered = metaItems.filter(function (item) {
      return (item.category || "equity") === cat;
    });
    if (!filtered.length) {
      tabWrap.innerHTML = "";
      return;
    }

    const hasSectors = filtered.some(function (item) { return Boolean(item.sector); });
    if (hasSectors) {
      tabWrap.classList.add("has-sectors");
      const groups = [];
      const bySector = {};
      filtered.forEach(function (item, idx) {
        const sec = item.sector || "기타";
        if (!bySector[sec]) {
          bySector[sec] = [];
          groups.push(sec);
        }
        bySector[sec].push({ item: item, isFirst: idx === 0 });
      });
      tabWrap.innerHTML = groups.map(function (sec) {
        const pillsHtml = bySector[sec].map(function (entry) {
          const label = formatDisplayTitle(entry.item);
          const cls = entry.isFirst ? "pill is-active" : "pill";
          return '<button class="' + cls + '" type="button" data-index-key="' + escapeHtml(entry.item.key) + '">' +
            getFlagHtml(entry.item) +
            '<span>' + escapeHtml(label) + '</span>' +
          "</button>";
        }).join("");
        return '<div class="sector-group">' +
          '<span class="sector-label">' + escapeHtml(sec) + '</span>' +
          '<div class="sector-pills">' + pillsHtml + '</div>' +
        '</div>';
      }).join("");
    } else {
      tabWrap.classList.remove("has-sectors");
      tabWrap.innerHTML = filtered.map(function (item, idx) {
        const label = formatDisplayTitle(item);
        const cls = idx === 0 ? "pill is-active" : "pill";
        return '<button class="' + cls + '" type="button" data-index-key="' + escapeHtml(item.key) + '">' +
          escapeHtml(label) +
        "</button>";
      }).join("");
    }

    tabWrap.querySelectorAll(".pill").forEach(function (btn) {
      btn.addEventListener("click", function () {
        tabWrap.querySelectorAll(".pill").forEach(function (b) {
          b.classList.remove("is-active");
        });
        btn.classList.add("is-active");
        loadAndRenderSymbol(btn.getAttribute("data-index-key"));
      });
    });

    loadAndRenderSymbol(filtered[0].key);
  }

  function applyChartTheme() {
    if (!chart || !candleSeries || !areaSeries) return;
    const c = getThemeColors();
    chart.applyOptions({
      layout: {
        background: { type: "solid", color: c.bg },
        textColor: c.text
      },
      grid: {
        vertLines: { color: c.grid },
        horzLines: { color: c.grid }
      },
      rightPriceScale: { borderColor: c.border },
      timeScale: { borderColor: c.border },
      crosshair: {
        vertLine: { color: c.crosshair, labelBackgroundColor: c.crosshairLabel },
        horzLine: { color: c.crosshair, labelBackgroundColor: c.crosshairLabel }
      }
    });
    candleSeries.applyOptions({
      upColor: c.up,
      downColor: c.down,
      borderUpColor: c.up,
      borderDownColor: c.down,
      wickUpColor: c.up,
      wickDownColor: c.down
    });
    areaSeries.applyOptions({
      lineColor: c.areaLine,
      topColor: c.areaTop,
      bottomColor: c.areaBottom
    });
    window.requestAnimationFrame(drawPeriodLines);
  }

  function initIndices() {
    const catWrap = document.getElementById("market-cat-tabs");
    const rangeWrap = document.getElementById("range-toggle");

    if (rangeWrap) {
      rangeWrap.querySelectorAll(".pill").forEach(function (btn) {
        btn.addEventListener("click", function () {
          rangeWrap.querySelectorAll(".pill").forEach(function (b) {
            b.classList.remove("is-active");
          });
          btn.classList.add("is-active");
          activeRange = btn.getAttribute("data-range") || "3m";
          if (chartCache[activeKey]) {
            renderChartFromDataset(chartCache[activeKey]);
          }
        });
      });
    }

    if (catWrap) {
      catWrap.querySelectorAll(".pill").forEach(function (btn) {
        btn.addEventListener("click", function () {
          catWrap.querySelectorAll(".pill").forEach(function (b) {
            b.classList.remove("is-active");
          });
          btn.classList.add("is-active");
          activeCat = btn.getAttribute("data-cat") || "equity";
          renderSymbolTabs(activeCat);
        });
      });
    }

    fetch("data/indices_meta.json")
      .then(function (resp) {
        if (!resp.ok) throw new Error("HTTP " + resp.status);
        return resp.json();
      })
      .then(function (data) {
        metaItems = Array.isArray(data.items) ? data.items : [];
        if (!metaItems.length) {
          throw new Error("Empty indices_meta.json");
        }
        renderSymbolTabs(activeCat);
      })
      .catch(function () {
        const statsEl = document.getElementById("index-stats");
        if (statsEl) statsEl.textContent = "지수 데이터를 불러오지 못했습니다.";
      });

    if (typeof MutationObserver !== "undefined") {
      const mo = new MutationObserver(applyChartTheme);
      mo.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    }
  }

  initIndices();
})();
