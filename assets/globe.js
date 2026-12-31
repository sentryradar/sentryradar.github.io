(function () {
  const canvas = document.getElementById("hero-globe");
  if (!canvas || !canvas.getContext) return;
  const ctx = canvas.getContext("2d");

  const LAND_POLYGONS = [
    [
      [71.3, -156.5], [70.4, -148.0], [69.6, -139.0], [69.4, -130.0], [68.8, -120.0],
      [68.3, -108.0], [67.5, -96.0], [64.2, -84.5], [62.5, -78.0], [59.8, -77.5],
      [55.0, -79.0], [52.0, -79.0], [54.5, -70.0], [58.5, -64.0], [53.2, -55.8],
      [47.5, -52.7], [46.6, -54.0], [45.5, -61.0], [44.6, -63.6], [43.5, -66.0],
      [45.0, -67.0], [43.6, -70.2], [42.0, -70.0], [41.3, -71.5], [40.6, -73.9],
      [39.2, -74.6], [37.0, -76.0], [35.2, -75.5], [33.8, -78.0], [32.1, -80.8],
      [30.5, -81.4], [25.8, -80.1], [25.1, -81.1], [27.5, -82.7], [29.8, -84.0],
      [30.2, -88.0], [29.2, -90.0], [29.4, -94.8], [27.6, -97.2], [25.9, -97.1],
      [22.2, -97.8], [19.2, -96.1], [18.4, -93.2], [19.8, -90.6], [21.3, -89.6],
      [21.4, -86.8], [18.5, -88.2], [15.8, -88.0], [15.8, -84.5], [14.5, -83.2],
      [11.0, -83.7], [9.5, -82.5], [9.0, -79.5], [8.2, -78.0], [7.5, -80.5],
      [8.5, -83.2], [10.8, -85.7], [13.2, -88.5], [14.5, -92.2], [16.0, -95.2],
      [16.8, -100.0], [18.8, -103.8], [21.5, -105.5], [24.8, -108.0], [28.5, -111.5],
      [31.5, -114.2], [28.0, -112.8], [23.2, -109.7], [26.8, -113.5], [30.0, -115.8],
      [32.7, -117.2], [34.4, -120.5], [37.8, -122.5], [40.4, -124.4], [43.4, -124.4],
      [46.2, -124.0], [48.4, -124.7], [50.8, -127.8], [54.2, -130.5], [57.1, -135.4],
      [60.2, -146.5], [59.5, -151.5], [55.2, -162.5], [58.8, -162.0], [60.5, -165.2],
      [63.2, -164.5], [64.6, -166.2], [66.2, -162.0], [68.8, -166.0]
    ],
    [
      [83.0, -34.0], [81.5, -18.0], [77.0, -18.5], [70.5, -22.0], [65.5, -38.0],
      [60.0, -44.0], [64.0, -51.8], [70.0, -54.0], [76.5, -68.5], [81.5, -56.0]
    ],
    [[23.2, -84.8], [23.1, -80.5], [21.5, -76.5], [20.1, -74.2], [19.9, -77.5], [21.8, -82.5]],
    [
      [12.2, -71.8], [10.6, -67.0], [10.5, -62.0], [8.5, -59.8], [5.8, -55.0],
      [4.5, -52.0], [1.2, -49.5], [-1.5, -45.0], [-3.8, -38.5], [-5.5, -35.2],
      [-8.2, -34.9], [-13.0, -38.5], [-18.5, -39.7], [-22.9, -42.0], [-24.0, -46.2],
      [-28.5, -48.8], [-32.2, -52.1], [-35.0, -56.2], [-38.0, -57.5], [-41.0, -63.0],
      [-43.5, -65.2], [-47.5, -65.8], [-51.5, -69.0], [-54.8, -66.8], [-54.5, -72.0],
      [-50.5, -75.0], [-46.0, -75.2], [-41.5, -74.0], [-37.0, -73.5], [-33.0, -71.6],
      [-27.0, -70.9], [-20.2, -70.2], [-17.5, -71.5], [-14.0, -76.2], [-12.0, -77.2],
      [-8.0, -79.2], [-4.8, -81.3], [-2.2, -80.9], [2.0, -78.8], [7.5, -77.5], [9.5, -76.0]
    ],
    [
      [36.1, -5.5], [37.0, -8.9], [38.7, -9.5], [41.5, -8.8], [43.1, -9.3],
      [43.6, -5.8], [43.4, -1.8], [45.6, -1.2], [47.5, -3.0], [48.5, -4.7],
      [49.6, -1.8], [50.9, 1.8], [52.0, 4.2], [53.4, 6.8], [54.2, 8.8],
      [57.1, 8.6], [57.7, 10.6], [55.4, 12.6], [56.2, 12.5], [59.0, 10.5],
      [58.0, 7.0], [60.5, 5.0], [63.5, 8.5], [68.2, 14.5], [71.1, 25.8],
      [70.2, 31.0], [67.8, 40.8], [66.2, 43.0], [68.5, 52.0], [69.0, 60.5],
      [60.0, 60.0], [54.0, 58.0], [47.0, 48.0], [44.0, 40.0], [41.6, 41.6],
      [41.2, 29.1], [39.5, 26.2], [38.0, 24.0], [36.8, 22.5], [38.2, 21.5],
      [40.5, 19.4], [43.5, 16.2], [45.5, 13.8], [44.0, 12.6], [42.0, 15.0],
      [40.2, 18.4], [38.0, 16.1], [39.2, 13.6], [41.8, 12.2], [44.4, 8.9],
      [43.3, 5.4], [42.4, 3.2], [41.4, 2.2], [39.5, -0.3], [37.6, -0.7], [36.5, -4.5]
    ],
    [
      [58.6, -4.8], [58.5, -3.0], [57.6, -1.8], [56.0, -2.6], [54.5, -0.6],
      [52.8, 1.7], [51.2, 1.4], [50.1, -5.6], [51.5, -4.8], [53.4, -3.1], [56.5, -6.1]
    ],
    [[55.2, -7.5], [54.8, -5.6], [52.2, -6.3], [51.5, -9.8], [53.5, -10]],
    [[66.5, -24.5], [66.2, -16.0], [65.3, -13.5], [64.2, -14.5], [63.4, -19.0], [63.9, -22.8], [64.9, -24.0], [65.8, -24.5]],
    [
      [35.8, -5.8], [36.8, 3.0], [37.2, 10.2], [33.5, 11.2], [32.8, 13.2],
      [30.8, 20.0], [31.6, 25.2], [31.4, 32.5], [27.0, 34.0], [21.5, 37.0],
      [15.6, 39.6], [11.8, 51.3], [5.0, 48.2], [0.0, 42.8], [-4.5, 39.5],
      [-10.5, 40.5], [-16.0, 40.0], [-24.0, 35.4], [-29.8, 31.1], [-34.0, 25.6],
      [-34.8, 20.0], [-33.0, 17.9], [-26.6, 15.1], [-18.0, 11.8], [-12.5, 13.4],
      [-6.0, 12.2], [-0.5, 9.3], [4.0, 9.2], [6.4, 3.4], [4.8, -2.0],
      [5.2, -7.5], [10.0, -14.2], [14.7, -17.5], [21.0, -17.0], [28.0, -13.0], [34.0, -7.0]
    ],
    [[-12.0, 49.3], [-16.0, 50.0], [-24.5, 47.2], [-25.2, 44.1], [-17.5, 44.0]],
    [
      [41.2, 29.1], [41.6, 41.6], [44.0, 40.0], [47.0, 48.0], [54.0, 58.0],
      [68.0, 60.0], [72.5, 72.0], [76.5, 102.0], [73.5, 128.0], [70.2, 155.0],
      [68.5, 178.0], [65.0, 178.0], [60.0, 166.0], [52.0, 156.5], [56.5, 160.5],
      [60.5, 150.0], [58.0, 140.0], [54.0, 137.0], [52.2, 141.2], [46.0, 138.0],
      [42.5, 130.7], [40.1, 124.4], [38.9, 121.6], [40.0, 119.5], [38.5, 117.7],
      [37.5, 122.4], [35.5, 119.8], [32.0, 121.8], [30.0, 121.5], [26.0, 119.8],
      [22.4, 114.2], [20.5, 110.2], [21.5, 108.0], [17.0, 107.2], [11.0, 109.2],
      [9.0, 105.0], [13.5, 100.5], [7.0, 101.6], [3.8, 103.5], [1.2, 103.9], [1.6, 102.5], [3.0, 101.1], [5.5, 100.2], [7.8, 98.4],
      [16.5, 97.0], [22.0, 91.8], [20.0, 86.5], [13.0, 80.3], [8.1, 77.5],
      [15.0, 74.0], [21.0, 72.5], [24.8, 67.0], [25.5, 57.0], [26.5, 56.0],
      [24.0, 54.0], [22.5, 59.8], [13.0, 45.0], [15.0, 41.0], [28.0, 34.5],
      [31.5, 32.5], [36.0, 36.0], [36.5, 27.0], [40.0, 26.0]
    ],
    [
      [42.9, 129.9], [42.3, 130.7], [41.7, 129.8], [40.0, 127.9], [39.1, 127.4],
      [38.6, 128.4], [37.8, 128.9], [36.1, 129.5], [35.1, 129.1], [34.3, 126.5],
      [35.8, 126.5], [36.7, 126.2], [37.7, 126.5], [38.1, 124.9], [39.6, 125.2],
      [40.1, 124.4], [41.5, 126.7], [42.0, 128.1]
    ],
    [[33.52, 126.52], [33.44, 126.92], [33.22, 126.80], [33.22, 126.22], [33.42, 126.24]],
    [[45.4, 141.9], [44.1, 145.2], [42.8, 144.4], [41.5, 141.0], [42.5, 139.9], [44.2, 141.5]],
    [
      [41.4, 141.3], [39.7, 142.0], [38.2, 141.5], [36.5, 140.7], [35.6, 140.8],
      [35.2, 139.7], [34.6, 138.2], [33.5, 135.8], [34.5, 135.3], [34.0, 133.5],
      [34.0, 131.0], [35.4, 132.5], [35.6, 135.2], [36.8, 136.8], [37.9, 139.0],
      [39.8, 139.9], [41.2, 140.4]
    ],
    [[33.9, 130.8], [32.9, 131.9], [31.2, 130.8], [32.1, 129.9], [33.4, 129.7]],
    [[25.2, 121.6], [23.8, 121.6], [22.0, 120.8], [23.6, 120.1]],
    [[18.5, 121.5], [14.5, 122.2], [7.0, 126.2], [6.5, 122.0], [14.2, 120.0]],
    [[5.5, 95.5], [-1.0, 104.2], [-6.0, 105.8], [-3.5, 101.5], [2.5, 97.5]],
    [[-6.0, 106.0], [-6.8, 114.2], [-8.5, 114.5], [-7.8, 106.5]],
    [[6.8, 117.0], [1.2, 118.5], [-3.8, 115.8], [-3.2, 110.2], [1.8, 109.5], [5.0, 115.0]],
    [[-1.0, 131.0], [-5.5, 141.5], [-10.2, 150.2], [-6.0, 147.0], [-2.5, 138.0]],
    [
      [-11.0, 142.3], [-15.5, 145.3], [-24.5, 152.5], [-33.8, 151.3], [-37.8, 149.8],
      [-38.5, 144.8], [-35.2, 138.5], [-32.0, 133.5], [-33.8, 122.0], [-34.2, 115.1],
      [-28.0, 114.1], [-21.8, 114.1], [-17.8, 122.2], [-12.4, 130.8], [-12.2, 136.8],
      [-15.5, 136.2], [-17.5, 140.8], [-12.0, 141.8]
    ],
    [[-34.5, 173.0], [-38.0, 178.4], [-41.4, 175.2], [-46.5, 168.5], [-43.0, 170.5], [-37.0, 174.5]]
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

  function isLand(latDeg, lonDeg) {
    for (let i = 0; i < LAND_POLYGONS.length; i++) {
      if (pointInPoly(latDeg, lonDeg, LAND_POLYGONS[i])) return true;
    }
    return false;
  }

  const POINTS = [];
  const TOTAL = 11500;
  const GOLDEN_ANGLE = Math.PI * (3 - Math.sqrt(5));
  for (let i = 0; i < TOTAL; i++) {
    const y = 1 - (i / (TOTAL - 1)) * 2;
    const r = Math.sqrt(Math.max(0, 1 - y * y));
    const theta = GOLDEN_ANGLE * i;
    const latDeg = Math.asin(y) * (180 / Math.PI);
    let lonDeg = (theta * (180 / Math.PI)) % 360;
    if (lonDeg > 180) lonDeg -= 360;
    if (lonDeg < -180) lonDeg += 360;

    const land = isLand(latDeg, lonDeg);
    if (land || i % 24 === 0) {
      POINTS.push({
        latRad: latDeg * (Math.PI / 180),
        lonRad: lonDeg * (Math.PI / 180),
        cosLat: r,
        sinLat: y,
        land: land
      });
    }
  }

  const COUNTRY_COORDS = {
    KR: { lat: 37.57, lon: 126.98, label: "서울" },
    US: { lat: 38.90, lon: -77.04, label: "워싱턴 D.C." },
    JP: { lat: 35.68, lon: 139.69, label: "도쿄" },
    CN: { lat: 39.90, lon: 116.40, label: "베이징" },
    HK: { lat: 22.32, lon: 114.17, label: "홍콩" },
    TW: { lat: 25.03, lon: 121.57, label: "타이베이" },
    IN: { lat: 28.61, lon: 77.21, label: "뉴델리" },
    AU: { lat: -35.28, lon: 149.13, label: "캔버라" },
    NZ: { lat: -41.29, lon: 174.78, label: "웰링턴" },
    SG: { lat: 1.35, lon: 103.82, label: "싱가포르" },
    ID: { lat: -6.21, lon: 106.85, label: "자카르타" },
    MY: { lat: 3.14, lon: 101.69, label: "쿠알라룸푸르" },
    TH: { lat: 13.76, lon: 100.50, label: "방콕" },
    PH: { lat: 14.60, lon: 120.98, label: "마닐라" },
    EU: { lat: 50.11, lon: 8.68, label: "프랑크푸르트" },
    DE: { lat: 52.52, lon: 13.40, label: "베를린" },
    GB: { lat: 51.51, lon: -0.13, label: "런던" },
    FR: { lat: 48.86, lon: 2.35, label: "파리" },
    NL: { lat: 52.37, lon: 4.90, label: "암스테르담" },
    ES: { lat: 40.42, lon: -3.70, label: "마드리드" },
    IT: { lat: 41.90, lon: 12.50, label: "로마" },
    BE: { lat: 50.85, lon: 4.35, label: "브뤼셀" },
    AT: { lat: 48.21, lon: 16.37, label: "빈" },
    IE: { lat: 53.35, lon: -6.26, label: "더블린" },
    PT: { lat: 38.72, lon: -9.14, label: "리스본" },
    GR: { lat: 37.98, lon: 23.73, label: "아테네" },
    FI: { lat: 60.17, lon: 24.94, label: "헬싱키" },
    RS: { lat: 44.79, lon: 20.45, label: "베오그라드" },
    CH: { lat: 46.95, lon: 7.45, label: "베른" },
    SE: { lat: 59.33, lon: 18.07, label: "스톡홀름" },
    NO: { lat: 59.91, lon: 10.75, label: "오슬로" },
    DK: { lat: 55.68, lon: 12.57, label: "코펜하겐" },
    PL: { lat: 52.23, lon: 21.01, label: "바르샤바" },
    CZ: { lat: 50.08, lon: 14.44, label: "프라하" },
    HU: { lat: 47.50, lon: 19.04, label: "부다페스트" },
    RO: { lat: 44.43, lon: 26.10, label: "부쿠레슈티" },
    IS: { lat: 64.15, lon: -21.94, label: "레이캬비크" },
    TR: { lat: 39.93, lon: 32.86, label: "앙카라" },
    LT: { lat: 54.69, lon: 25.28, label: "빌뉴스" },
    EE: { lat: 59.44, lon: 24.75, label: "탈린" },
    LV: { lat: 56.95, lon: 24.11, label: "리가" },
    RU: { lat: 55.76, lon: 37.62, label: "모스크바" },
    BR: { lat: -15.79, lon: -47.88, label: "브라질리아" },
    CL: { lat: -33.45, lon: -70.67, label: "산티아고" },
    CO: { lat: 4.71, lon: -74.07, label: "보고타" },
    PE: { lat: -12.05, lon: -77.04, label: "리마" },
    CA: { lat: 45.42, lon: -75.70, label: "오타와" },
    MX: { lat: 19.43, lon: -99.13, label: "멕시코시티" },
    VN: { lat: 21.03, lon: 105.85, label: "하노이" },
    BN: { lat: 4.90, lon: 114.94, label: "반다르스리브가완" },
    PK: { lat: 33.68, lon: 73.05, label: "이슬라마바드" },
    BD: { lat: 23.81, lon: 90.41, label: "다카" },
    MN: { lat: 47.92, lon: 106.91, label: "울란바토르" },
    KZ: { lat: 51.17, lon: 71.45, label: "아스타나" },
    AR: { lat: -34.60, lon: -58.38, label: "부에노스아이레스" },
    AE: { lat: 24.45, lon: 54.38, label: "아부다비" },
    SA: { lat: 24.71, lon: 46.68, label: "리야드" },
    QA: { lat: 25.29, lon: 51.53, label: "도하" },
    KW: { lat: 29.38, lon: 47.98, label: "쿠웨이트시티" },
    BH: { lat: 26.23, lon: 50.59, label: "마나마" },
    JO: { lat: 31.95, lon: 35.93, label: "암만" },
    IL: { lat: 31.77, lon: 35.21, label: "예루살렘" },
    EG: { lat: 30.04, lon: 31.24, label: "카이로" },
    ZA: { lat: -25.75, lon: 28.23, label: "프리토리아" }
  };

  const DEFAULT_LAT_RAD = 24 * (Math.PI / 180);
  let centerLat = DEFAULT_LAT_RAD;
  let targetCenterLat = DEFAULT_LAT_RAD;
  let centerLon = 127 * (Math.PI / 180);
  let targetCenterLon = null;
  let activePins = [];
  let activePair = null;
  let pulsePhase = 0;
  let arcPhase = 0;

  let width = 0;
  let height = 0;
  let dpr = 1;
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

  function toVec3(latDeg, lonDeg) {
    const lat = latDeg * (Math.PI / 180);
    const lon = lonDeg * (Math.PI / 180);
    return [
      Math.cos(lat) * Math.cos(lon),
      Math.cos(lat) * Math.sin(lon),
      Math.sin(lat)
    ];
  }

  function vecToLatLon(v) {
    const norm = Math.hypot(v[0], v[1], v[2]) || 1;
    const x = v[0] / norm;
    const y = v[1] / norm;
    const z = v[2] / norm;
    return {
      lat: Math.asin(Math.max(-1, Math.min(1, z))) * (180 / Math.PI),
      lon: Math.atan2(y, x) * (180 / Math.PI)
    };
  }

  function slerpVec(a, b, t) {
    const dot = Math.max(-1, Math.min(1, a[0] * b[0] + a[1] * b[1] + a[2] * b[2]));
    const omega = Math.acos(dot);
    if (omega < 1e-4) {
      return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
    }
    const sinO = Math.sin(omega);
    const s0 = Math.sin((1 - t) * omega) / sinO;
    const s1 = Math.sin(t * omega) / sinO;
    return [a[0] * s0 + b[0] * s1, a[1] * s0 + b[1] * s1, a[2] * s0 + b[2] * s1];
  }

  function projectGeo(latRad, lonRad, cosCLat, sinCLat, cLon, cx, cy, radius, fov) {
    return projectPrecomputed(Math.cos(latRad), Math.sin(latRad), lonRad, cosCLat, sinCLat, cLon, cx, cy, radius, fov);
  }

  function projectPrecomputed(cosLat, sinLat, lonRad, cosCLat, sinCLat, cLon, cx, cy, radius, fov) {
    const dLon = lonRad - cLon;
    const rx = cosLat * Math.sin(dLon);
    const y0 = -sinLat;
    const z0 = cosLat * Math.cos(dLon);

    const ry = y0 * cosCLat + z0 * sinCLat;
    const rz = -y0 * sinCLat + z0 * cosCLat;
    const scale = fov / (fov - rz * radius);
    return {
      sx: cx + rx * radius * scale,
      sy: cy + ry * radius * scale,
      rz: rz,
      scale: scale
    };
  }

  function drawGraticule(cx, cy, radius, fov, cosCLat, sinCLat, cLon, isDark) {
    ctx.save();
    ctx.strokeStyle = isDark ? "rgba(148, 163, 184, 0.18)" : "rgba(30, 41, 59, 0.22)";
    ctx.lineWidth = 1.1;
    ctx.beginPath();
    ctx.arc(cx, cy, radius * 1.01, 0, Math.PI * 2);
    ctx.stroke();

    ctx.strokeStyle = isDark ? "rgba(148, 163, 184, 0.09)" : "rgba(30, 41, 59, 0.12)";
    ctx.lineWidth = 0.8;

    const latLines = [0, 30, -30, 60, -60];
    for (let l = 0; l < latLines.length; l++) {
      const phi = latLines[l] * (Math.PI / 180);
      const cosP = Math.cos(phi);
      const sinP = Math.sin(phi);
      let drawing = false;
      ctx.beginPath();
      for (let s = 0; s <= 72; s++) {
        const lam = (s / 72) * Math.PI * 2 - Math.PI;
        const pt = projectPrecomputed(cosP, sinP, lam, cosCLat, sinCLat, cLon, cx, cy, radius, fov);
        if (pt.rz > -0.02) {
          if (!drawing) {
            ctx.moveTo(pt.sx, pt.sy);
            drawing = true;
          } else {
            ctx.lineTo(pt.sx, pt.sy);
          }
        } else {
          drawing = false;
        }
      }
      ctx.stroke();
    }

    for (let m = 0; m < 8; m++) {
      const lam = (m / 8) * Math.PI * 2 - Math.PI;
      let drawing = false;
      ctx.beginPath();
      for (let s = 0; s <= 48; s++) {
        const phi = -Math.PI / 2 + (s / 48) * Math.PI;
        const pt = projectGeo(phi, lam, cosCLat, sinCLat, cLon, cx, cy, radius, fov);
        if (pt.rz > -0.02) {
          if (!drawing) {
            ctx.moveTo(pt.sx, pt.sy);
            drawing = true;
          } else {
            ctx.lineTo(pt.sx, pt.sy);
          }
        } else {
          drawing = false;
        }
      }
      ctx.stroke();
    }
    ctx.restore();
  }

  function drawGreatCircleArc(codeA, codeB, cosCLat, sinCLat, cx, cy, radius, fov, isDark) {
    const cA = COUNTRY_COORDS[codeA];
    const cB = COUNTRY_COORDS[codeB];
    if (!cA || !cB) return;

    const vA = toVec3(cA.lat, cA.lon);
    const vB = toVec3(cB.lat, cB.lon);
    const steps = 48;
    const pts = [];
    for (let i = 0; i <= steps; i++) {
      const t = i / steps;
      const v = slerpVec(vA, vB, t);
      const ll = vecToLatLon(v);
      const lift = 1 + 0.16 * Math.sin(Math.PI * t);
      const p = projectGeo(
        ll.lat * (Math.PI / 180),
        ll.lon * (Math.PI / 180),
        cosCLat,
        sinCLat,
        centerLon,
        cx,
        cy,
        radius * lift,
        fov
      );
      pts.push(p);
    }

    ctx.save();
    ctx.lineWidth = 2.0;
    ctx.strokeStyle = isDark ? "rgba(56, 189, 248, 0.52)" : "rgba(37, 99, 235, 0.48)";
    let drawing = false;
    ctx.beginPath();
    for (let i = 0; i < pts.length; i++) {
      if (pts[i].rz > -0.15) {
        if (!drawing) {
          ctx.moveTo(pts[i].sx, pts[i].sy);
          drawing = true;
        } else {
          ctx.lineTo(pts[i].sx, pts[i].sy);
        }
      } else {
        drawing = false;
      }
    }
    ctx.stroke();

    const pulseIdx = Math.min(steps, Math.floor(arcPhase * steps));
    const head = pts[pulseIdx];
    if (head && head.rz > -0.12) {
      ctx.fillStyle = isDark ? "#7dd3fc" : "#1d4ed8";
      ctx.beginPath();
      ctx.arc(head.sx, head.sy, 3.2 * head.scale, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  function drawFrame() {
    ctx.clearRect(0, 0, width, height);
    const isDark = document.documentElement.getAttribute("data-theme") === "dark";
    const stageRect = canvas.getBoundingClientRect();
    const textEl = document.querySelector(".hero-text-col--home");
    const textRect = textEl ? textEl.getBoundingClientRect() : null;
    const isStacked = width < 960;
    let radius;
    let cx;
    let cy;
    if (isStacked) {
      const textBottom = textRect ? (textRect.bottom - stageRect.top) + 18 : height * 0.42;
      const availH = Math.max(170, height - textBottom - 8);
      radius = Math.min(width * 0.40, availH * 0.46, 150);
      cx = width * 0.50;
      cy = textBottom + radius + Math.max(0, (availH - radius * 2) * 0.5);
    } else {
      const textRight = textRect ? (textRect.right - stageRect.left) + 28 : width * 0.56;
      const availW = Math.max(220, width - textRight - 16);
      radius = Math.min(height * 0.43, availW * 0.46, 195);
      cx = Math.max(textRight + radius, width * 0.75);
      cy = Math.max(radius + 20, height * 0.53);
    }
    const fov = radius * 3.4;

    const cosCLat = Math.cos(centerLat);
    const sinCLat = Math.sin(centerLat);

    const maxSafeHalo = Math.max(24, Math.min(cx, width - cx, cy, height - cy) * 0.92);
    const haloR = Math.min(radius * 1.15, maxSafeHalo);
    const halo = ctx.createRadialGradient(cx, cy, haloR * 0.1, cx, cy, haloR);
    if (isDark) {
      halo.addColorStop(0, "rgba(56, 189, 248, 0.10)");
      halo.addColorStop(0.55, "rgba(15, 23, 42, 0.03)");
      halo.addColorStop(1, "rgba(0, 0, 0, 0)");
    } else {
      halo.addColorStop(0, "rgba(15, 23, 42, 0.06)");
      halo.addColorStop(0.55, "rgba(148, 163, 184, 0.025)");
      halo.addColorStop(1, "rgba(255, 255, 255, 0)");
    }
    ctx.fillStyle = halo;
    ctx.beginPath();
    ctx.arc(cx, cy, haloR, 0, Math.PI * 2);
    ctx.fill();

    drawGraticule(cx, cy, radius, fov, cosCLat, sinCLat, centerLon, isDark);

    const projected = new Array(POINTS.length);
    for (let i = 0; i < POINTS.length; i++) {
      const p = POINTS[i];
      const pt = projectPrecomputed(p.cosLat, p.sinLat, p.lonRad, cosCLat, sinCLat, centerLon, cx, cy, radius, fov);
      pt.land = p.land;
      projected[i] = pt;
    }
    projected.sort(function (a, b) {
      return a.rz - b.rz;
    });

    for (let i = 0; i < projected.length; i++) {
      const pt = projected[i];
      const depth = (pt.rz + 1) * 0.5;
      const baseSize = pt.land ? (0.62 + depth * 0.92) : (0.38 + depth * 0.35);
      const r = baseSize * pt.scale;
      let alpha;
      if (pt.land) {
        const frontA = 0.34 + depth * 0.58;
        alpha = pt.rz > 0 ? (isDark ? frontA : Math.min(0.95, frontA * 1.25)) : (0.04 + depth * 0.12);
      } else {
        alpha = pt.rz > 0 ? (isDark ? (0.05 + depth * 0.08) : (0.08 + depth * 0.10)) : 0.02;
      }
      ctx.fillStyle = (isDark ? "rgba(226, 232, 240, " : "rgba(30, 41, 59, ") + alpha.toFixed(3) + ")";
      ctx.beginPath();
      ctx.arc(pt.sx, pt.sy, r, 0, Math.PI * 2);
      ctx.fill();
    }

    if (activePair && activePair.length === 2) {
      drawGreatCircleArc(activePair[0], activePair[1], cosCLat, sinCLat, cx, cy, radius, fov, isDark);
    }

    const pinColor = isDark ? "56, 189, 248" : "29, 78, 216";
    const allCodes = Object.keys(COUNTRY_COORDS);
    const unselectedPins = [];
    const selectedPins = [];

    for (let i = 0; i < allCodes.length; i++) {
      const code = allCodes[i];
      const target = COUNTRY_COORDS[code];
      const isSelected = activePins.indexOf(code) !== -1;
      const cPt = projectGeo(
        target.lat * (Math.PI / 180),
        target.lon * (Math.PI / 180),
        cosCLat,
        sinCLat,
        centerLon,
        cx,
        cy,
        radius,
        fov
      );
      if (cPt.rz <= (isSelected ? -0.05 : 0.05)) continue;
      if (isSelected) {
        selectedPins.push({ target: target, cPt: cPt });
      } else {
        unselectedPins.push({ target: target, cPt: cPt });
      }
    }

    // Pass 1: all unselected capital dots
    for (let i = 0; i < unselectedPins.length; i++) {
      const cPt = unselectedPins[i].cPt;
      ctx.save();
      ctx.fillStyle = isDark ? "#38bdf8" : "#1d4ed8";
      ctx.beginPath();
      ctx.arc(cPt.sx, cPt.sy, 2.8 * cPt.scale, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = isDark ? "#0b0e14" : "#ffffff";
      ctx.lineWidth = 0.9;
      ctx.stroke();
      ctx.restore();
    }

    // Pass 2: selected pins + pulse halo
    for (let i = 0; i < selectedPins.length; i++) {
      const cPt = selectedPins[i].cPt;
      ctx.save();
      const ringAlpha = Math.max(0, 0.78 * (1 - pulsePhase));
      const ringRadius = (5 + pulsePhase * 15) * cPt.scale;
      ctx.strokeStyle = "rgba(" + pinColor + ", " + ringAlpha.toFixed(3) + ")";
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.arc(cPt.sx, cPt.sy, ringRadius, 0, Math.PI * 2);
      ctx.stroke();

      ctx.fillStyle = "rgba(" + pinColor + ", 0.28)";
      ctx.beginPath();
      ctx.arc(cPt.sx, cPt.sy, 7.2 * cPt.scale, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = isDark ? "#38bdf8" : "#1d4ed8";
      ctx.beginPath();
      ctx.arc(cPt.sx, cPt.sy, 4.5 * cPt.scale, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = isDark ? "#0b0e14" : "#ffffff";
      ctx.lineWidth = 1.4;
      ctx.stroke();
      ctx.restore();
    }

    // Pass 3: selected labels on top of all pins and arcs with edge clamping
    for (let i = 0; i < selectedPins.length; i++) {
      const target = selectedPins[i].target;
      const cPt = selectedPins[i].cPt;
      ctx.save();
      ctx.font = "700 14px 'Pretendard Variable', Pretendard, sans-serif";
      const textW = ctx.measureText(target.label).width;
      const padX = 7;
      const boxW = textW + padX * 2;
      const boxH = 22;
      let boxX = cPt.sx + 10;
      if (boxX + boxW > width - 6) {
        boxX = cPt.sx - 10 - boxW;
      }
      boxX = Math.max(6, Math.min(width - boxW - 6, boxX));
      const boxY = Math.max(6, Math.min(height - boxH - 6, cPt.sy - boxH / 2));

      ctx.fillStyle = isDark ? "rgba(15, 23, 42, 0.90)" : "rgba(255, 255, 255, 0.95)";
      ctx.strokeStyle = isDark ? "rgba(56, 189, 248, 0.45)" : "rgba(29, 78, 216, 0.30)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      if (typeof ctx.roundRect === "function") {
        ctx.roundRect(boxX, boxY, boxW, boxH, 5);
      } else {
        ctx.rect(boxX, boxY, boxW, boxH);
      }
      ctx.fill();
      ctx.stroke();

      ctx.fillStyle = isDark ? "#f1f5f9" : "#0f172a";
      ctx.textBaseline = "middle";
      ctx.fillText(target.label, boxX + padX, boxY + boxH / 2 + 0.5);
      ctx.restore();
    }
  }

  function shortestAngleDelta(fromAngle, toAngle) {
    let diff = (toAngle - fromAngle) % (Math.PI * 2);
    if (diff > Math.PI) diff -= Math.PI * 2;
    if (diff < -Math.PI) diff += Math.PI * 2;
    return diff;
  }

  function tick() {
    centerLat += (targetCenterLat - centerLat) * 0.11;
    if (targetCenterLon !== null) {
      const diff = shortestAngleDelta(centerLon, targetCenterLon);
      centerLon += diff * 0.11;
      pulsePhase = (pulsePhase + 0.018) % 1;
      if (activePair) {
        arcPhase = (arcPhase + 0.014) % 1;
      }
    } else {
      centerLon += 0.0024;
    }
    drawFrame();
    window.requestAnimationFrame(tick);
  }

  window.SentryRadarGlobe = {
    focusCountry: function (code) {
      if (!code || !COUNTRY_COORDS[code]) {
        this.setFreeRotate();
        return;
      }
      activePins = [code];
      activePair = null;
      targetCenterLat = COUNTRY_COORDS[code].lat * (Math.PI / 180);
      targetCenterLon = COUNTRY_COORDS[code].lon * (Math.PI / 180);
      pulsePhase = 0;
      if (reducedMotion) {
        centerLat = targetCenterLat;
        centerLon = targetCenterLon;
      }
      drawFrame();
    },
    focusPair: function (codeA, codeB) {
      const a = COUNTRY_COORDS[codeA];
      const b = COUNTRY_COORDS[codeB];
      if (!a || !b) {
        this.focusCountry(codeA || codeB);
        return;
      }
      const mid = vecToLatLon(slerpVec(toVec3(a.lat, a.lon), toVec3(b.lat, b.lon), 0.5));
      activePins = [codeA, codeB];
      activePair = [codeA, codeB];
      targetCenterLat = mid.lat * (Math.PI / 180);
      targetCenterLon = mid.lon * (Math.PI / 180);
      pulsePhase = 0;
      arcPhase = 0;
      if (reducedMotion) {
        centerLat = targetCenterLat;
        centerLon = targetCenterLon;
      }
      drawFrame();
    },
    setFreeRotate: function () {
      activePins = [];
      activePair = null;
      targetCenterLon = null;
      targetCenterLat = DEFAULT_LAT_RAD;
      drawFrame();
    }
  };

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
