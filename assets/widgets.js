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
          bg: "#121620",
          text: "#9ca3b2",
          grid: "#1d2230",
          border: "#232836",
          up: "#10b981",
          down: "#ef4444",
          crosshair: "#475569"
        }
      : {
          bg: "#ffffff",
          text: "#5c6472",
          grid: "#eff1f5",
          border: "#e3e6ed",
          up: "#059669",
          down: "#dc2626",
          crosshair: "#94a3b8"
        };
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
        '<span class="index-stat-date mono">기준 ' + escapeHtml(ohlcBar.time) + '</span>' +
      '</div>' +
      '<div class="index-stat-meta mono">' +
        '<span>시 ' + formatNum(ohlcBar.open, 2) + '</span>' +
        '<span>고 ' + formatNum(ohlcBar.high, 2) + '</span>' +
        '<span>저 ' + formatNum(ohlcBar.low, 2) + '</span>' +
        '<span>종 ' + formatNum(ohlcBar.close, 2) + '</span>' +
        '<span>3개월 범위 ' + formatNum(idxObj.low_3m, 2) + " ~ " + formatNum(idxObj.high_3m, 2) + '</span>' +
      '</div>';
  }

  function renderChart(key) {
    if (!indicesData || !indicesData.indices || !indicesData.indices[key]) return;
    activeKey = key;
    const idxObj = indicesData.indices[key];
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
          pressedMouseMove: true,
          horzTouchDrag: true,
          vertTouchDrag: false
        },
        handleScale: {
          axisPressedMouseMove: false,
          mouseWheel: false,
          pinch: false
        },
        crosshair: {
          vertLine: { color: c.crosshair, labelBackgroundColor: c.border },
          horzLine: { color: c.crosshair, labelBackgroundColor: c.border }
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
          }
        });
        ro.observe(container);
      }
    }

    candleSeries.setData(idxObj.bars);
    chart.timeScale().fitContent();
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
        vertLine: { color: c.crosshair, labelBackgroundColor: c.border },
        horzLine: { color: c.crosshair, labelBackgroundColor: c.border }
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
  }

  function initIndices() {
    const tabWrap = document.getElementById("index-tabs");
    if (!tabWrap) return;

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