#!/usr/bin/env node
/**
 * Build the one-page manifesto PDF from assets/docs/manifesto-theatrical-cut.md.
 * Run by hand after the wording changes: node scripts/build-manifesto-sheet.mjs
 * Needs the repository's Playwright dependency. Writes one file in assets/downloads/.
 */
import { createHash } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const OUT = join(ROOT, "assets/downloads/overkill-hill-manifesto-one-page.pdf");
const data = (path, type) =>
  `data:${type};base64,${readFileSync(join(ROOT, path)).toString("base64")}`;
const font = (family, file) =>
  `@font-face{font-family:"${family}";src:url(${data(`assets/fonts/${file}`, "font/woff2")})}`;
const escape = (text) => text.replace(/&/g, "&amp;").replace(/</g, "&lt;");
const curl = (text) => text.replace(/"([^"]*)"/g, "“$1”").replace(/'/g, "’");
const show = (text) => escape(curl(text));

const source = readFileSync(join(ROOT, "assets/docs/manifesto-theatrical-cut.md"), "utf8")
  .replace(/\r\n/g, "\n");
const section = (name) => source.split(`\n## ${name}\n`)[1].split("\n## ")[0];
const line = (name) => section(name).match(/^> (.+)$/m)[1];
const principles = [...section("Principles").matchAll(/^### (.+)\n\n> (.+)$/gm)];
if (principles.length !== 12) throw new Error(`Expected 12 principles, found ${principles.length}`);

const markup = `<!DOCTYPE html><html lang="en-US"><head><meta charset="utf-8">
<title>The OverKill Hill P³ Manifesto on one page</title><style>
${font("Alfa Slab One", "alfa-slab-one-400-latin.woff2")}
${font("DM Sans", "dm-sans-400-latin.woff2")}
${font("JetBrains Mono", "jetbrains-mono-400-latin.woff2")}
@page{size:letter;margin:0}
*{box-sizing:border-box;margin:0}
body{width:816px;height:1056px;display:flex;flex-direction:column;overflow:hidden;
  background:#fff;color:#0f172a;font:400 14.5px/1.36 "DM Sans"}
header{height:240px;padding:30px 0 0 48px;color:#fff;background:#0a1f1b
  url(${data("assets/img/og/manifesto-share-1200x630.jpg", "image/jpeg")}) -18px 0/1150px auto no-repeat}
.eyebrow,footer{font-family:"JetBrains Mono";font-size:10.5px;letter-spacing:.04em}
h1{font:400 50px/.98 "Alfa Slab One";margin:8px 0 12px;text-shadow:0 2px 0 #0a1f1b}
.opening{width:330px;font-size:17px;line-height:1.35;text-shadow:0 1px 2px #0a1f1b}
ol{flex:1;list-style:none;padding:24px 48px 0;display:grid;grid-template-columns:1fr 1fr;
  grid-auto-flow:column;grid-template-rows:repeat(6,auto);align-content:space-between;column-gap:40px}
li{display:grid;align-content:start;padding-bottom:10px;grid-template-columns:42px 1fr;border-top:1.5px solid #c46a2c;padding-top:9px}
.n{font:400 21px/1 "Alfa Slab One";color:#a8541d}
li p{text-wrap:balance}
h2{font:400 15.5px/1.2 "Alfa Slab One";margin-bottom:5px}
.close{margin:0 48px;padding:12px 0;border-top:4px solid #1c3a34;
  font:400 19px/1.25 "Alfa Slab One";color:#1c3a34}
footer{display:flex;justify-content:space-between;padding:0 48px 26px;color:#475569}
footer a{color:inherit}
</style></head><body>
<header><p class="eyebrow">OverKill Hill P³™</p><h1>The<br>Manifesto</h1>
<p class="opening">${show(line("Opening"))}</p></header>
<ol>${principles.map(([, title, quote], i) => `<li><span class="n">${String(i + 1).padStart(2, "0")}</span>
<div><h2>${show(title)}</h2><p>${show(quote)}</p></div></li>`).join("")}</ol>
<p class="close">${show(line("Closing"))}</p>
<footer><span>The full climb: <a href="https://overkillhill.com/manifesto/">overkillhill.com/manifesto</a></span>
<span>Precision · Protocol · Promptcraft</span></footer>
</body></html>`;

const browser = await chromium.launch();
try {
  const page = await browser.newPage({ viewport: { width: 816, height: 1056 } });
  await page.setContent(markup, { waitUntil: "load" });
  await page.evaluate(() => document.fonts.ready);
  const over = await page.evaluate(() =>
    [document.body, ...document.querySelectorAll("header,ol,li")]
      .filter((el) => el.scrollHeight > el.clientHeight + 2).map((el) => el.tagName));
  if (over.length) throw new Error(`Text runs past its space in: ${over.join(", ")}`);
  const pdf = await page.pdf({ preferCSSPageSize: true, printBackground: true, tagged: true });
  // A PDF comment records which wording this file was built from. It sits before the
  // last startxref, after every indexed object, so no offset changes and %%EOF stays last.
  const stamp = createHash("sha256").update(source).digest("hex");
  const end = pdf.lastIndexOf("startxref");
  if (end < 0) throw new Error("The PDF has no startxref marker");
  writeFileSync(OUT, Buffer.concat([
    pdf.subarray(0, end), Buffer.from(`% source-sha256: ${stamp}\n`), pdf.subarray(end),
  ]));
  console.log(`Wrote ${OUT}`);
} finally {
  await browser.close();
}
