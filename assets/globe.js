(function () {
  const canvas = document.getElementById("hero-globe");
  if (!canvas || !canvas.getContext) return;
  const ctx = canvas.getContext("2d");

  // Compact continent landmass bounds [latCenter, lonCenter, latRadius, lonRadius, weight]
  const LAND_BLOBS = [
    // North America
    [48, -104, 16, 22, 1.0],
    [36, -96, 12, 18, 0.9],
    [60, -118, 11, 24, 0.85],
    [22, -101, 8, 9, 0.75],
    // Greenland
    [72, -40, 8, 14, 0.85],
    // South America
    [-8, -60, 14, 14, 1.0],
    [-25, -62, 15, 9, 0.9],
    // Europe
    [50, 14, 10, 18, 0.95],
    [60, 18, 7, 12, 0.8],
    // Africa
    [16, 14, 15, 22, 1.0],
    [-8, 24, 16, 12, 0.95],
    [-25, 24, 9, 8, 0.85],
    // Asia & Middle East & India & SE Asia
    [54, 86, 16, 48, 1.0],
    [36, 104, 14, 24, 1.0],
    [24, 78, 12, 10, 0.9],
    [26, 46, 10, 12, 0.85],
    [14, 104, 9, 10, 0.8],
    [36, 138, 7, 6, 0.85],
    [36, 127.5, 4, 4, 0.95],
    // Australia
    [-25, 134, 11, 16, 0.95]
  ];

  function isLand(latDeg, lonDeg) {
    for (let i = 0; i < LAND_BLOBS.length; i++) {
      const b = LAND_BLOBS[i];
      const dLat = (latDeg - b[0]) / b[2];
      let dLon = lonDeg - b[1];
      if (dLon > 180) dLon -= 360;
      if (dLon < -180) dLon += 360;
      dLon = dLon / b[3];
      const dist2 = dLat * dLat + dLon * dLon;
      if (dist2 <= 1.0) return true;
    }
    return false;
  }

  // Generate Fibonacci sphere points: dense crisp dots on landmasses, sparse subtle grid on ocean
  const POINTS = [];
  const TOTAL = 1150;
  const GOLDEN_ANGLE = Math.PI * (3 - Math.sqrt(5));

  for (let i = 0; i < TOTAL; i++) {
    const y = 1 - (i / (TOTAL - 1)) * 2;
    const r = Math.sqrt(Math.max(0, 1 - y * y));
    const theta = GOLDEN_ANGLE * i;
    const x = Math.cos(theta) * r;
    const z = Math.sin(theta) * r;

    const lat = Math.asin(y) * (180 / Math.PI);
    const lon = Math.atan2(z, x) * (180 / Math.PI);
    const land = isLand(lat, lon);

    if (land || i % 7 === 0) {
      POINTS.push({
        x: x,
        y: -y,
        z: z,
        land: land,
        accent: land && i % 23 === 0
      });
    }
  }

  let width = 0;
  let height = 0;
  let dpr = 1;
  let angle = 0.55;
  const TILT = 23.4 * (Math.PI / 180);
  const cosTilt = Math.cos(TILT);
  const sinTilt = Math.sin(TILT);
  const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let rafId = null;

  function resize() {
    const rect = canvas.getBoundingClientRect();
    width = Math.max(1, rect.width);
    height = Math.max(1, rect.height);
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(width * dpr);
    canvas.height = Math.round(height * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function drawFrame() {
    ctx.clearRect(0, 0, width, height);
    const isDark = document.documentElement.getAttribute("data-theme") === "dark";

    const cx = width * 0.62;
    const cy = height * 0.49;
    const radius = Math.min(width, height) * 0.46;
    const fov = radius * 3.1;

    const cosA = Math.cos(angle);
    const sinA = Math.sin(angle);

    // Subtle soft atmospheric halo behind sphere
    const halo = ctx.createRadialGradient(cx, cy, radius * 0.15, cx, cy, radius * 1.05);
    if (isDark) {
      halo.addColorStop(0, "rgba(56, 189, 248, 0.06)");
      halo.addColorStop(0.6, "rgba(15, 23, 42, 0.03)");
      halo.addColorStop(1, "rgba(0, 0, 0, 0)");
    } else {
      halo.addColorStop(0, "rgba(15, 23, 42, 0.045)");
      halo.addColorStop(0.6, "rgba(148, 163, 184, 0.025)");
      halo.addColorStop(1, "rgba(255, 255, 255, 0)");
    }
    ctx.fillStyle = halo;
    ctx.beginPath();
    ctx.arc(cx, cy, radius * 1.05, 0, Math.PI * 2);
    ctx.fill();

    // Project and sort back-to-front so closer dots paint crisply over distant ones
    const projected = [];
    for (let i = 0; i < POINTS.length; i++) {
      const p = POINTS[i];
      // Rotate around Y axis
      const rx = p.x * cosA - p.z * sinA;
      const rz0 = p.x * sinA + p.z * cosA;
      // Apply axial tilt around X axis
      const ry = p.y * cosTilt - rz0 * sinTilt;
      const rz = p.y * sinTilt + rz0 * cosTilt;

      const scale = fov / (fov - rz * radius);
      projected.push({
        sx: cx + rx * radius * scale,
        sy: cy + ry * radius * scale,
        rz: rz,
        scale: scale,
        land: p.land,
        accent: p.accent
      });
    }

    projected.sort(function (a, b) {
      return a.rz - b.rz;
    });

    for (let i = 0; i < projected.length; i++) {
      const pt = projected[i];
      // depth in [0, 1], 0 = far back, 1 = nearest front
      const depth = (pt.rz + 1) * 0.5;
      const baseSize = pt.land ? (1.05 + depth * 2.15) : (0.65 + depth * 0.75);
      const r = baseSize * pt.scale;

      let alpha;
      if (pt.land) {
        alpha = pt.rz > 0 ? (0.22 + depth * 0.56) : (0.04 + depth * 0.14);
      } else {
        alpha = pt.rz > 0 ? (0.05 + depth * 0.1) : 0.025;
      }

      if (isDark) {
        if (pt.accent && pt.rz > 0.1) {
          ctx.fillStyle = "rgba(56, 189, 248, " + Math.min(0.85, alpha + 0.12).toFixed(3) + ")";
        } else {
          ctx.fillStyle = "rgba(226, 232, 240, " + alpha.toFixed(3) + ")";
        }
      } else {
        if (pt.accent && pt.rz > 0.1) {
          ctx.fillStyle = "rgba(29, 78, 216, " + Math.min(0.75, alpha + 0.08).toFixed(3) + ")";
        } else {
          ctx.fillStyle = "rgba(15, 23, 42, " + alpha.toFixed(3) + ")";
        }
      }

      ctx.beginPath();
      ctx.arc(pt.sx, pt.sy, r, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  function tick() {
    angle += 0.002;
    drawFrame();
    rafId = window.requestAnimationFrame(tick);
  }

  resize();
  drawFrame();

  if (!reducedMotion) {
    rafId = window.requestAnimationFrame(tick);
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