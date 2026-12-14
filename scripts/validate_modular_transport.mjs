import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const SHA = "a".repeat(40);
const OTHER_SHA = "b".repeat(40);
const REPO = "jake6956/LastWar-Account_Audit_Engine";
const LIVE_REF = `https://api.github.com/repos/${REPO}/branches/main`;
const RAW_BASE = `https://raw.githubusercontent.com/${REPO}`;

const STAGE1 = `LAST WAR ACCOUNT INTELLIGENCE — PRODUCTION BOOTSTRAP
engine_version: 2099-01-01.1
engine_api_version: 1.0
SANITIZED: YES
ACCOUNT STATE INCLUDED: NO
runtime_mode: modular
END
`;

const CANDIDATE_FULL = await readFile("engine/BOOTSTRAP_FULL.txt", "utf8");
const FULL = `LAST WAR ACCOUNT INTELLIGENCE — COMPLETE PRODUCTION FALLBACK
channel: Production
SANITIZED: YES
ACCOUNT STATE INCLUDED: NO

PURPOSE
synthetic compiled fixture

STAGE-0 / LIVE PRODUCTION RESOLUTION
generic resolver
ENGINE API / COMPATIBILITY
complete engine

END LWAI CONFIGURATION
`;

const MANIFEST = JSON.stringify({
  engine_version: "2099-01-01.1",
  engine_api_version: "1.0",
  schema_version: "2.3",
  channel: "Production",
  sanitized: true,
  account_state_included: false,
  modules: []
});

const calls = [];
let mode = "ok";
let malformedFull = "";

function rawUrl(sha, path) {
  return `${RAW_BASE}/${sha}/${path}`;
}

globalThis.fetch = async (input) => {
  const url = typeof input === "string" ? input : input.url;
  calls.push(url);

  if (url === LIVE_REF) {
    if (mode === "bad-ref") {
      return new Response(JSON.stringify({ commit: { sha: "not-a-sha" } }), {
        status: 200,
        headers: { "Content-Type": "application/json" }
      });
    }
    return new Response(JSON.stringify({ commit: { sha: mode === "reference-new-revision" ? OTHER_SHA : SHA } }), {
      status: 200,
      headers: { "Content-Type": "application/json" }
    });
  }

  if (url === rawUrl(SHA, "engine/BOOTSTRAP.txt")) {
    return new Response(mode === "bad-stage1" ? "invalid" : STAGE1, { status: 200 });
  }
  if (url === rawUrl(SHA, "engine/BOOTSTRAP_FULL.txt")) {
    return new Response(mode === "bad-full" ? "incorrect fallback" : mode === "candidate-full" ? CANDIDATE_FULL : mode === "malformed-full" ? malformedFull : FULL, { status: 200 });
  }
  if (url === rawUrl(OTHER_SHA, "engine/BOOTSTRAP_FULL.txt")) {
    if (mode === "reference-new-revision") return new Response(CANDIDATE_FULL.replace(/^engine_version: .*$/m, "engine_version: 2099-01-01.2"), { status: 200 });
    return new Response(FULL.replace("\nEND LWAI CONFIGURATION\n", ""), { status: 200 });
  }
  if (url === rawUrl(SHA, "engine/MANIFEST.json")) {
    return new Response(MANIFEST, { status: 200 });
  }
  if (url === rawUrl(SHA, "releases/LATEST.json")) {
    return new Response('{"engine_version":"2099-01-01.1"}', { status: 200 });
  }
  if (url === rawUrl(SHA, "releases/MIGRATIONS.json")) {
    return new Response('{"edges":[]}', { status: 200 });
  }
  if (url === rawUrl(SHA, "schemas/engine-manifest.schema.json")) {
    return new Response('{"type":"object"}', { status: 200 });
  }
  if (url === rawUrl(SHA, "engine/modules/core/operating.txt")) {
    return new Response("module_id: core.operating\n", { status: 200 });
  }
  if (url === rawUrl(OTHER_SHA, "engine/MANIFEST.json")) {
    return new Response('{"other":true}', { status: 200 });
  }

  return new Response("missing", { status: 404 });
};

const source = await readFile("infrastructure/cloudflare-worker.js", "utf8");
const workerModule = await import(
  `data:text/javascript;base64,${Buffer.from(source).toString("base64")}`
);
const worker = workerModule.default;

async function request(path) {
  return worker.fetch(new Request(`https://lastwarai.com${path}`));
}

async function body(response) {
  return response.text();
}

function count(url) {
  return calls.filter((item) => item === url).length;
}

// Existing default transport remains complete and unchanged in shape.
calls.length = 0;
mode = "ok";
const root = await request("/");
assert.equal(root.status, 200);
assert.equal(root.headers.get("X-LWAI-Transport-Version"), "3.1");
assert.equal(root.headers.get("X-LWAI-Commit"), SHA);
const rootBody = await body(root);
assert.match(rootBody, /LAST WAR AI — PUBLIC CONFIGURATION/);
assert.match(rootBody, /COMPLETE PRODUCTION FALLBACK/);
assert.doesNotMatch(rootBody, /OPT-IN MODULAR CONFIGURATION/);
assert.equal(count(LIVE_REF), 1);
assert.equal(count(rawUrl(SHA, "engine/BOOTSTRAP_FULL.txt")), 1);

// Historical engine requests must identify the requested SHA, not claim live main resolution.
for (const requestedSha of [SHA, OTHER_SHA]) {
  calls.length = 0;
  const historical = await request(`/engine/${requestedSha}`);
  assert.equal(historical.status, 200);
  assert.equal(historical.headers.get("X-LWAI-Commit"), requestedSha);
  assert.match(historical.headers.get("Cache-Control") || "", /immutable/);
  const historicalBody = await body(historical);
  assert.equal(count(LIVE_REF), 0);
  assert.equal(count(rawUrl(requestedSha, "engine/BOOTSTRAP_FULL.txt")), 1);
  assert.equal(calls.length, 1);
  assert.match(historicalBody, new RegExp(`Requested immutable commit:\n${requestedSha}`));
  assert.match(historicalBody, /No live branch resolution was performed/);
  assert.doesNotMatch(historicalBody, /server-side resolution of the current public GitHub Production branch/);
}

// Exercise the actual compiled candidate, including the full payload beyond the prior budget.
mode = "candidate-full";
calls.length = 0;
const actual = await request("/");
assert.equal(actual.status, 200);
const actualBody = await body(actual);
const delivered = actualBody.split("--- BEGIN LAST WAR AI CONFIGURATION ---\n\n")[1];
function retainedParts(text) {
  const start = text.indexOf("STAGE-0 / LIVE PRODUCTION RESOLUTION");
  const end = text.indexOf("ENGINE API / COMPATIBILITY", start);
  assert.ok(start >= 0 && end > start);
  return [text.slice(0, start), text.slice(end)];
}
assert.deepEqual(retainedParts(delivered), retainedParts(CANDIDATE_FULL));
assert.equal(count(LIVE_REF), 1);
assert.equal(count(rawUrl(SHA, "engine/BOOTSTRAP_FULL.txt")), 1);
console.log(`PASS: actual compiled candidate ${Buffer.byteLength(CANDIDATE_FULL)} B -> complete wrapped response ${Buffer.byteLength(actualBody)} B`);
// Mutable live delivery must reject malformed upstream content even when GitHub returns 200.
// Use the actual compiler output: a marker mentioned in the prose is not the terminal line.
const malformedCases = [
  ["truncated tail", CANDIDATE_FULL.slice(0, -1000)],
  ["missing terminal marker", CANDIDATE_FULL.replace(/\nEND LWAI CONFIGURATION$/, "")],
  ["trailing content", CANDIDATE_FULL + "\nunexpected tail"],
  ["duplicate terminal marker", CANDIDATE_FULL + "\nEND LWAI CONFIGURATION"],
  ["missing adaptation boundary", CANDIDATE_FULL.replace("\nSTAGE-0 / LIVE PRODUCTION RESOLUTION\n", "\nOTHER HEADING\n")],
  ["duplicate adaptation boundary", CANDIDATE_FULL.replace("\nSTAGE-0 / LIVE PRODUCTION RESOLUTION\n", "\nSTAGE-0 / LIVE PRODUCTION RESOLUTION\nSTAGE-0 / LIVE PRODUCTION RESOLUTION\n")],
  ["missing compatibility boundary", CANDIDATE_FULL.replace("\nENGINE API / COMPATIBILITY\n", "\nOTHER HEADING\n")],
  ["reversed boundaries", CANDIDATE_FULL.replace("\nSTAGE-0 / LIVE PRODUCTION RESOLUTION\n", "\nENGINE API / COMPATIBILITY\n").replace(/\nENGINE API \/ COMPATIBILITY\nDirect\//, "\nSTAGE-0 / LIVE PRODUCTION RESOLUTION\nDirect/")],
  ["non-Production header", CANDIDATE_FULL.replace("\nchannel: Production\n", "\nchannel: RC\n")],
  ["conflicting channel header", CANDIDATE_FULL.replace("\nchannel: Production\n", "\nchannel: Production\nchannel: RC\n")],
  ["conflicting privacy header", CANDIDATE_FULL.replace("\nACCOUNT STATE INCLUDED: NO\n", "\nACCOUNT STATE INCLUDED: NO\nACCOUNT STATE INCLUDED: YES\n")],
  ["privacy declaration not in header", CANDIDATE_FULL.replace("\nACCOUNT STATE INCLUDED: NO\n", "\nACCOUNT STATE INCLUDED: YES\n").replace("\nEND LWAI CONFIGURATION", "\nACCOUNT STATE INCLUDED: NO\nEND LWAI CONFIGURATION")],
];
mode = "malformed-full";
for (const [name, payload] of malformedCases) {
  assert.notEqual(payload, CANDIDATE_FULL, name);
  malformedFull = payload;
  for (const path of ["/", "/install", "/config.txt", "/reference"]) {
    calls.length = 0;
    const rejected = await request(path);
    assert.equal(rejected.status, 503, `${name}: ${path}`);
    assert.equal(rejected.headers.get("X-LWAI-Commit"), null);
    assert.match(await body(rejected), /TEMPORARILY UNAVAILABLE/);
    assert.equal(count(LIVE_REF), 1);
    assert.equal(count(rawUrl(SHA, "engine/BOOTSTRAP_FULL.txt")), 1);
    assert.equal(calls.length, 2);
  }
}
mode = "ok";

// Opt-in mutable endpoint resolves C once and returns only Stage-1 + snapshot base.
calls.length = 0;
const modular = await request("/modular");
assert.equal(modular.status, 200);
assert.equal(modular.headers.get("X-LWAI-Transport-Version"), "3.2-modular-optin");
assert.equal(modular.headers.get("X-LWAI-Commit"), SHA);
assert.equal(
  modular.headers.get("X-LWAI-Snapshot-Base"),
  `https://lastwarai.com/snapshot/${SHA}/`
);
assert.equal(modular.headers.get("X-Robots-Tag"), "noindex, nofollow");
assert.match(modular.headers.get("Cache-Control") || "", /no-store/);
const modularBody = await body(modular);
assert.match(modularBody, /OPT-IN MODULAR CONFIGURATION/);
assert.match(modularBody, new RegExp(`RESOLVED_PRODUCTION_COMMIT: ${SHA}`));
assert.match(modularBody, new RegExp(`FIRST_PARTY_SNAPSHOT_BASE: https:\\/\\/lastwarai\\.com\\/snapshot\\/${SHA}\\/`));
assert.match(modularBody, /PRODUCTION BOOTSTRAP/);
assert.doesNotMatch(modularBody, /COMPLETE PRODUCTION FALLBACK/);
assert.equal(count(LIVE_REF), 1);
assert.equal(count(rawUrl(SHA, "engine/BOOTSTRAP.txt")), 1);
assert.equal(count(rawUrl(SHA, "engine/BOOTSTRAP_FULL.txt")), 0);

// Alias behaves like the opt-in bootstrap.
const modularAlias = await request("/modular/config.txt");
assert.equal(modularAlias.status, 200);
assert.equal(modularAlias.headers.get("X-LWAI-Commit"), SHA);
assert.match(await body(modularAlias), /OPT-IN MODULAR CONFIGURATION/);

// Snapshot reads are exact-SHA, immutable, same-origin transport with no main resolution.
calls.length = 0;
const manifestResponse = await request(`/snapshot/${SHA}/engine/MANIFEST.json`);
assert.equal(manifestResponse.status, 200);
assert.equal(manifestResponse.headers.get("X-LWAI-Commit"), SHA);
assert.equal(manifestResponse.headers.get("X-LWAI-Snapshot-Path"), "engine/MANIFEST.json");
assert.match(manifestResponse.headers.get("Cache-Control") || "", /immutable/);
assert.match(manifestResponse.headers.get("Content-Type") || "", /application\/json/);
assert.equal(await body(manifestResponse), MANIFEST);
assert.equal(count(LIVE_REF), 0);
assert.equal(count(rawUrl(SHA, "engine/MANIFEST.json")), 1);

const moduleResponse = await request(`/snapshot/${SHA}/engine/modules/core/operating.txt`);
assert.equal(moduleResponse.status, 200);
assert.match(moduleResponse.headers.get("Content-Type") || "", /text\/plain/);
assert.equal(await body(moduleResponse), "module_id: core.operating\n");

const fallbackResponse = await request(`/snapshot/${SHA}/engine/BOOTSTRAP_FULL.txt`);
assert.equal(fallbackResponse.status, 200);
assert.match(await body(fallbackResponse), /COMPLETE PRODUCTION FALLBACK/);

// A different immutable SHA is addressable only when it is explicit in the URL.
calls.length = 0;
const other = await request(`/snapshot/${OTHER_SHA}/engine/MANIFEST.json`);
assert.equal(other.status, 200);
assert.equal(other.headers.get("X-LWAI-Commit"), OTHER_SHA);
assert.equal(count(LIVE_REF), 0);
assert.equal(count(rawUrl(OTHER_SHA, "engine/MANIFEST.json")), 1);

// Disallowed repository files and traversal-shaped inputs fail before raw retrieval.
calls.length = 0;
for (const path of [
  `/snapshot/${SHA}/README.md`,
  `/snapshot/${SHA}/engine/modules/%252e%252e/BOOTSTRAP.txt`,
  `/snapshot/${SHA}/engine%5CBOOTSTRAP.txt`,
  `/snapshot/${SHA}/contracts/bootstrap-resolution.md`
]) {
  const response = await request(path);
  assert.equal(response.status, 404, path);
}
assert.equal(calls.length, 0);

// Invalid/missing SHA shapes never become snapshot routes.
const invalidSha = await request("/snapshot/NOT-A-SHA/engine/MANIFEST.json");
assert.equal(invalidSha.status, 404);

// Opt-in endpoint fails closed on invalid live ref or invalid Stage-1.
mode = "bad-ref";
assert.equal((await request("/modular")).status, 503);
mode = "bad-stage1";
assert.equal((await request("/modular")).status, 503);
mode = "bad-full";
assert.equal((await request("/")).status, 503);
mode = "bad-ref";
assert.equal((await request("/")).status, 503);
mode = "ok";

console.log(
  "PASS: opt-in modular Worker preserves default transport, pins one live SHA, " +
  "serves allowlisted immutable same-origin snapshot files, rejects traversal/disallowed paths, " +
  "and fails closed without mixing mutable candidate sources"
);

// Same exact source in two representations; no mandatory second fetch.
mode = "candidate-full";
calls.length = 0;
const plain = await request("/");
const plainText = await plain.text();
assert.equal(plain.status, 200);
const plainCalls = [...calls];
calls.length = 0;
const reference = await request("/reference");
const html = await reference.text();
assert.equal(reference.status, 200);
assert.equal(reference.headers.get("Content-Type"), "text/html; charset=utf-8");
assert.equal(reference.headers.get("X-LWAI-Commit"), SHA);
assert.equal(reference.headers.get("X-Robots-Tag"), "noindex, nofollow");
assert.match(reference.headers.get("Cache-Control"), /no-store/);
assert.notEqual(reference.headers.get("ETag"), plain.headers.get("ETag"));
assert.deepEqual(calls, plainCalls);
assert.match(html, /<h1>/);
assert.match(html, /<h2>/);
const inner = html.split('<article id="lwai-reference">')[1].split('</article>')[0];
const textNodes = inner.replace(/<\/?(?:h1|h2|p)>/g, "").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&");
assert.equal(textNodes, plainText);
assert.match(textNodes.trimEnd(), /END LWAI CONFIGURATION$/);
console.log(`PASS: opt-in reference exact visible-text parity ${Buffer.byteLength(textNodes)} B; HTML ${Buffer.byteLength(html)} B; same two upstream calls`);
for (const failure of ["bad-ref", "bad-full", "malformed-full"]) {
  mode = failure;
  malformedFull = CANDIDATE_FULL.slice(0, -1000);
  const failed = await request("/reference");
  assert.equal(failed.status, 503);
  assert.equal(failed.headers.get("X-Robots-Tag"), "noindex, nofollow");
  assert.doesNotMatch(await failed.text(), /<article/);
}
mode = "candidate-full";
console.log("PASS: opt-in reference rejects invalid identity, unavailable source and missing end marker");

// A new request resolves the latest ref again, rather than retaining the old SHA.
mode = "reference-new-revision";
calls.length = 0;
const nextReference = await request("/reference");
assert.equal(nextReference.status, 200);
assert.equal(nextReference.headers.get("X-LWAI-Commit"), OTHER_SHA);
assert.match(await nextReference.text(), /engine_version: 2099-01-01.2/);
assert.deepEqual(calls, [LIVE_REF, rawUrl(OTHER_SHA, "engine/BOOTSTRAP_FULL.txt")]);
console.log("PASS: independent reference request resolves a changed revision, no mixed-SHA reads");
