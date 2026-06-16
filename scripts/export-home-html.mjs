import { mkdir, readFile, writeFile } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { build } from "esbuild";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const source = resolve(root, "src/app/components/transformHome.ts");
const rawHomePath = resolve(root, "src/imports/kaiya-home-redesign.html");
const outDir = resolve(root, "handoff");

const bundle = await build({
  entryPoints: [source],
  bundle: true,
  platform: "node",
  format: "esm",
  write: false,
  logLevel: "silent",
});

const moduleUrl =
  "data:text/javascript;base64," +
  Buffer.from(bundle.outputFiles[0].text, "utf8").toString("base64");

const { transformHome } = await import(moduleUrl);
const rawHome = await readFile(rawHomePath, "utf8");

const variants = [
  ["homepage.html", "day30"],
  ["homepage-day0.html", "day0"],
  ["homepage-day1.html", "day1"],
  ["homepage-power-user.html", "day30"],
  ["homepage-non-kaiya.html", "nonKaiya"],
  ["homepage-non-kaiya-empty.html", "nonKaiyaEmpty"],
  ["homepage-architect.html", "architect"],
];

await mkdir(outDir, { recursive: true });

for (const [fileName, variant] of variants) {
  await writeFile(resolve(outDir, fileName), transformHome(rawHome, variant), "utf8");
}

const indexHtml = `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Tellius Kaiya Home Handoff</title>
  <style>
    body { margin: 0; font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; color: #0E1726; background: #F7F7FB; }
    main { max-width: 860px; margin: 0 auto; padding: 48px 28px; }
    h1 { font-family: Georgia, serif; font-weight: 400; font-size: 34px; margin: 0 0 10px; letter-spacing: -0.03em; }
    p { color: #5C6680; line-height: 1.55; margin: 0 0 28px; }
    .grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
    a { display: block; padding: 18px; border: 1px solid rgba(14,23,38,.1); border-radius: 12px; background: white; color: inherit; text-decoration: none; box-shadow: 0 1px 2px rgba(14,23,38,.04); }
    a:hover { border-color: rgba(69,48,217,.35); box-shadow: 0 10px 30px rgba(14,23,38,.06); }
    b { display: block; font-size: 15px; margin-bottom: 4px; }
    span { color: #5C6680; font-size: 13px; }
  </style>
</head>
<body>
  <main>
    <h1>Tellius Kaiya Home Handoff</h1>
    <p>Static HTML exports for homepage review and engineering implementation. These files can be opened directly from Finder without starting the React dev server.</p>
    <div class="grid">
      <a href="./homepage.html"><b>Kaiya Power User</b><span>Default homepage with missions, briefings, and recommendations.</span></a>
      <a href="./homepage-non-kaiya.html"><b>Non-Kaiya Customer</b><span>Search-first homepage with KPI cards and no Kaiya action pills.</span></a>
      <a href="./homepage-non-kaiya-empty.html"><b>Non-Kaiya Empty Metrics</b><span>Search-first homepage before the user has selected tracked KPIs.</span></a>
      <a href="./homepage-day0.html"><b>Day 0</b><span>New user without connected data.</span></a>
      <a href="./homepage-day1.html"><b>Day 1</b><span>Connected data, first suggestions.</span></a>
      <a href="./homepage-architect.html"><b>Architect Onboarding</b><span>Data source and business view setup flow.</span></a>
      <a href="./artifacts-page.html"><b>Artifacts Page</b><span>Existing artifacts and briefing handoff page.</span></a>
    </div>
  </main>
</body>
</html>`;

await writeFile(resolve(outDir, "homepage-index.html"), indexHtml, "utf8");

console.log(`Exported homepage handoff files to ${outDir}`);
