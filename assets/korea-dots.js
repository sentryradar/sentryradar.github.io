(function () {
  const canvas = document.getElementById("hero-korea") || document.getElementById("hero-globe");
  if (!canvas || !canvas.getContext) return;
  const ctx = canvas.getContext("2d");

  const MAINLAND_POLY = [
    [34.32, 126.52],
    [34.78, 126.35],
    [35.38, 126.44],
    [36.02, 126.58],
    [36.75, 126.15],
    [37.24, 126.62],
    [37.75, 126.48],
    [38.12, 124.92],
    [38.74, 125.18],
    [39.48, 124.78],
    [40.06, 124.42],
    [40.66, 125.55],
    [41.45, 126.68],
    [41.80, 126.94],
    [41.45, 127.60],
    [42.02, 128.08],
    [42.45, 128.98],
    [42.94, 129.90],
    [42.28, 130.68],
    [41.76, 129.82],
    [40.70, 129.20],
    [40.00, 127.95],
    [39.15, 127.45],
    [38.62, 128.35],
    [37.75, 128.92],
    [37.05, 129.42],
    [36.05, 129.55],
    [35.50, 129.42],
    [35.08, 129.06],
    [34.82, 128.55],
    [34.72, 127.72],
    [34.48, 127.15]
  ];

  const JEJU_POLY = [
    [33.52, 126.52],
    [33.46, 126.92],
    [33.24, 126.82],
    [33.20, 126.48],
    [33.28, 126.18],
    [33.42, 126.25]
  ];

  const SEOUL = { lat: 37.5665, lon: 126.9780 };
  const CENTER_LAT = 38.05;
  const CENTER_LON = 127.55;
  const COS_LAT_REF = Math.cos(CENTER_LAT * (Math.PI / 180));
  const TILT_ROT_RAD = 44 * (Math.PI / 180);
  const COS_R = Math.cos(TILT_ROT_RAD);
  const SIN_R = Math.sin(TILT_ROT_RAD);

  const MOUNTAIN_PEAKS = [
    // Baekdu & Kaema Plateau (highest relief)
    { lat: 42.00, lon: 128.06, amp: 0.96, sLat: 0.72, sLon: 0.85 },
    { lat: 41.25, lon: 128.35, amp: 0.80, sLat: 0.85, sLon: 1.05 },
    { lat: 40.55, lon: 127.45, amp: 0.76, sLat: 0.80, sLon: 0.95 },
    // Nangnim & Myohyang Range
    { lat: 40.25, lon: 126.60, amp: 0.66, sLat: 0.75, sLon: 0.70 },
    { lat: 39.20, lon: 126.90, amp: 0.48, sLat: 0.65, sLon: 0.65 },
    // Taebaek Mountains (East Coast Spine)
    { lat: 38.65, lon: 128.10, amp: 0.74, sLat: 0.65, sLon: 0.55 },
    { lat: 38.12, lon: 128.45, amp: 0.80, sLat: 0.60, sLon: 0.52 },
    { lat: 37.35, lon: 128.85, amp: 0.76, sLat: 0.70, sLon: 0.55 },
    { lat: 36.68, lon: 129.02, amp: 0.64, sLat: 0.65, sLon: 0.52 },
    // Sobaek & Jirisan Range
    { lat: 36.15, lon: 127.95, amp: 0.50, sLat: 0.55, sLon: 0.55 },
    { lat: 35.34, lon: 127.73, amp: 0.74, sLat: 0.55, sLon: 0.62 },
    // Hallasan (Jeju)
    { lat: 33.36, lon: 126.53, amp: 0.72, sLat: 0.22, sLon: 0.30 }
  ];

  function pointInPoly(lat, lon, poly) {
    let inside = false;
    for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
      const yi = poly[i][0];
      const xi = poly[i][1];
      const yj = poly[j][0];
      const xj = poly[j][1];
      const intersect = (yi > lat) !== (yj > lat) && lon < ((xj - xi) * (lat - yi)) / (yj - yi) + xi;
      if (intersect) inside = !inside;
    }
    return inside;
  }

  function getElevation(lat, lon) {
    let total = 0.08;
    for (let i = 0; i < MOUNTAIN_PEAKS.length; i++) {
      const p = MOUNTAIN_PEAKS[i];
      const dLat = (lat - p.lat) / p.sLat;
      const dLon = (lon - p.lon) / p.sLon;
      total += p.amp * Math.exp(-(dLat * dLat + dLon * dLon) * 0.5);
    }
    return Math.min(1.0, total);
  }

  function geoToRotated(lat, lon) {
    const gx = (lon - CENTER_LON) * COS_LAT_REF;
    const gy = -(lat - CENTER_LAT);
    return {
      rx: gx * COS_R - gy * SIN_R,
      ry: gx * SIN_R + gy * COS_R
    };
  }

  const DOTS = [];
  const STEP_LAT = 0.16;
  const STEP_LON = 0.195;
  for (let lat = 33.15; lat <= 43.0; lat += STEP_LAT) {
    const rowIdx = Math.round((lat - 33.15) / STEP_LAT);
    const lonOffset = rowIdx % 2 === 1 ? STEP_LON * 0.5 : 0;
    for (let lon = 124.2 + lonOffset; lon <= 131.0; lon += STEP_LON) {
      if (pointInPoly(lat, lon, MAINLAND_POLY) || pointInPoly(lat, lon, JEJU_POLY)) {
        const pos = geoToRotated(lat, lon);
        DOTS.push({
          rx: pos.rx,
          ry: pos.ry,
          elev: getElevation(lat, lon)
        });
      }
    }
  }

  // Ulleungdo & Dokdo accent dots
  [
    { lat: 37.50, lon: 130.86, elev: 0.52 },
    { lat: 37.24, lon: 131.86, elev: 0.42 }
  ].forEach(function (island) {
    const pos = geoToRotated(island.lat, island.lon);
    DOTS.push({ rx: pos.rx, ry: pos.ry, elev: island.elev });
  });

  const seoulRot = geoToRotated(SEOUL.lat, SEOUL.lon);
  const seoulElev = getElevation(SEOUL.lat, SEOUL.lon);

  let minRx = seoulRot.rx;
  let maxRx = seoulRot.rx;
  let minRy = seoulRot.ry;
  let maxRy = seoulRot.ry;
  for (let i = 0; i < DOTS.length; i++) {
    const d = DOTS[i];
    if (d.rx < minRx) minRx = d.rx;
    if (d.rx > maxRx) maxRx = d.rx;
    if (d.ry < minRy) minRy = d.ry;
    if (d.ry > maxRy) maxRy = d.ry;
  }
  const spanRx = Math.max(0.1, maxRx - minRx);
  const spanRy = Math.max(0.1, maxRy - minRy);

  let width = 0;
  let height = 0;
  let dpr = 1;
  let wavePhase = 0;
  const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function resize() {
    const rect = canvas.getBoundingClientRect();
    width = Math.max(1, rect.width);
    height = Math.max(1, rect.height);
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(width * dpr);
    canvas.height = Math.round(height * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function lerp(a, b, t) {
    return a + (b - a) * t;
  }

  function drawFrame() {
    ctx.clearRect(0, 0, width, height);
    const isDark = document.documentElement.getAttribute("data-theme") === "dark";

    const isWide = width >= 760;
    const cardsEl = canvas.parentElement && canvas.parentElement.querySelector(".grid-2");
    let openBottom = height * 0.48;
    if (cardsEl) {
      const canvasRect = canvas.getBoundingClientRect();
      const cardsRect = cardsEl.getBoundingClientRect();
      const relTop = cardsRect.top - canvasRect.top;
      if (relTop > 120) {
        openBottom = relTop - 10;
      }
    }
    const boxLeft = isWide ? width * 0.60 : width * 0.16;
    const boxRight = isWide ? width * 0.97 : width * 0.95;
    const boxTop = isWide ? 8 : height * 0.08;
    const boxBottom = isWide ? openBottom : height * 0.90;
    const availW = Math.max(40, boxRight - boxLeft);
    const availH = Math.max(40, boxBottom - boxTop);
    const scale = Math.min(availW / spanRx, availH / spanRy);
    const originX = boxLeft + (availW - spanRx * scale) * 0.54;
    const originY = boxTop + (availH - spanRy * scale) * 0.5;
    const liftPx = Math.max(3, Math.min(9, scale * 0.15));

    // Ambient flowing radial gradient behind the peninsula
    const glowCx = originX + spanRx * scale * 0.5;
    const glowCy = originY + spanRy * scale * 0.5;
    const glowR = Math.max(availW, availH) * 0.65;
    const bgGlow = ctx.createRadialGradient(glowCx, glowCy, glowR * 0.1, glowCx, glowCy, glowR);
    if (isDark) {
      bgGlow.addColorStop(0, "rgba(56, 189, 248, 0.11)");
      bgGlow.addColorStop(0.55, "rgba(37, 99, 235, 0.045)");
      bgGlow.addColorStop(1, "rgba(0, 0, 0, 0)");
    } else {
      bgGlow.addColorStop(0, "rgba(37, 99, 235, 0.075)");
      bgGlow.addColorStop(0.55, "rgba(14, 165, 233, 0.03)");
      bgGlow.addColorStop(1, "rgba(255, 255, 255, 0)");
    }
    ctx.fillStyle = bgGlow;
    ctx.fillRect(0, 0, width, height);

    // Draw contour dots sorted back-to-front by ry for clean 2.5D relief overlap
    const rendered = new Array(DOTS.length);
    for (let i = 0; i < DOTS.length; i++) {
      const d = DOTS[i];
      const u = (d.rx - minRx) / spanRx;
      const v = 1 - (d.ry - minRy) / spanRy;
      const sx = originX + (d.rx - minRx) * scale;
      const sy = originY + (d.ry - minRy) * scale - d.elev * liftPx;
      rendered[i] = { sx: sx, sy: sy, ry: d.ry, elev: d.elev, u: u, v: v };
    }
    rendered.sort(function (a, b) {
      return a.ry - b.ry;
    });

    for (let i = 0; i < rendered.length; i++) {
      const pt = rendered[i];
      const diagGrad = 0.5 + 0.5 * Math.sin((pt.u * 0.75 + pt.v * 0.85) * 4.2 - wavePhase);
      const t = Math.min(1, pt.elev * 0.72 + diagGrad * 0.34);

      let rCol;
      let gCol;
      let bCol;
      let alpha;
      if (isDark) {
        rCol = Math.round(lerp(115, 56, t));
        gCol = Math.round(lerp(136, 206, t));
        bCol = Math.round(lerp(168, 252, t));
        alpha = isWide ? (0.34 + pt.elev * 0.44 + diagGrad * 0.16) : (0.18 + pt.elev * 0.24);
      } else {
        rCol = Math.round(lerp(100, 29, t));
        gCol = Math.round(lerp(116, 78, t));
        bCol = Math.round(lerp(139, 216, t));
        alpha = isWide ? (0.28 + pt.elev * 0.42 + diagGrad * 0.14) : (0.14 + pt.elev * 0.2);
      }

      const dotR = 1.05 + pt.elev * 1.38 + diagGrad * 0.25;
      ctx.fillStyle = "rgba(" + rCol + "," + gCol + "," + bCol + "," + Math.min(0.95, alpha).toFixed(3) + ")";
      ctx.beginPath();
      ctx.arc(pt.sx, pt.sy, dotR, 0, Math.PI * 2);
      ctx.fill();
    }

    // Capital Highlight: Seoul in vivid blue
    const seoulX = originX + (seoulRot.rx - minRx) * scale;
    const seoulY = originY + (seoulRot.ry - minRy) * scale - seoulElev * liftPx;
    const pulse = (wavePhase / (Math.PI * 2)) % 1;
    const ringR = 5.5 + pulse * 14;
    const ringAlpha = Math.max(0, 0.78 * (1 - pulse));

    ctx.save();
    const seoulGlow = ctx.createRadialGradient(seoulX, seoulY, 2, seoulX, seoulY, 22);
    seoulGlow.addColorStop(0, "rgba(37, 99, 235, 0.45)");
    seoulGlow.addColorStop(1, "rgba(37, 99, 235, 0)");
    ctx.fillStyle = seoulGlow;
    ctx.beginPath();
    ctx.arc(seoulX, seoulY, 22, 0, Math.PI * 2);
    ctx.fill();

    ctx.strokeStyle = isDark
      ? "rgba(96, 165, 250, " + ringAlpha.toFixed(3) + ")"
      : "rgba(37, 99, 235, " + ringAlpha.toFixed(3) + ")";
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.arc(seoulX, seoulY, ringR, 0, Math.PI * 2);
    ctx.stroke();

    ctx.fillStyle = isDark ? "#3b82f6" : "#2563eb";
    ctx.beginPath();
    ctx.arc(seoulX, seoulY, 4.1, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = isDark ? "#0b0e14" : "#ffffff";
    ctx.lineWidth = 1.4;
    ctx.stroke();

    ctx.font = "600 10.5px ui-monospace, SFMono-Regular, Menlo, monospace";
    const lblX = seoulX - 34;
    const lblY = seoulY - 9;
    ctx.fillStyle = isDark ? "rgba(15, 23, 42, 0.76)" : "rgba(255, 255, 255, 0.88)";
    ctx.fillRect(lblX - 4, lblY - 10, 32, 14);
    ctx.fillStyle = isDark ? "#93c5fd" : "#1d4ed8";
    ctx.fillText("서울", lblX, lblY);
    ctx.restore();
  }

  function tick() {
    wavePhase = (wavePhase + 0.022) % (Math.PI * 2);
    drawFrame();
    window.requestAnimationFrame(tick);
  }

  resize();
  drawFrame();

  if (!reducedMotion) {
    window.requestAnimationFrame(tick);
  }

  if (typeof ResizeObserver !== "undefined") {
    const ro = new ResizeObserver(function () {
      resize();
      drawFrame();
    });
    ro.observe(canvas);
  } else {
    window.addEventListener("resize", function () {
      resize();
      drawFrame();
    });
  }

  if (typeof MutationObserver !== "undefined") {
    const mo = new MutationObserver(function () {
      drawFrame();
    });
    mo.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  }
})();
