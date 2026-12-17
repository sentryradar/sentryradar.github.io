(function () {
  const ORDER = [
    "US_SP500",
    "US_NASDAQ",
    "US_RUT",
    "KR_KOSPI",
    "KR_KOSDAQ",
    "JP_N225",
    "CN_SSE"
  ];
  let indicesData = null;
  let activeKey = "US_SP500";
  let activeRange = "3m";
  let activeBars = [];
  let chart = null;
  let candleSeries = null;

  let conferencesData = [];
  let activeField = "전체";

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

  function getRangeBars(idxObj) {
    if (!idxObj || !Array.isArray(idxObj.bars)) return [];
    return activeRange === "3m" ? idxObj.bars.slice(-64) : idxObj.bars.slice();
  }

  function updateIndexStats(idxObj, hoverBar) {
    const statsEl = document.getElementById("index-stats");
    if (!statsEl || !idxObj) return;
    const isPos = idxObj.change >= 0;
    const sign = isPos ? "+" : "";
    const deltaClass = isPos ? "delta--up" : "delta--down";
    const ohlcBar = hoverBar || idxObj.bars[idxObj.bars.length - 1];

    statsEl.innerHTML =
      '<div class="index-stat-top">' +
        '<div class="index-stat-main">' +
          '<span class="index-name">' + escapeHtml(idxObj.country) + " " + escapeHtml(idxObj.name) + '</span>' +
          '<strong class="index-price mono">' + formatNum(idxObj.last_close, 2) + '</strong>' +
          '<span class="index-delta mono ' + deltaClass + '">' +
            sign + formatNum(idxObj.change, 2) + " (" + sign + formatNum(idxObj.change_pct, 2) + "%)" +
          '</span>' +
        '</div>' +
      '</div>' +
      '<div class="index-stat-meta mono">' +
        '<span>기준 ' + escapeHtml(ohlcBar.time) + '</span>' +
        '<span>시 ' + formatNum(ohlcBar.open, 2) + '</span>' +
        '<span>고 ' + formatNum(ohlcBar.high, 2) + '</span>' +
        '<span>저 ' + formatNum(ohlcBar.low, 2) + '</span>' +
        '<span>종 ' + formatNum(ohlcBar.close, 2) + '</span>' +
      '</div>';
  }

  function drawMonthLines() {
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

    const c = getThemeColors();
    const timeScale = chart.timeScale();
    const priceScaleWidth = chart.priceScale("right").width() || 60;
    const plotRight = w - priceScaleWidth;
    const plotBottom = Math.max(0, h - 26);

    ctx.strokeStyle = c.monthLine;
    ctx.lineWidth = 1.6;

    let prevYm = activeBars[0].time.slice(0, 7);
    for (let i = 1; i < activeBars.length; i++) {
      const ym = activeBars[i].time.slice(0, 7);
      if (ym !== prevYm) {
        prevYm = ym;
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

  function renderChart(key) {
    if (!indicesData || !indicesData.indices || !indicesData.indices[key]) return;
    activeKey = key;
    const idxObj = indicesData.indices[key];
    activeBars = getRangeBars(idxObj);
    updateIndexStats(idxObj, null);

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
          fontFamily: "'Noto Sans KR', -apple-system, BlinkMacSystemFont, sans-serif"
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
        if (!indicesData || !indicesData.indices[activeKey]) return;
        const cur = indicesData.indices[activeKey];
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
            window.requestAnimationFrame(drawMonthLines);
          }
        });
        ro.observe(container);
      }
    }

    candleSeries.setData(activeBars);
    chart.timeScale().fitContent();
    window.requestAnimationFrame(drawMonthLines);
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
    window.requestAnimationFrame(drawMonthLines);
  }

  function initIndices() {
    const tabWrap = document.getElementById("index-tabs");
    const rangeWrap = document.getElementById("range-toggle");
    if (!tabWrap) return;

    if (rangeWrap) {
      rangeWrap.querySelectorAll(".pill").forEach(function (btn) {
        btn.addEventListener("click", function () {
          rangeWrap.querySelectorAll(".pill").forEach(function (b) {
            b.classList.remove("is-active");
          });
          btn.classList.add("is-active");
          activeRange = btn.getAttribute("data-range") || "3m";
          renderChart(activeKey);
        });
      });
    }

    fetch("data/indices.json")
      .then(function (resp) {
        if (!resp.ok) throw new Error("Failed to load indices");
        return resp.json();
      })
      .then(function (data) {
        indicesData = data;
        const keys = ORDER.filter(function (k) {
          return data.indices && data.indices[k];
        });
        if (!keys.length) return;

        tabWrap.innerHTML = keys.map(function (k, idx) {
          const item = data.indices[k];
          const cls = idx === 0 ? "pill is-active" : "pill";
          return '<button class="' + cls + '" type="button" data-index-key="' + escapeHtml(k) + '">' +
            escapeHtml(item.country) + " " + escapeHtml(item.name) +
          '</button>';
        }).join("");

        tabWrap.querySelectorAll(".pill").forEach(function (btn) {
          btn.addEventListener("click", function () {
            tabWrap.querySelectorAll(".pill").forEach(function (b) {
              b.classList.remove("is-active");
            });
            btn.classList.add("is-active");
            renderChart(btn.getAttribute("data-index-key"));
          });
        });

        renderChart(keys[0]);
      })
      .catch(function () {
        const statsEl = document.getElementById("index-stats");
        if (statsEl) statsEl.textContent = "지수 데이터를 불러오지 못했습니다.";
      });
  }

  function computeDday(isoDate) {
    if (!isoDate) return { label: "일정 발표 대기", urgent: false };
    const now = new Date();
    const todayUtc = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate());
    const parts = isoDate.split("-");
    if (parts.length !== 3) return { label: isoDate, urgent: false };
    const targetUtc = Date.UTC(Number(parts[0]), Number(parts[1]) - 1, Number(parts[2]));
    const diffDays = Math.round((targetUtc - todayUtc) / 86400000);
    if (diffDays > 0) {
      return { label: "D-" + diffDays, urgent: diffDays <= 45 };
    }
    if (diffDays === 0) {
      return { label: "오늘", urgent: true };
    }
    return { label: "진행 중", urgent: true };
  }

  function renderConferences() {
    const grid = document.getElementById("conf-grid");
    if (!grid) return;

    const filtered = conferencesData.filter(function (c) {
      return activeField === "전체" || c.field === activeField;
    });

    if (!filtered.length) {
      grid.innerHTML = '<div class="empty-state">해당 분야의 예정된 학회 일정이 없습니다.</div>';
      return;
    }

    grid.innerHTML = filtered.map(function (c) {
      const dday = computeDday(c.start);
      const ddayCls = dday.urgent ? "badge badge--urgent" : "badge badge--dday";
      const dateStr = c.start ? (c.start + " ~ " + c.end) : c.date_text;
      const dlHtml = c.deadline_date
        ? '<div class="conf-meta-row"><span>주요 일정</span><strong>' + escapeHtml(c.deadline_label) + " (" + escapeHtml(c.deadline_date) + ")</strong></div>"
        : '<div class="conf-meta-row"><span>제출 마감</span><strong>공식 일정 발표 대기</strong></div>';

      return (
        '<article class="conf-card">' +
          '<div class="conf-top">' +
            '<div class="conf-badges">' +
              '<span class="badge badge--ai">' + escapeHtml(c.field) + '</span>' +
              '<span class="' + ddayCls + ' mono">' + escapeHtml(dday.label) + '</span>' +
            '</div>' +
            '<a class="conf-link" href="' + escapeHtml(c.link) + '" target="_blank" rel="noopener noreferrer">공식 사이트 &nearr;</a>' +
          '</div>' +
          '<h3 class="conf-title">' + escapeHtml(c.title) + " " + escapeHtml(c.year) + '</h3>' +
          '<p class="conf-fullname">' + escapeHtml(c.full_name) + '</p>' +
          '<div class="conf-meta">' +
            '<div class="conf-meta-row"><span>개최 기간</span><strong class="mono">' + escapeHtml(dateStr) + '</strong></div>' +
            '<div class="conf-meta-row"><span>장소</span><strong>' + escapeHtml(c.location) + '</strong></div>' +
            dlHtml +
          '</div>' +
        '</article>'
      );
    }).join("");
  }

  function initConferences() {
    const filterWrap = document.getElementById("conf-filters");
    if (!filterWrap) return;

    filterWrap.querySelectorAll(".pill").forEach(function (btn) {
      btn.addEventListener("click", function () {
        filterWrap.querySelectorAll(".pill").forEach(function (b) {
          b.classList.remove("is-active");
        });
        btn.classList.add("is-active");
        activeField = btn.getAttribute("data-field");
        renderConferences();
      });
    });

    fetch("data/conferences.json")
      .then(function (resp) {
        if (!resp.ok) throw new Error("Failed to load conferences");
        return resp.json();
      })
      .then(function (data) {
        conferencesData = Array.isArray(data.conferences) ? data.conferences : [];
        renderConferences();
      })
      .catch(function () {
        const grid = document.getElementById("conf-grid");
        if (grid) grid.innerHTML = '<div class="empty-state">컨퍼런스 캘린더 데이터를 불러오지 못했습니다.</div>';
      });
  }

  document.addEventListener("DOMContentLoaded", function () {
    initIndices();
    initConferences();

    if (typeof MutationObserver !== "undefined") {
      const mo = new MutationObserver(function () {
        applyChartTheme();
      });
      mo.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    }
  });
})();