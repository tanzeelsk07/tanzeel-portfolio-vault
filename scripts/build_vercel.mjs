#!/usr/bin/env node
/**
 * Zero-dependency Vercel static output builder.
 *
 * Copies root frontend assets plus each standalone workbench's `index.html` and `web/`
 * directory into `dist/`, rewriting relative `web/...` URLs inside `dist/` copies only
 * so `/workbenches/<slug>` routes work natively (including ES-module imports) without
 * modifying standalone `tools/*` or `suites/*` source files.
 */
import fs from "node:fs";
import path from "node:path";

const ROOT = process.cwd();
const DIST = path.join(ROOT, "dist");

const ROOT_FILES = [
  "index.html",
  "repo.html",
  "resume.html",
  "404.html",
  "styles.css",
  "app.js",
  "config.js",
  "favicon.svg",
  "robots.txt",
  "sitemap.xml",
];

const WORKBENCHES = [
  { slug: "upi", dir: "tools/upi-expense-reconciler" },
  { slug: "json-healer", dir: "tools/json-schema-self-healer" },
  { slug: "rag-auditor", dir: "tools/rag-citation-policy-auditor" },
  { slug: "wcag-studio", dir: "tools/wcag-design-token-studio" },
  { slug: "ai-eval", dir: "suites/multilingual-ai-eval-annotation" },
  { slug: "ecom-ops", dir: "suites/ecommerce-ops-marketing-analytics" },
  { slug: "ue5-qa", dir: "suites/ue5-gamedev-qa-framework" },
];

function copyDir(src, dst) {
  if (!fs.existsSync(src)) return;
  fs.mkdirSync(dst, { recursive: true });
  for (const entry of fs.readdirSync(src, { withFileTypes: true })) {
    const srcPath = path.join(src, entry.name);
    const dstPath = path.join(dst, entry.name);
    if (entry.isDirectory()) copyDir(srcPath, dstPath);
    else if (entry.isFile()) fs.copyFileSync(srcPath, dstPath);
  }
}

fs.rmSync(DIST, { recursive: true, force: true });
fs.mkdirSync(DIST, { recursive: true });

for (const file of ROOT_FILES) {
  const src = path.join(ROOT, file);
  if (!fs.existsSync(src)) {
    throw new Error(`Missing required root asset: ${file}`);
  }
  fs.copyFileSync(src, path.join(DIST, file));
}

copyDir(path.join(ROOT, "assets"), path.join(DIST, "assets"));
copyDir(path.join(ROOT, "data", "projects"), path.join(DIST, "data", "projects"));

for (const wb of WORKBENCHES) {
  const srcDir = path.join(ROOT, wb.dir);
  const dstDir = path.join(DIST, wb.dir);
  fs.mkdirSync(dstDir, { recursive: true });

  const rawHtml = fs.readFileSync(path.join(srcDir, "index.html"), "utf8");
  const patchedHtml = rawHtml
    .replaceAll('href="./web/', `href="/${wb.dir}/web/`)
    .replaceAll('href="web/', `href="/${wb.dir}/web/`)
    .replaceAll('src="./web/', `src="/${wb.dir}/web/`)
    .replaceAll('src="web/', `src="/${wb.dir}/web/`);
  fs.writeFileSync(path.join(dstDir, "index.html"), patchedHtml, "utf8");
  const wbDir = path.join(DIST, "workbenches");
  fs.mkdirSync(wbDir, { recursive: true });
  fs.writeFileSync(path.join(wbDir, `${wb.slug}.html`), patchedHtml, "utf8");

  copyDir(path.join(srcDir, "web"), path.join(dstDir, "web"));
}

// Compute final dist size summary for build logs.
let fileCount = 0;
let totalBytes = 0;
function walk(dir) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) walk(full);
    else {
      fileCount += 1;
      totalBytes += fs.statSync(full).size;
    }
  }
}
walk(DIST);
console.log(`Built dist/: ${fileCount} files, ${(totalBytes / 1024).toFixed(1)} KiB`);
