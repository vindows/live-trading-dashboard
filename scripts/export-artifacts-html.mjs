import { mkdir, writeFile } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { build } from "esbuild";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const source = resolve(root, "src/app/components/ArtifactsHtml.ts");
const output = resolve(root, "handoff/artifacts-page.html");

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

const { buildArtifactsHtml } = await import(moduleUrl);
const html = buildArtifactsHtml(true, "grid");

await mkdir(dirname(output), { recursive: true });
await writeFile(output, html, "utf8");

console.log(`Exported ${output}`);
