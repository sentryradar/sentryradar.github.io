const CRON_TARGETS = {
  "7 * * * *": {
    owner: "sentryradar",
    repo: "semiconductors",
    workflow: "auto-draft-news.yml",
    ref: "main"
  },
  "17 * * * *": {
    owner: "sentryradar",
    repo: "frontier-ai",
    workflow: "auto-draft-ai-news.yml",
    ref: "main"
  },
  "27 * * * *": {
    owner: "sentryradar",
    repo: "physical-ai",
    workflow: "auto-draft-news.yml",
    ref: "main"
  },
  "37 * * * *": {
    owner: "sentryradar",
    repo: "macro",
    workflow: "auto-draft-macro.yml",
    ref: "main"
  },
  "47 * * * *": {
    owner: "sentryradar",
    repo: "healthcare-ai",
    workflow: "auto-draft-news.yml",
    ref: "main"
  }
};

const RSA_ALGORITHM_ID = new Uint8Array([
  0x30, 0x0d, 0x06, 0x09, 0x2a, 0x86, 0x48, 0x86,
  0xf7, 0x0d, 0x01, 0x01, 0x01, 0x05, 0x00
]);

function base64UrlEncode(input) {
  const bytes = typeof input === "string"
    ? new TextEncoder().encode(input)
    : new Uint8Array(input);
  let binary = "";
  for (let i = 0; i < bytes.length; i += 1) {
    binary += String.fromCharCode(bytes[i]);
  }
  return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/g, "");
}

function base64ToBytes(b64) {
  const binary = atob(b64);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i += 1) {
    bytes[i] = binary.charCodeAt(i);
  }
  return bytes;
}

function encodeDerLength(len) {
  if (len < 0x80) {
    return new Uint8Array([len]);
  }
  const bytes = [];
  let remaining = len;
  while (remaining > 0) {
    bytes.unshift(remaining & 0xff);
    remaining >>= 8;
  }
  return new Uint8Array([0x80 | bytes.length, ...bytes]);
}

function concatBytes(...arrays) {
  const total = arrays.reduce((sum, arr) => sum + arr.length, 0);
  const out = new Uint8Array(total);
  let offset = 0;
  for (const arr of arrays) {
    out.set(arr, offset);
    offset += arr.length;
  }
  return out;
}

function wrapPkcs1ToPkcs8(pkcs1Bytes) {
  const version = new Uint8Array([0x02, 0x01, 0x00]);
  const octetHeader = concatBytes(new Uint8Array([0x04]), encodeDerLength(pkcs1Bytes.length));
  const privateKeyOctet = concatBytes(octetHeader, pkcs1Bytes);
  const inner = concatBytes(version, RSA_ALGORITHM_ID, privateKeyOctet);
  return concatBytes(new Uint8Array([0x30]), encodeDerLength(inner.length), inner);
}

async function importPrivateKey(pemString) {
  const normalized = String(pemString || "").replace(/\\n/g, "\n").trim();
  const isPkcs1 = normalized.includes("BEGIN RSA PRIVATE KEY");
  const isPkcs8 = normalized.includes("BEGIN PRIVATE KEY");
  if (!isPkcs1 && !isPkcs8) {
    throw new Error("Unsupported private key format: expected PEM PKCS#1 or PKCS#8");
  }

  const base64Body = normalized
    .replace(/-----BEGIN [A-Z0-9 ]+-----/g, "")
    .replace(/-----END [A-Z0-9 ]+-----/g, "")
    .replace(/\s+/g, "");

  const rawBytes = base64ToBytes(base64Body);
  const pkcs8Bytes = isPkcs1 ? wrapPkcs1ToPkcs8(rawBytes) : rawBytes;

  return crypto.subtle.importKey(
    "pkcs8",
    pkcs8Bytes,
    { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" },
    false,
    ["sign"]
  );
}

async function createAppJwt(appId, privateKeyPem) {
  const now = Math.floor(Date.now() / 1000);
  const header = base64UrlEncode(JSON.stringify({ alg: "RS256", typ: "JWT" }));
  const payload = base64UrlEncode(
    JSON.stringify({
      iat: now - 60,
      exp: now + 540,
      iss: String(appId).trim()
    })
  );
  const unsignedToken = `${header}.${payload}`;
  const cryptoKey = await importPrivateKey(privateKeyPem);
  const signature = await crypto.subtle.sign(
    "RSASSA-PKCS1-v1_5",
    cryptoKey,
    new TextEncoder().encode(unsignedToken)
  );
  return `${unsignedToken}.${base64UrlEncode(signature)}`;
}

async function getInstallationToken(env) {
  const jwt = await createAppJwt(env.GH_APP_ID, env.GH_APP_PRIVATE_KEY);
  const installationId = String(env.GH_APP_INSTALLATION_ID).trim();
  const url = `https://api.github.com/app/installations/${installationId}/access_tokens`;

  const resp = await fetch(url, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${jwt}`,
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
      "User-Agent": "sentryradar-cron-dispatcher"
    }
  });

  if (!resp.ok) {
    const body = await resp.text();
    throw new Error(`Failed to mint installation token: HTTP ${resp.status} ${body}`);
  }

  const data = await resp.json();
  if (!data || !data.token) {
    throw new Error("GitHub installation token response did not include token");
  }
  return data.token;
}

async function dispatchWorkflow(token, target) {
  const url = `https://api.github.com/repos/${target.owner}/${target.repo}/actions/workflows/${target.workflow}/dispatches`;
  const resp = await fetch(url, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
      "User-Agent": "sentryradar-cron-dispatcher",
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ ref: target.ref })
  });

  if (resp.status !== 204) {
    const body = await resp.text();
    throw new Error(
      `Failed to dispatch ${target.owner}/${target.repo}/${target.workflow}: HTTP ${resp.status} ${body}`
    );
  }
  console.log(
    `[OK] Dispatched ${target.owner}/${target.repo}/${target.workflow} (ref=${target.ref})`
  );
}

async function handleScheduledCron(cron, env) {
  const target = CRON_TARGETS[cron];
  if (!target) {
    console.warn(`[SKIP] No workflow target mapped for cron: ${cron}`);
    return;
  }

  if (!env.GH_APP_ID || !env.GH_APP_INSTALLATION_ID || !env.GH_APP_PRIVATE_KEY) {
    throw new Error(
      "Missing required secrets: GH_APP_ID, GH_APP_INSTALLATION_ID, GH_APP_PRIVATE_KEY"
    );
  }

  const token = await getInstallationToken(env);
  await dispatchWorkflow(token, target);
}

export default {
  async fetch(request) {
    const url = new URL(request.url);
    if (request.method === "GET" && url.pathname === "/health") {
      return new Response(
        JSON.stringify({
          ok: true,
          service: "sentryradar-cron-dispatcher",
          crons: Object.keys(CRON_TARGETS)
        }),
        {
          status: 200,
          headers: {
            "Content-Type": "application/json; charset=utf-8",
            "Cache-Control": "no-store"
          }
        }
      );
    }
    return new Response(JSON.stringify({ error: "Not Found" }), {
      status: 404,
      headers: { "Content-Type": "application/json; charset=utf-8" }
    });
  },

  async scheduled(event, env, ctx) {
    ctx.waitUntil(
      handleScheduledCron(event.cron, env).catch((err) => {
        console.error(`[ERROR] cron=${event.cron}: ${err.message}`);
        throw err;
      })
    );
  }
};
