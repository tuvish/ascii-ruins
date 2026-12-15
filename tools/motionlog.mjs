// Log hero speed and distance to the torch at 30 fps (for syncing sound). Prints JSON lines.
import { resolve } from "node:path"; import { homedir } from "node:os"; import { pathToFileURL, fileURLToPath } from "node:url"; import { dirname } from "node:path";
const { launch, serve } = await import(pathToFileURL(resolve(homedir(), "pixel-splats/tools/chrome.mjs")).href);
const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const srv = await serve(ROOT); const b = await launch({ width: 1000, height: 1080 });
await b.send("Page.navigate", { url: `${srv.url}rain-gate.html?rec&w=1000&h=1080` });
for (let i = 0; i < 600; i++) { try { if (await b.ev("!!(window.__rec && window.__rec.ready)")) break; } catch {} await new Promise(r => setTimeout(r, 200)); }
const rows = [];
for (let f = 0; f < 660; f++) { await b.ev("__rec.step(1)"); rows.push(await b.ev("JSON.stringify(__dbg())")); }
console.log("[" + rows.join(",") + "]"); process.exit(0);
