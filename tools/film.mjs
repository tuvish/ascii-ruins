// Film rain-gate.html frame by frame (fixed 30 fps step) into an MP4.
//   node tools/film.mjs [--page rain-gate.html] [--seconds 22] [--w 720] [--h 1280] [--out out/rain-gate.mp4] [--at 0]
// --at N writes only the frame at N seconds as a JPEG (quick look).
// Uses the headless-Chrome helper from ~/pixel-splats/tools/chrome.mjs (Node 22+, CHROME env var).
import { spawn } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { homedir } from "node:os";
import { pathToFileURL } from "node:url";

const { launch, serve, args } = await import(pathToFileURL(resolve(homedir(), "pixel-splats/tools/chrome.mjs")).href);
const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const a = args();
const page = a.page || "rain-gate.html", w = +(a.w || 720), h = +(a.h || 1280), fps = 30, secs = +(a.seconds || 22);
const out = a.out || (a.at !== undefined ? `out/frame-${a.at}.jpg` : "out/rain-gate.mp4");
mkdirSync(dirname(resolve(ROOT, out)), { recursive: true });

const srv = await serve(ROOT);
const b = await launch({ width: w, height: h });
const t0 = Date.now();
try {
  await b.send("Page.navigate", { url: `${srv.url}${page}?rec&w=${w}&h=${h}${a.q ? "&" + a.q : ""}` });
  for (let i = 0; ; i++) {
    try { if (await b.ev("!!(window.__rec && window.__rec.ready)")) break; } catch { /* loading */ }
    if (i > 600) throw new Error("page never got ready: " + b.errors.slice(0, 3).join(" | "));
    await new Promise((r) => setTimeout(r, 200));
  }
  if (a.at !== undefined) {
    await b.ev(`__rec.step(${Math.max(1, Math.round(+a.at * fps))})`);
    writeFileSync(resolve(ROOT, out), Buffer.from(await b.ev("__rec.shot()"), "base64"));
    console.log(out);
  } else {
    const ff = spawn("ffmpeg", ["-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-r", String(fps), "-i", "-",
      "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", resolve(ROOT, out)], { stdio: ["pipe", "inherit", "inherit"] });
    const done = new Promise((r) => ff.on("close", r));
    const n = Math.round(secs * fps);
    for (let f = 0; f < n; f++) {
      await b.ev("__rec.step(1)");
      const jpg = Buffer.from(await b.ev("__rec.shot()"), "base64");
      if (!ff.stdin.write(jpg)) await new Promise((r) => ff.stdin.once("drain", r));
      if (f % 90 === 0) console.log(`frame ${f}/${n}`);
    }
    ff.stdin.end(); await done;
    console.log(`${out}: ${n} frames in ${((Date.now() - t0) / 1000).toFixed(0)} s`);
  }
  if (b.errors.length) console.log("page errors:", b.errors.slice(0, 5).join(" | "));
} finally { await b.close(); srv.close(); }
