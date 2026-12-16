import fs from "node:fs";
import vm from "node:vm";

const artDir = "C:/Users/zeuso/.gemini/antigravity/brain/34a6c936-472c-4da2-9e79-4e06694e4fca";
const rootDir = "C:/Users/zeuso/.gemini/antigravity/scratch/oot-c64-sid";
const sidDir = `${rootDir}/sid`;
const wavDir = `${rootDir}/wav`;
const mp3Dir = `${rootDir}/mp3`;

for (const fn of ["oot_c64_sid_studio.html", "oot_sid_jukebox_inline.html"]) {
  const html = fs.readFileSync(`${artDir}/${fn}`, "utf8");
  if (html.includes(":root")) throw new Error(`:root found in ${fn}`);
  if (html.includes("text-[10px]") || html.includes("text-[11px]")) throw new Error(`Sub-12px micro-text in ${fn}`);
  if (!html.includes("https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js")) throw new Error(`Tailwind missing in ${fn}`);
  if (fn.includes("inline") && (html.includes("min-h-screen") || html.includes("h-screen") || html.includes("100vh"))) {
    throw new Error(`Viewport height rule violated in ${fn}`);
  }

  const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];
  if (scripts.length !== 1) throw new Error(`Expected 1 inline script in ${fn}, got ${scripts.length}`);
  const js = scripts[0][1];

  // 1. Verify zero JS syntax errors
  new vm.Script(js, { filename: fn });

  // 2. Verify DecompressionStream('gzip') unpacks all 82 OST tracks cleanly
  const m = js.match(/PACKED_GZIP_B64\s*=\s*"([A-Za-z0-9+/=]+)"/);
  if (!m) throw new Error(`PACKED_GZIP_B64 missing in ${fn}`);
  const gz = Uint8Array.from(Buffer.from(m[1], "base64"));
  const buf = await new Response(new Blob([gz]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
  const dv = new DataView(buf), u8 = new Uint8Array(buf);
  const mLen = dv.getUint32(0, true);
  const meta = JSON.parse(new TextDecoder().decode(u8.subarray(4, 4 + mLen)));
  if (meta.length !== 82) throw new Error(`Expected 82 tracks in ${fn}, got ${meta.length}`);
  const dLen = dv.getUint16(4 + mLen, true);
  const base = 6 + mLen + dLen;

  // Verify sequential track numbers 01..82 and required fields
  for (let i = 0; i < 82; i++) {
    const expectedNum = String(i + 1).padStart(2, "0");
    if (meta[i].num !== expectedNum) {
      throw new Error(`Track index ${i} expected num=${expectedNum}, got ${meta[i].num}`);
    }
    if (!meta[i].category || !meta[i].title || !meta[i].sid_file) {
      throw new Error(`Missing metadata fields on track ${expectedNum}`);
    }
  }

  // 3. Execute V2 PolyBLEP JS DSP synthesizer across representative OST tracks:
  //    00 (01 Title Theme 6581), 18 (19 Hyrule Field 6581), 39 (40 Great Fairy 8580),
  //    67 (68 Gerudo Valley 6581), 81 (82 End Credits 8580)
  const clsMatch = js.match(/class\s+(MiniSID|JS_SIDChip)\s*\{[\s\S]*?\n    \}/);
  if (!clsMatch) throw new Error(`SID class not found in ${fn}`);
  const clsName = clsMatch[1];
  const ctxObj = {
    PAL_CLOCK: 985248.0,
    ATT: [0.002,0.008,0.016,0.024,0.038,0.056,0.068,0.080,0.100,0.250,0.500,0.800,1.0,3.0,5.0,8.0],
    DEC: [0.006,0.024,0.048,0.072,0.114,0.168,0.204,0.240,0.300,0.750,1.500,2.400,3.0,9.0,15.0,24.0],
    ATTACK_TIMES: [0.002,0.008,0.016,0.024,0.038,0.056,0.068,0.080,0.100,0.250,0.500,0.800,1.0,3.0,5.0,8.0],
    DECAY_TIMES: [0.006,0.024,0.048,0.072,0.114,0.168,0.204,0.240,0.300,0.750,1.500,2.400,3.0,9.0,15.0,24.0],
    Math, Float32Array, Float64Array, Uint8Array, Int32Array
  };
  vm.createContext(ctxObj);
  const SidClass = vm.runInContext(`(${clsMatch[0]})`, ctxObj);

  for (const tidx of [0, 18, 39, 67, 81]) {
    const tm = meta[tidx];
    const stream = u8.subarray(base + tm.stream_offset, base + tm.stream_offset + tm.stream_length);
    const chip = new SidClass(48000, tm.model);
    const out = new Float32Array(960);
    let pc = 0, wait = 0, peak = 0, sumSq = 0, totalN = 0;
    for (let f = 0; f < 300; f++) {
      if (wait > 0) wait--;
      else {
        let g = 0;
        while (pc < stream.length && g++ < 200) {
          const c = stream[pc++];
          if (c === 0xFF) { pc = tm.loop_byte_offset; continue; }
          if (c >= 0x80) { wait = c - 0x81; break; }
          if (c >= 0x20) { const r = c - 0x20; chip.writeReg(r, stream[pc++]); chip.writeReg(r + 1, stream[pc++]); }
          else chip.writeReg(c, stream[pc++]);
        }
      }
      if (clsName === "MiniSID") chip.render(out, 0, 958);
      else chip.renderChunk(out, 0, 958, true);
      for (let i = 0; i < 958; i++) {
        const v = out[i];
        if (!Number.isFinite(v)) throw new Error(`Non-finite sample in ${fn} track ${tm.num}`);
        const av = Math.abs(v);
        if (av > peak) peak = av;
        sumSq += v * v;
      }
      totalN += 958;
    }
    const rms = Math.sqrt(sumSq / totalN);
    if (peak < 0.20 || peak > 0.99 || rms < 0.05) {
      throw new Error(`Unexpected JS DSP level in ${fn} track ${tm.num} (${tm.title}): peak=${peak.toFixed(3)}, rms=${rms.toFixed(3)}`);
    }
  }

  if (fn.includes("inline")) {
    if (!html.includes('id="volSlider"') || !html.includes("togMasterMute()")) {
      throw new Error(`Volume slider missing in ${fn}`);
    }
  } else {
    if (!html.includes('id="masterVolSlider"') || !html.includes("toggleMasterMute()")) {
      throw new Error(`Master volume slider missing in ${fn}`);
    }
  }

  console.log(`PASS ${fn} | Volume Slider OK | V2 PolyBLEP JS DSP Audio OK | Web Gzip Unpack OK | 82/82 OST tracks (${(buf.byteLength / 1024).toFixed(1)} KB unpacked)`);
}

// Verify standalone offline HTML & Windows EXE
const standaloneHtml = fs.readFileSync(`${rootDir}/oot_c64_sid_studio.html`, "utf8");
const stScripts = [...standaloneHtml.matchAll(/<script>([\s\S]*?)<\/script>/g)];
if (stScripts.length !== 1) throw new Error(`Expected 1 inline script in standalone HTML`);
new vm.Script(stScripts[0][1], { filename: "standalone_oot_c64_sid_studio.html" });
if (!standaloneHtml.includes('id="masterVolSlider"') || !standaloneHtml.includes("cycleDesktopTheme()")) {
  throw new Error("Standalone HTML missing volume slider or theme switcher");
}
const exeStat = fs.statSync(`${rootDir}/SID_of_Time_C64_OST.exe`);
console.log(`PASS Standalone HTML & SID_of_Time_C64_OST.exe (${(exeStat.size / 1024).toFixed(1)} KB)`);

const sidCount = fs.readdirSync(sidDir).filter(f => f.endsWith(".sid")).length;
const wavCount = fs.readdirSync(wavDir).filter(f => f.endsWith(".wav")).length;
const mp3Files = fs.readdirSync(mp3Dir);
if (sidCount !== 82) throw new Error(`Expected 82 .sid files, got ${sidCount}`);
if (wavCount !== 82) throw new Error(`Expected 82 .wav files, got ${wavCount}`);
console.log(`Disk deliverables verified: ${sidCount} .sid binaries | ${wavCount} .wav masters | ${mp3Files.length} mp3/ deliverables`);
