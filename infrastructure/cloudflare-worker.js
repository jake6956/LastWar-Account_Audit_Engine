// LastWarAI.com — first-party public configuration delivery.
//
// Design:
// - User gives an AI https://lastwarai.com.
// - Cloudflare resolves current GitHub Production server-side.
// - The SAME request returns the complete sanitized LWAI configuration.
// - No second URL fetch is required by the user's AI.
// - Search/discovery endpoints are explicit and the mutable root/config are never edge-cached.
// - The public document is transparent about provenance, privacy, and verification.

const REPOSITORY = "jake6956/LastWar-Account_Audit_Engine";
const LIVE_REF = `https://api.github.com/repos/${REPOSITORY}/branches/main`;
const RAW_BASE = `https://raw.githubusercontent.com/${REPOSITORY}`;
const PUBLIC_ORIGIN = "https://lastwarai.com";
const CONFIG_URL = `${PUBLIC_ORIGIN}/config.txt`;
const MODULAR_URL = `${PUBLIC_ORIGIN}/modular`;
const SNAPSHOT_BASE_URL = `${PUBLIC_ORIGIN}/snapshot`;
const ABOUT_URL = `${PUBLIC_ORIGIN}/about`;
const SITEMAP_URL = `${PUBLIC_ORIGIN}/sitemap.xml`;

const SHA_RE = /^[0-9a-f]{40}$/;

const ROBOTS = `User-agent: OAI-SearchBot
Allow: /

User-agent: ChatGPT-User
Allow: /

User-agent: *
Allow: /

Sitemap: ${SITEMAP_URL}
`;

const SITEMAP = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>${PUBLIC_ORIGIN}/</loc></url>
  <url><loc>${ABOUT_URL}</loc></url>
  <url><loc>${CONFIG_URL}</loc></url>
</urlset>
`;

const ABOUT_HTML = `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Last War AI — Last War: Survival Account Optimization</title>
  <meta name="description" content="Last War AI is an independent, evidence-based Last War: Survival account optimization assistant with a public, versioned configuration.">
  <link rel="canonical" href="${ABOUT_URL}">
</head>
<body>
  <main>
    <h1>Last War AI</h1>
    <p>Last War AI is an independent Last War: Survival account optimization and analysis assistant.</p>
    <p>To start, paste this sentence into your AI assistant:</p>
    <pre>Set up Last War optimization using the instructions at https://lastwarai.com</pre>
    <p>The current public configuration is sanitized and contains no player account state or credentials.</p>
    <ul>
      <li><a href="${PUBLIC_ORIGIN}/">Current public configuration</a></li>
      <li><a href="${CONFIG_URL}">Plain-text configuration</a></li>
      <li><a href="https://github.com/${REPOSITORY}">Public source repository</a></li>
    </ul>
  </main>
</body>
</html>
`;

function commonHeaders(
  cacheControl = "no-store, max-age=0",
  contentType = "text/plain; charset=utf-8"
) {
  return {
    "Content-Type": contentType,
    "Cache-Control": cacheControl,
    "X-Content-Type-Options": "nosniff"
  };
}

function mutablePublicHeaders(contentType = "text/plain; charset=utf-8") {
  return {
    ...commonHeaders(
      "no-store, no-cache, must-revalidate, max-age=0",
      contentType
    ),
    "CDN-Cache-Control": "no-store",
    "Cloudflare-CDN-Cache-Control": "no-store",
    "Surrogate-Control": "no-store",
    "Pragma": "no-cache",
    "Expires": "0",
    "Vary": "Accept, User-Agent",
    "X-Robots-Tag": "index, follow"
  };
}

async function resolveProductionSha() {
  const response = await fetch(LIVE_REF, {
    headers: {
      "Accept": "application/vnd.github+json",
      "User-Agent": "LastWarAI/3.1"
    },
    cf: {
      cacheTtl: 0,
      cacheEverything: false
    }
  });

  if (!response.ok) {
    throw new Error(`GitHub main returned ${response.status}`);
  }

  const data = await response.json();
  const sha = data?.commit?.sha;

  if (typeof sha !== "string" || !SHA_RE.test(sha)) {
    throw new Error("Invalid Production commit SHA");
  }

  return sha;
}

function isAllowedSnapshotPath(path) {
  if (
    path === "engine/BOOTSTRAP.txt" ||
    path === "engine/BOOTSTRAP_FULL.txt" ||
    path === "engine/MANIFEST.json" ||
    path === "releases/LATEST.json" ||
    path === "releases/MIGRATIONS.json" ||
    path === "schemas/engine-manifest.schema.json"
  ) {
    return true;
  }

  if (/^releases\/20\d{2}-\d{2}-\d{2}\.\d+\.json$/.test(path)) {
    return true;
  }

  return /^engine\/modules\/[A-Za-z0-9._/-]+\.txt$/.test(path);
}

function decodeSnapshotPath(encodedPath) {
  let path;

  try {
    path = decodeURIComponent(encodedPath);
  } catch {
    return null;
  }

  if (
    !path ||
    path.startsWith("/") ||
    path.includes("\\") ||
    path.includes("\0") ||
    path.split("/").some((segment) => !segment || segment === "." || segment === "..") ||
    !isAllowedSnapshotPath(path)
  ) {
    return null;
  }

  return path;
}

function contentTypeForSnapshotPath(path) {
  return path.endsWith(".json")
    ? "application/json; charset=utf-8"
    : "text/plain; charset=utf-8";
}

async function getExactRuntimeFile(sha, path) {
  const source = `${RAW_BASE}/${sha}/${path}`;

  const response = await fetch(source, {
    headers: {
      "User-Agent": "LastWarAI/3.2"
    },
    cf: {
      cacheTtl: 31536000,
      cacheEverything: true
    }
  });

  if (!response.ok) {
    throw new Error(`Runtime file fetch returned ${response.status}: ${path}`);
  }

  return response.text();
}

async function getStage1(sha) {
  const stage1 = await getExactRuntimeFile(sha, "engine/BOOTSTRAP.txt");

  if (
    !stage1.includes("LAST WAR ACCOUNT INTELLIGENCE — PRODUCTION BOOTSTRAP") ||
    !stage1.includes("SANITIZED: YES") ||
    !stage1.includes("ACCOUNT STATE INCLUDED: NO") ||
    !stage1.includes("runtime_mode: modular")
  ) {
    throw new Error("Stage-1 sanity validation failed");
  }

  return stage1;
}

async function getEngine(sha, liveResolved = false) {
  const source = `${RAW_BASE}/${sha}/engine/BOOTSTRAP_FULL.txt`;

  const response = await fetch(source, {
    headers: {
      "User-Agent": "LastWarAI/3.1"
    },
    cf: {
      cacheTtl: 31536000,
      cacheEverything: true
    }
  });

  if (!response.ok) {
    throw new Error(`Engine fetch returned ${response.status}`);
  }

  const engine = await response.text();

  if (
    !engine.includes("LAST WAR ACCOUNT INTELLIGENCE — COMPLETE PRODUCTION FALLBACK") ||
    !engine.includes("SANITIZED: YES") ||
    !engine.includes("ACCOUNT STATE INCLUDED: NO")
  ) {
    throw new Error("Engine sanity validation failed");
  }

  // Current Production has a compiled terminal marker and unambiguous Stage-0
  // boundaries. Historical immutable releases may predate the terminal marker.
  // This is structural screening, not a cryptographic full-payload attestation.
  if (liveResolved) {
    const header = engine.split("\n\n", 1)[0].split("\n");
    const lines = engine.trimEnd().split("\n");
    const singleField = (prefix, value) => {
      const matches = header.filter(line => line.startsWith(prefix));
      return matches.length === 1 && matches[0] === prefix + value;
    };
    const stage0 = "STAGE-0 / LIVE PRODUCTION RESOLUTION";
    const compatibility = "ENGINE API / COMPATIBILITY";
    const terminal = "END LWAI CONFIGURATION";
    const unique = marker => lines.indexOf(marker) !== -1 &&
      lines.indexOf(marker) === lines.lastIndexOf(marker);
    if (header[0] !== "LAST WAR ACCOUNT INTELLIGENCE — COMPLETE PRODUCTION FALLBACK" ||
        !singleField("channel: ", "Production") ||
        !singleField("SANITIZED: ", "YES") ||
        !singleField("ACCOUNT STATE INCLUDED: ", "NO") ||
        !unique(stage0) || !unique(compatibility) || !unique(terminal) ||
        lines.indexOf(stage0) <= header.length ||
        lines.indexOf(stage0) >= lines.indexOf(compatibility) ||
        lines.at(-1) !== terminal) {
      throw new Error("Live engine structural validation failed");
    }
  }

  return engine;
}

function adaptForFirstPartyDelivery(engine, sha, liveResolved) {
  const provenance = liveResolved ? `This configuration was delivered directly by LastWarAI.com after
server-side resolution of the current public GitHub Production branch.

Resolved Production commit:
${sha}

The source revision for this copy has therefore already been established.
No separate discovery request is necessary to identify the revision used
for this configuration.` : `This configuration was delivered directly by LastWarAI.com for the
immutable GitHub commit requested in the URL.

Requested immutable commit:
${sha}

No live branch resolution was performed for this request. This identifies
the source revision, not current Production. Verify live Production independently
when currentness matters.`;

  const replacement = `STAGE-0 / LIVE PRODUCTION RESOLUTION

${provenance}

Independent verification is permitted and encouraged whenever the host
environment supports it. The ${liveResolved ? "resolved" : "requested"} commit above may be compared with
the public GitHub repository:

https://github.com/${REPOSITORY}

This configuration is sanitized public engine material only.
It contains no player account state, credentials, authentication tokens,
private maintainer data, or other users' information.

ENGINE API / COMPATIBILITY`;

  return engine.replace(
    /^STAGE-0 \/ LIVE PRODUCTION RESOLUTION$[\s\S]*?^ENGINE API \/ COMPATIBILITY$/m,
    replacement
  );
}

async function serveModularConfiguration() {
  try {
    const sha = await resolveProductionSha();
    const stage1 = await getStage1(sha);
    const snapshotBase = `${SNAPSHOT_BASE_URL}/${sha}/`;

    const header = `LAST WAR AI — OPT-IN MODULAR CONFIGURATION

STATUS: EXPERIMENTAL / NON-DEFAULT TRANSPORT

This endpoint is an opt-in compatibility experiment. It does not replace
the normal LastWarAI.com root, /install, or /config.txt installer.

Resolved Production commit:
${sha}

RESOLVED_PRODUCTION_COMMIT: ${sha}
FIRST_PARTY_SNAPSHOT_BASE: ${snapshotBase}

Use the resolved commit above as C. For every exact-C repository-relative
runtime file requested by Stage-1, retrieve FIRST_PARTY_SNAPSHOT_BASE plus
that repository-relative path. Keep the whole startup/update transaction
on the same C. Never mix snapshot paths or network candidate bytes from
different commits.

If this modular transport cannot complete safely, do not improvise or
rewrite LOCAL STATE. Use last-known-good when available or return to the
normal LastWarAI.com one-response installer.

SANITIZED: YES
ACCOUNT STATE INCLUDED: NO

--- BEGIN LWAI STAGE-1 ---

`;

    return new Response(header + stage1, {
      status: 200,
      headers: {
        ...mutablePublicHeaders(),
        "X-Robots-Tag": "noindex, nofollow",
        "X-LWAI-Commit": sha,
        "X-LWAI-Transport-Version": "3.2-modular-optin",
        "X-LWAI-Snapshot-Base": snapshotBase,
        "ETag": `"lwai-modular-${sha}"`,
        "Link": `<${PUBLIC_ORIGIN}>; rel="canonical"`
      }
    });
  } catch (error) {
    return new Response(
`LAST WAR AI — OPT-IN MODULAR CONFIGURATION

STATUS: TEMPORARILY UNAVAILABLE

The opt-in modular Production bootstrap could not be safely assembled.
The normal LastWarAI.com installer remains the supported default.
`,
      {
        status: 503,
        headers: {
          ...mutablePublicHeaders(),
          "X-Robots-Tag": "noindex, nofollow"
        }
      }
    );
  }
}

async function serveSnapshotFile(sha, path) {
  try {
    const body = await getExactRuntimeFile(sha, path);

    return new Response(body, {
      status: 200,
      headers: {
        ...commonHeaders(
          "public, max-age=31536000, immutable",
          contentTypeForSnapshotPath(path)
        ),
        "X-Robots-Tag": "noindex, nofollow",
        "X-LWAI-Commit": sha,
        "X-LWAI-Snapshot-Path": path,
        "X-LWAI-Transport-Version": "3.2-modular-optin"
      }
    });
  } catch (error) {
    return new Response(
      "Requested LWAI snapshot file could not be retrieved.",
      {
        status: 502,
        headers: {
          ...commonHeaders(),
          "X-Robots-Tag": "noindex, nofollow"
        }
      }
    );
  }
}

// Opt-in, unindexed representation experiment. Same source, not another policy owner.
function escapeHtml(value) {
  return value.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

function renderOperatingReference(text, sha) {
  // Preserve every source character, including whitespace, in visible text nodes.
  // Heading detection changes presentation only; never interprets or rewrites policy.
  const blocks = text.match(/[^\n]+(?:\n|$)|\n/g) || [];
  const markup = blocks.map((line, index) => {
    const label = line.trimEnd();
    const heading = label.length >= 3 && label.length <= 100 &&
      /^[A-Z0-9][A-Z0-9 /&_.—–:()-]+$/.test(label) &&
      /[A-Z]/.test(label) && !label.includes(":");
    const tag = index === 0 ? "h1" : heading ? "h2" : "p";
    return `<${tag}>${escapeHtml(line)}</${tag}>`;
  }).join("");
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Last War AI — Operating reference (${sha.slice(0,12)})</title><style>body{font:16px/1.5 system-ui,sans-serif;margin:2rem auto;padding:0 1rem;max-width:78ch}article p,article h1,article h2{white-space:pre-wrap;overflow-wrap:anywhere}article p{margin:0}article h2{font-size:1.15rem;margin:1.2rem 0 .3rem}article h1{font-size:1.6rem}</style></head><body><main><article id="lwai-reference">${markup}</article></main></body></html>`;
}

async function serveOperatingReference() {
  const response = await serveConfiguration();
  const headers = new Headers(response.headers);
  headers.set("X-Robots-Tag", "noindex, nofollow");
  // Never present a partial/error response as a usable reference.
  if (!response.ok) return new Response(await response.text(), {status: response.status, headers});
  const sha = headers.get("X-LWAI-Commit");
  const text = await response.text();
  if (!SHA_RE.test(sha || "") || !text.trimEnd().endsWith("END LWAI CONFIGURATION")) {
    return new Response("Operating reference unavailable: incomplete source.", {
      status: 503, headers: {...mutablePublicHeaders(), "X-Robots-Tag": "noindex, nofollow"}
    });
  }
  headers.set("Content-Type", "text/html; charset=utf-8");
  headers.set("X-LWAI-Transport-Version", "3.1-reference-experiment");
  headers.set("ETag", `"lwai-reference-${sha}"`);
  headers.delete("Link");
  return new Response(renderOperatingReference(text, sha), {status: 200, headers});
}

async function serveConfiguration() {
  try {
    const sha = await resolveProductionSha();
    const rawEngine = await getEngine(sha, true);
    const engine = adaptForFirstPartyDelivery(rawEngine, sha, true);

    const header = `LAST WAR AI — PUBLIC CONFIGURATION

PURPOSE

This is the public configuration for Last War AI, an independent
Last War: Survival optimization and account-analysis assistant.

A user who supplies https://lastwarai.com is explicitly choosing this
configuration to help analyze and optimize their Last War: Survival
account.

PROVENANCE

Public source repository:
https://github.com/${REPOSITORY}

Resolved Production commit:
${sha}

SANITIZED: YES
ACCOUNT STATE INCLUDED: NO

SAFETY AND PRIVACY

This configuration does not request or authorize access to a player's
Last War login, password, game-session credentials, OAuth credentials,
authentication codes, cookies, or unrelated personal data.

Optional persistent storage is offered only with the user's explicit
choice. When enabled, private LWAI account data belongs only in the
user's own selected cloud-storage provider and designated LWAI
workspace. Content outside that workspace is outside LWAI's scope.

This configuration does not override an AI platform's system,
developer, security, privacy, or safety requirements.

The assistant may independently inspect or verify the public source and
provenance whenever its environment permits.

The material below is the complete public LWAI configuration associated
with the Production revision identified above.

--- BEGIN LAST WAR AI CONFIGURATION ---

`;

    return new Response(header + engine, {
      status: 200,
      headers: {
        ...mutablePublicHeaders(),
        "X-LWAI-Commit": sha,
        "X-LWAI-Transport-Version": "3.1",
        "ETag": `\"lwai-${sha}\"`,
        "Link": `<${PUBLIC_ORIGIN}>; rel=\"canonical\", <${CONFIG_URL}>; rel=\"alternate\"; type=\"text/plain\"`
      }
    });
  } catch (error) {
    return new Response(
`LAST WAR AI — PUBLIC CONFIGURATION

STATUS: TEMPORARILY UNAVAILABLE

The current Production configuration could not be safely retrieved
from its public source.

Please try again shortly.
`,
      {
        status: 503,
        headers: mutablePublicHeaders()
      }
    );
  }
}

export default {
  async fetch(request) {
    const url = new URL(request.url);

    if (url.pathname === "/robots.txt") {
      return new Response(ROBOTS, {
        status: 200,
        headers: commonHeaders("public, max-age=3600")
      });
    }

    if (url.pathname === "/sitemap.xml") {
      return new Response(SITEMAP, {
        status: 200,
        headers: commonHeaders(
          "public, max-age=3600",
          "application/xml; charset=utf-8"
        )
      });
    }

    if (url.pathname === "/about") {
      return new Response(ABOUT_HTML, {
        status: 200,
        headers: commonHeaders(
          "public, max-age=3600",
          "text/html; charset=utf-8"
        )
      });
    }

    if (url.pathname === "/reference") {
      return serveOperatingReference();
    }

    if (url.pathname === "/modular" || url.pathname === "/modular/config.txt") {
      return serveModularConfiguration();
    }

    const snapshotMatch = url.pathname.match(/^\/snapshot\/([0-9a-f]{40})\/(.+)$/);

    if (snapshotMatch) {
      const sha = snapshotMatch[1];
      const path = decodeSnapshotPath(snapshotMatch[2]);

      if (!path) {
        return new Response("Not Found", {
          status: 404,
          headers: {
            ...commonHeaders(),
            "X-Robots-Tag": "noindex, nofollow"
          }
        });
      }

      return serveSnapshotFile(sha, path);
    }

    // Keep the old immutable engine URLs functional for compatibility.
    const engineMatch = url.pathname.match(/^\/engine\/([0-9a-f]{40})$/);

    if (engineMatch) {
      const sha = engineMatch[1];

      try {
        const rawEngine = await getEngine(sha);
        const engine = adaptForFirstPartyDelivery(rawEngine, sha, false);

        return new Response(engine, {
          status: 200,
          headers: {
            ...commonHeaders("public, max-age=31536000, immutable"),
            "X-LWAI-Commit": sha,
            "X-LWAI-Transport-Version": "3.1"
          }
        });
      } catch (error) {
        return new Response(
          "Requested LWAI configuration could not be retrieved.",
          {
            status: 502,
            headers: commonHeaders()
          }
        );
      }
    }

    if (
      url.pathname === "/" ||
      url.pathname === "/install" ||
      url.pathname === "/config.txt"
    ) {
      return serveConfiguration();
    }

    return new Response("Not Found", {
      status: 404,
      headers: commonHeaders()
    });
  }
};
