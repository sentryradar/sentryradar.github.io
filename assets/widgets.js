(function () {
  const RANGE_BAR_COUNTS = {
    "1m": { source: "daily_bars", count: 22 },
    "3m": { source: "daily_bars", count: 64 },
    "6m": { source: "daily_bars", count: 128 },
    "1y": { source: "daily_bars", count: 265 },
    "3y": { source: "weekly_bars", count: 156 },
    "5y": { source: "weekly_bars", count: 260 },
    "max": { source: "weekly_bars", count: 0 }
  };

  let metaItems = [];
  const chartCache = {};
  let activeCat = "equity";
  let activeKey = "US_SP500";
  let activeRange = "3m";
  let activeBars = [];
  let chart = null;
  let candleSeries = null;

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
          crosshair: "#94a3b8",
          crosshairLabel: "#e3e6ed"
        };
  }

  function getRangeBars(dataset) {
    if (!dataset) return [];
    const cfg = RANGE_BAR_COUNTS[activeRange] || RANGE_BAR_COUNTS["3m"];
    const series = Array.isArray(dataset[cfg.source]) && dataset[cfg.source].length
      ? dataset[cfg.source]
      : (dataset.daily_bars || dataset.bars || []);
    if (!cfg.count || cfg.count >= series.length) return series.slice();
    return series.slice(-cfg.count);
  }

  function updateIndexStats(dataset, hoverBar) {
    const statsEl = document.getElementById("index-stats");
    if (!statsEl || !dataset) return;
    const isPos = dataset.change >= 0;
    const sign = isPos ? "+" : "";
    const deltaClass = isPos ? "delta--up" : "delta--down";
    const fallbackBars = dataset.daily_bars || dataset.bars || [];
    const ohlcBar = hoverBar || (activeBars.length ? activeBars[activeBars.length - 1] : fallbackBars[fallbackBars.length - 1]);
    if (!ohlcBar) return;

    const prefix = dataset.category === "commodity" ? "" : (escapeHtml(dataset.country) + " ");
    statsEl.innerHTML =
      '<div class="index-stat-top">' +
        '<div class="index-stat-main">' +
          '<span class="index-name">' + prefix + escapeHtml(dataset.name) + '</span>' +
          '<strong class="index-price">' + formatNum(dataset.last_close, 2) + '</strong>' +
          '<span class="index-delta ' + deltaClass + '">' +
            sign + formatNum(dataset.change, 2) + " (" + sign + formatNum(dataset.change_pct, 2) + "%)" +
          '</span>' +
        '</div>' +
      '</div>' +
      '<div class="index-stat-meta">' +
        '<span>기준 ' + escapeHtml(ohlcBar.time) + '</span>' +
        '<span>시 ' + formatNum(ohlcBar.open, 2) + '</span>' +
        '<span>고 ' + formatNum(ohlcBar.high, 2) + '</span>' +
        '<span>저 ' + formatNum(ohlcBar.low, 2) + '</span>' +
        '<span>종 ' + formatNum(ohlcBar.close, 2) + '</span>' +
      '</div>';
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

    const isWeekly = activeRange === "3y" || activeRange === "5y" || activeRange === "max";
    const keySliceEnd = isWeekly ? 4 : 7;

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
    updateIndexStats(dataset, null);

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
        height: container.clientHeight || 300,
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

      chart.subscribeCrosshairMove(function (param) {
        const cur = chartCache[activeKey];
        if (!cur) return;
        if (!param || !param.time || !param.seriesData) {
          updateIndexStats(cur, null);
          return;
        }
        const bar = param.seriesData.get(candleSeries);
        if (bar) {
          updateIndexStats(cur, {
            time: String(param.time),
            open: bar.open,
            high: bar.high,
            low: bar.low,
            close: bar.close
          });
        } else {
          updateIndexStats(cur, null);
        }
      });

      if (typeof ResizeObserver !== "undefined") {
        const ro = new ResizeObserver(function () {
          if (chart && container) {
            chart.applyOptions({
              width: container.clientWidth,
              height: container.clientHeight || 300
            });
            chart.timeScale().fitContent();
            window.requestAnimationFrame(drawPeriodLines);
          }
        });
        ro.observe(container);
      }
    }

    candleSeries.setData(activeBars);
    chart.timeScale().fitContent();
    window.requestAnimationFrame(drawPeriodLines);
  }

  function loadAndRenderSymbol(key) {
    activeKey = key;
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

    tabWrap.innerHTML = filtered.map(function (item, idx) {
      const label = item.category === "commodity"
        ? item.name
        : (item.country + " " + item.name);
      const cls = idx === 0 ? "pill is-active" : "pill";
      return '<button class="' + cls + '" type="button" data-index-key="' + escapeHtml(item.key) + '">' +
        escapeHtml(label) +
      "</button>";
    }).join("");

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
    if (!chart || !candleSeries) return;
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
        if (!resp.ok) throw new Error("Failed to load indices metadata");
        return resp.json();
      })
      .then(function (data) {
        metaItems = Array.isArray(data.items) ? data.items : [];
        renderSymbolTabs(activeCat);
      })
      .catch(function () {
        const statsEl = document.getElementById("index-stats");
        if (statsEl) statsEl.textContent = "지수 데이터를 불러오지 못했습니다.";
      });
  }

  document.addEventListener("DOMContentLoaded", function () {
    initIndices();

    if (typeof MutationObserver !== "undefined") {
      const mo = new MutationObserver(function () {
        applyChartTheme();
      });
      mo.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    }
  });
})();
