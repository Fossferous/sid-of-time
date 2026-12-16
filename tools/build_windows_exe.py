"""
Build the standalone Windows desktop executable (SID_of_Time_C64_OST.exe) and
standalone offline-ready HTML workstation (oot_c64_sid_studio.html).

Features baked into SID_of_Time_C64_OST.exe:
  - Single portable zero-dependency Win32 GUI .exe (< 1 MB) compiled via csc.exe
  - Custom multi-resolution (16, 32, 48, 64, 256 px) C64 SID + Golden Triforce .ico
  - 100% offline pre-compiled CSS + 4 switchable themes:
      1. Hyrule Dark (Default studio slate + SID cyan)
      2. CBM-64 Blue (Authentic 1982 Commodore 64 breadbin palette)
      3. CRT Phosphor (Commodore 1702 green phosphor monitor)
      4. Studio Light (Clean daylight console)
  - Chromeless native Desktop App Window via 127.0.0.1 loopback + Edge/Chrome --app
  - Instant clean shutdown on window close via navigator.sendBeacon('/quit')
"""

import base64
import gzip
import math
import os
import struct
import subprocess
import zlib

ROOT = r"C:\Users\zeuso\.gemini\antigravity\scratch\oot-c64-sid"
BUILD_DIR = os.path.join(ROOT, "build")
CSC_EXE = r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"


# =============================================================================
# 1. Pure-Python Multi-Resolution C64 SID Chip + Golden Triforce Icon (.ICO)
# =============================================================================
def encode_png_rgba(width: int, height: int, rgba: bytes) -> bytes:
    """Encode raw RGBA bytes into a standard PNG image."""
    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    raw_rows = bytearray()
    stride = width * 4
    for y in range(height):
        raw_rows.append(0)  # Filter type 0 (None)
        raw_rows.extend(rgba[y * stride : (y + 1) * stride])

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw_rows), level=9)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def render_icon_rgba(size: int) -> bytes:
    """Render an anti-aliased C64 SID ceramic IC + Golden Triforce emblem."""
    buf = bytearray(size * size * 4)
    inv = 1.0 / size

    def inside_tri(px: float, py: float, ax: float, ay: float, bx: float, by: float, cx: float, cy: float) -> bool:
        v0x, v0y = cx - ax, cy - ay
        v1x, v1y = bx - ax, by - ay
        v2x, v2y = px - ax, py - ay
        dot00 = v0x * v0x + v0y * v0y
        dot01 = v0x * v1x + v0y * v1y
        dot02 = v0x * v2x + v0y * v2y
        dot11 = v1x * v1x + v1y * v1y
        dot12 = v1x * v2x + v1y * v2y
        denom = dot00 * dot11 - dot01 * dot01
        if abs(denom) < 1e-9:
            return False
        inv_d = 1.0 / denom
        u = (dot11 * dot02 - dot01 * dot12) * inv_d
        v = (dot00 * dot12 - dot01 * dot02) * inv_d
        return (u >= 0.0) and (v >= 0.0) and (u + v <= 1.0)

    t_top = (0.50, 0.20, 0.35, 0.47, 0.65, 0.47)
    t_bl = (0.35, 0.47, 0.20, 0.74, 0.50, 0.74)
    t_br = (0.65, 0.47, 0.50, 0.74, 0.80, 0.74)
    offsets = ((0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75))

    for y in range(size):
        for x in range(size):
            r_acc = g_acc = b_acc = a_acc = 0.0
            for ox, oy in offsets:
                u = (x + ox) * inv
                v = (y + oy) * inv

                dx = max(0.0, abs(u - 0.5) - (0.43 - 0.14))
                dy = max(0.0, abs(v - 0.5) - (0.43 - 0.14))
                dist_corner = math.hypot(dx, dy)

                if dist_corner <= 0.14:
                    shade = 1.05 - 0.30 * (u * 0.45 + v * 0.75)
                    if dist_corner > 0.105 or abs(u - 0.5) > 0.395 or abs(v - 0.5) > 0.395:
                        cr, cg, cb = 56, 189, 248  # SID cyan rim
                    else:
                        cr = int(32 * shade + 10)
                        cg = int(36 * shade + 14)
                        cb = int(92 * shade + 28)

                        # C64 4-color badge stripe near bottom
                        if 0.80 <= v <= 0.845 and 0.20 <= u <= 0.80:
                            if u < 0.35:
                                cr, cg, cb = 239, 68, 68
                            elif u < 0.50:
                                cr, cg, cb = 250, 204, 21
                            elif u < 0.65:
                                cr, cg, cb = 34, 197, 94
                            else:
                                cr, cg, cb = 56, 189, 248

                        # Golden Triforce
                        if (
                            inside_tri(u, v, *t_top)
                            or inside_tri(u, v, *t_bl)
                            or inside_tri(u, v, *t_br)
                        ):
                            bevel = 1.10 - 0.26 * (v - 0.20) - 0.12 * (u - 0.5)
                            cr = min(255, int(252 * bevel))
                            cg = min(255, int(206 * bevel))
                            cb = min(255, int(42 * bevel))

                    r_acc += cr
                    g_acc += cg
                    b_acc += cb
                    a_acc += 255.0
                else:
                    in_pin_x = (0.01 <= u <= 0.08) or (0.92 <= u <= 0.99)
                    pin_band = any(abs(v - py) <= 0.042 for py in (0.26, 0.42, 0.58, 0.74))
                    if in_pin_x and pin_band:
                        r_acc += 218
                        g_acc += 178
                        b_acc += 58
                        a_acc += 255.0

            idx = (y * size + x) * 4
            a_val = int(a_acc * 0.25)
            if a_val > 0:
                scale = 255.0 / max(1.0, a_acc)
                buf[idx] = min(255, int(r_acc * scale))
                buf[idx + 1] = min(255, int(g_acc * scale))
                buf[idx + 2] = min(255, int(b_acc * scale))
                buf[idx + 3] = a_val

    return bytes(buf)


def build_ico_file(ico_path: str) -> str:
    """Build multi-size Windows .ICO (16, 32, 48, 64, 256) and return 64px PNG data URI."""
    sizes = [16, 32, 48, 64, 256]
    png_blobs = []
    png64_b64 = ""
    for sz in sizes:
        rgba = render_icon_rgba(sz)
        png = encode_png_rgba(sz, sz, rgba)
        png_blobs.append((sz, png))
        if sz == 64:
            png64_b64 = base64.b64encode(png).decode("ascii")

    header = struct.pack("<HHH", 0, 1, len(png_blobs))
    dir_entries = bytearray()
    offset = 6 + 16 * len(png_blobs)
    payload = bytearray()

    for sz, png in png_blobs:
        w_byte = 0 if sz == 256 else sz
        h_byte = 0 if sz == 256 else sz
        dir_entries.extend(struct.pack("<BBBBHHII", w_byte, h_byte, 0, 0, 1, 32, len(png), offset))
        payload.extend(png)
        offset += len(png)

    with open(ico_path, "wb") as f:
        f.write(header + dir_entries + payload)

    return f"data:image/png;base64,{png64_b64}"


# =============================================================================
# 2. Complete Offline CSS + 4 Switchable Retro/Studio Hardware Color Themes
# =============================================================================
STANDALONE_CSS = r"""
  <style id="standaloneOfflineStyles">
    /* Theme Palettes */
    html, html[data-theme="dark"] {
      --background: #0b101b;
      --foreground: #f1f5f9;
      --card: #131b2e;
      --secondary: #1c2740;
      --secondary-foreground: #e2e8f0;
      --primary: #38bdf8;
      --primary-foreground: #071324;
      --muted-foreground: #94a3b8;
      --border: #283655;
      color-scheme: dark;
    }
    html[data-theme="c64"] {
      --background: #2b2066;
      --foreground: #d3cbff;
      --card: #352879;
      --secondary: #433494;
      --secondary-foreground: #e6e1ff;
      --primary: #867ade;
      --primary-foreground: #181042;
      --muted-foreground: #a59be8;
      --border: #6c5eb5;
      color-scheme: dark;
    }
    html[data-theme="crt"] {
      --background: #051109;
      --foreground: #d1fae5;
      --card: #091d10;
      --secondary: #0f2c19;
      --secondary-foreground: #bbf7d0;
      --primary: #22c55e;
      --primary-foreground: #031207;
      --muted-foreground: #6ee7b7;
      --border: #194a2a;
      color-scheme: dark;
    }
    html[data-theme="light"] {
      --background: #f1f5f9;
      --foreground: #0f172a;
      --card: #ffffff;
      --secondary: #e2e8f0;
      --secondary-foreground: #1e293b;
      --primary: #0284c7;
      --primary-foreground: #ffffff;
      --muted-foreground: #475569;
      --border: #cbd5e1;
      color-scheme: light;
    }

    /* Preflight Reset */
    *, *::before, *::after { box-sizing: border-box; border-width: 0; border-style: solid; border-color: var(--border); }
    html { line-height: 1.5; font-family: Inter, "Segoe UI", system-ui, -apple-system, sans-serif; }
    body { margin: 0; background-color: var(--background); color: var(--foreground); }
    h1, h2, h3, p { margin: 0; }
    button, input, select { font-family: inherit; font-size: 100%; color: inherit; margin: 0; padding: 0; background: transparent; }
    button, select { cursor: pointer; }
    canvas, svg { display: block; }

    /* Custom Scrollbar & Range Sliders */
    ::-webkit-scrollbar { width: 8px; height: 8px; }
    ::-webkit-scrollbar-track { background: var(--background); border-radius: 6px; }
    ::-webkit-scrollbar-thumb { background: var(--border); border-radius: 6px; }
    ::-webkit-scrollbar-thumb:hover { background: var(--primary); }
    input[type="range"] { accent-color: var(--primary); }

    /* Offline Compiled Utility Classes */
    .antialiased { -webkit-font-smoothing: antialiased; }
    .select-none { user-select: none; }
    .cursor-pointer { cursor: pointer; }
    .hidden { display: none !important; }
    .inline-block { display: inline-block; }
    .flex { display: flex; }
    .flex-1 { flex: 1 1 0%; }
    .flex-col { flex-direction: column; }
    .flex-wrap { flex-wrap: wrap; }
    .shrink-0 { flex-shrink: 0; }
    .items-center { align-items: center; }
    .justify-between { justify-content: space-between; }
    .justify-center { justify-content: center; }
    .grid { display: grid; }
    .grid-cols-1 { grid-template-columns: repeat(1, minmax(0, 1fr)); }
    .grid-cols-5 { grid-template-columns: repeat(5, minmax(0, 1fr)); }
    .grid-cols-12 { grid-template-columns: repeat(12, minmax(0, 1fr)); }
    .col-span-2 { grid-column: span 2 / span 2; }
    .col-span-3 { grid-column: span 3 / span 3; }
    .col-span-4 { grid-column: span 4 / span 4; }

    .max-w-6xl { max-width: 72rem; }
    .mx-auto { margin-left: auto; margin-right: auto; }
    .ml-2 { margin-left: 0.5rem; }
    .mt-1 { margin-top: 0.25rem; }

    .w-full { width: 100%; }
    .w-4 { width: 1rem; }
    .w-8 { width: 2rem; }
    .w-9 { width: 2.25rem; }
    .w-10 { width: 2.5rem; }
    .w-16 { width: 4rem; }
    .w-24 { width: 6rem; }
    .w-28 { width: 7rem; }
    .min-w-0 { min-width: 0px; }
    .min-w-\[160px\] { min-width: 160px; }

    .h-1\.5 { height: 0.375rem; }
    .h-2 { height: 0.5rem; }
    .h-4 { height: 1rem; }
    .h-14 { height: 3.5rem; }
    .min-h-\[28px\] { min-height: 28px; }
    .max-h-\[460px\] { max-height: 460px; }

    .gap-1 { gap: 0.25rem; }
    .gap-1\.5 { gap: 0.375rem; }
    .gap-2 { gap: 0.5rem; }
    .gap-2\.5 { gap: 0.625rem; }
    .gap-3 { gap: 0.75rem; }
    .gap-4 { gap: 1rem; }
    .gap-10 { gap: 2.5rem; }

    .space-y-0\.5 > :not([hidden]) ~ :not([hidden]) { margin-top: 0.125rem; }
    .space-y-1 > :not([hidden]) ~ :not([hidden]) { margin-top: 0.25rem; }
    .space-y-1\.5 > :not([hidden]) ~ :not([hidden]) { margin-top: 0.375rem; }
    .space-y-2 > :not([hidden]) ~ :not([hidden]) { margin-top: 0.5rem; }
    .space-y-3 > :not([hidden]) ~ :not([hidden]) { margin-top: 0.75rem; }
    .space-y-4 > :not([hidden]) ~ :not([hidden]) { margin-top: 1rem; }

    .p-1\.5 { padding: 0.375rem; }
    .p-2\.5 { padding: 0.625rem; }
    .p-3 { padding: 0.75rem; }
    .p-3\.5 { padding: 0.875rem; }
    .p-4 { padding: 1rem; }
    .p-5 { padding: 1.25rem; }
    .pb-1 { padding-bottom: 0.25rem; }
    .pl-3 { padding-left: 0.75rem; }
    .pr-1 { padding-right: 0.25rem; }
    .px-1\.5 { padding-left: 0.375rem; padding-right: 0.375rem; }
    .px-2 { padding-left: 0.5rem; padding-right: 0.5rem; }
    .px-2\.5 { padding-left: 0.625rem; padding-right: 0.625rem; }
    .px-3 { padding-left: 0.75rem; padding-right: 0.75rem; }
    .px-3\.5 { padding-left: 0.875rem; padding-right: 0.875rem; }
    .px-5 { padding-left: 1.25rem; padding-right: 1.25rem; }
    .py-0\.5 { padding-top: 0.125rem; padding-bottom: 0.125rem; }
    .py-1 { padding-top: 0.25rem; padding-bottom: 0.25rem; }
    .py-1\.5 { padding-top: 0.375rem; padding-bottom: 0.375rem; }
    .py-2 { padding-top: 0.5rem; padding-bottom: 0.5rem; }
    .py-4 { padding-top: 1rem; padding-bottom: 1rem; }

    .font-mono { font-family: "JetBrains Mono", Consolas, "Courier New", monospace; }
    .font-semibold { font-weight: 600; }
    .font-bold { font-weight: 700; }
    .text-xs { font-size: 0.75rem; line-height: 1rem; }
    .text-sm { font-size: 0.875rem; line-height: 1.25rem; }
    .text-base { font-size: 1rem; line-height: 1.5rem; }
    .text-lg { font-size: 1.125rem; line-height: 1.75rem; }
    .leading-relaxed { line-height: 1.625; }
    .tracking-tight { letter-spacing: -0.025em; }
    .tracking-wide { letter-spacing: 0.025em; }
    .text-left { text-align: left; }
    .text-center { text-align: center; }
    .text-right { text-align: right; }
    .underline { text-decoration: underline; }
    .truncate { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

    .rounded { border-radius: 0.25rem; }
    .rounded-md { border-radius: 0.375rem; }
    .rounded-lg { border-radius: 0.5rem; }
    .rounded-xl { border-radius: 0.75rem; }
    .border { border-width: 1px; }
    .border-2 { border-width: 2px; }
    .border-b { border-bottom-width: 1px; }
    .border-l { border-left-width: 1px; }
    .overflow-hidden { overflow: hidden; }
    .overflow-y-auto { overflow-y: auto; }
    .opacity-90 { opacity: 0.9; }
    .shadow-sm { box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.24); }
    .transition { transition: all 140ms cubic-bezier(0.4, 0, 0.2, 1); }

    .bg-\[var\(--background\)\] { background-color: var(--background); }
    .bg-\[var\(--card\)\] { background-color: var(--card); }
    .bg-\[var\(--primary\)\] { background-color: var(--primary); }
    .bg-\[var\(--secondary\)\] { background-color: var(--secondary); }
    .text-\[var\(--foreground\)\] { color: var(--foreground); }
    .text-\[var\(--muted-foreground\)\] { color: var(--muted-foreground); }
    .text-\[var\(--primary\)\] { color: var(--primary); }
    .text-\[var\(--primary-foreground\)\] { color: var(--primary-foreground); }
    .text-\[var\(--secondary-foreground\)\] { color: var(--secondary-foreground); }
    .border-\[var\(--border\)\] { border-color: var(--border); }
    .border-\[var\(--primary\)\] { border-color: var(--primary); }
    .accent-\[var\(--primary\)\] { accent-color: var(--primary); }

    .hover\:border-\[var\(--primary\)\]:hover { border-color: var(--primary); }
    .hover\:text-\[var\(--foreground\)\]:hover { color: var(--foreground); }
    .hover\:opacity-80:hover { opacity: 0.8; }
    .hover\:opacity-90:hover { opacity: 0.9; }
    .focus\:outline-none:focus { outline: none; }
    .focus\:border-\[var\(--primary\)\]:focus { border-color: var(--primary); }
    .active\:scale-95:active { transform: scale(0.95); }

    @media (min-width: 640px) {
      .sm\:inline { display: inline !important; }
      .sm\:w-28 { width: 7rem; }
      .sm\:grid-cols-2 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
    @media (min-width: 768px) {
      .md\:inline { display: inline !important; }
      .md\:p-6 { padding: 1.5rem; }
      .md\:grid-cols-4 { grid-template-columns: repeat(4, minmax(0, 1fr)); }
    }
    @media (min-width: 1024px) {
      .lg\:grid-cols-12 { grid-template-columns: repeat(12, minmax(0, 1fr)); }
      .lg\:col-span-5 { grid-column: span 5 / span 5; }
      .lg\:col-span-6 { grid-column: span 6 / span 6; }
      .lg\:col-span-7 { grid-column: span 7 / span 7; }
    }
  </style>
"""


# =============================================================================
# 3. C# Zero-Dependency Native Win32 Desktop App Launcher (csc.exe)
# =============================================================================
CSHARP_LAUNCHER = r"""
using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Net.Sockets;
using System.Reflection;
using System.Text;
using System.Threading;

[assembly: AssemblyTitle("SID OF TIME - Complete 82-Track Ocarina of Time CBM-64 OST")]
[assembly: AssemblyDescription("Standalone CBM-64 MOS 6581/8580 SID OST Workstation & Playable Ocarina")]
[assembly: AssemblyCompany("Hyrule Demoscene 2026")]
[assembly: AssemblyProduct("SID OF TIME C64 OST Studio")]
[assembly: AssemblyVersion("2.0.82.0")]
[assembly: AssemblyFileVersion("2.0.82.0")]

namespace SidOfTimeApp
{
    internal static class Program
    {
        private static byte[] _htmlBytes;
        private static byte[] _icoBytes;
        private static long _lastPingTicks;
        private static volatile bool _hasServedMain;
        private static volatile bool _shouldQuit;

        [STAThread]
        private static int Main(string[] args)
        {
            bool smokeTest = false;
            foreach (string a in args)
            {
                if (string.Equals(a, "--smoke-test", StringComparison.OrdinalIgnoreCase))
                    smokeTest = true;
            }

            _htmlBytes = LoadGzipResource("app.html.gz");
            _icoBytes = LoadRawResource("app.ico");
            if (_htmlBytes == null || _htmlBytes.Length < 100000)
                return 2;

            TcpListener listener = new TcpListener(IPAddress.Loopback, 0);
            listener.Start();
            int port = ((IPEndPoint)listener.LocalEndpoint).Port;
            string url = "http://127.0.0.1:" + port + "/";

            _lastPingTicks = DateTime.UtcNow.Ticks;

            Thread serverThread = new Thread(() => RunHttpLoop(listener));
            serverThread.IsBackground = true;
            serverThread.Start();

            if (smokeTest)
            {
                try
                {
                    using (WebClient wc = new WebClient())
                    {
                        byte[] resp = wc.DownloadData(url);
                        if (resp.Length != _htmlBytes.Length)
                            return 3;
                        wc.DownloadData(url + "ping");
                        wc.UploadData(url + "quit", "POST", new byte[0]);
                    }
                    Console.WriteLine("SMOKE_TEST_OK port=" + port + " bytes=" + _htmlBytes.Length);
                    listener.Stop();
                    return 0;
                }
                catch (Exception ex)
                {
                    Console.Error.WriteLine("SMOKE_TEST_FAIL: " + ex.Message);
                    return 4;
                }
            }

            LaunchDesktopAppWindow(url);

            DateTime startUtc = DateTime.UtcNow;
            while (!_shouldQuit)
            {
                Thread.Sleep(400);
                double idleSec = (DateTime.UtcNow - new DateTime(Interlocked.Read(ref _lastPingTicks), DateTimeKind.Utc)).TotalSeconds;
                if (!_hasServedMain)
                {
                    if ((DateTime.UtcNow - startUtc).TotalSeconds > 30.0)
                        break;
                }
                else
                {
                    // Allow up to 180s idle to tolerate Chromium background timer throttling when minimized
                    if (idleSec > 180.0)
                        break;
                }
            }

            try { listener.Stop(); } catch { }
            return 0;
        }

        private static byte[] LoadGzipResource(string name)
        {
            Assembly asm = Assembly.GetExecutingAssembly();
            using (Stream s = asm.GetManifestResourceStream(name))
            {
                if (s == null) return null;
                using (GZipStream gz = new GZipStream(s, CompressionMode.Decompress))
                using (MemoryStream ms = new MemoryStream())
                {
                    gz.CopyTo(ms);
                    return ms.ToArray();
                }
            }
        }

        private static byte[] LoadRawResource(string name)
        {
            Assembly asm = Assembly.GetExecutingAssembly();
            using (Stream s = asm.GetManifestResourceStream(name))
            {
                if (s == null) return new byte[0];
                using (MemoryStream ms = new MemoryStream())
                {
                    s.CopyTo(ms);
                    return ms.ToArray();
                }
            }
        }

        private static void LaunchDesktopAppWindow(string url)
        {
            string pf86 = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86);
            string pf64 = Environment.GetEnvironmentVariable("ProgramW6432") ?? Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles);
            string localApp = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);

            string[] candidates = new string[]
            {
                Path.Combine(pf86, @"Microsoft\Edge\Application\msedge.exe"),
                Path.Combine(pf64, @"Microsoft\Edge\Application\msedge.exe"),
                Path.Combine(localApp, @"Microsoft\Edge\Application\msedge.exe"),
                Path.Combine(pf64, @"Google\Chrome\Application\chrome.exe"),
                Path.Combine(pf86, @"Google\Chrome\Application\chrome.exe"),
                Path.Combine(localApp, @"Google\Chrome\Application\chrome.exe"),
                Path.Combine(pf64, @"BraveSoftware\Brave-Browser\Application\brave.exe")
            };

            foreach (string exe in candidates)
            {
                if (!string.IsNullOrEmpty(exe) && File.Exists(exe))
                {
                    try
                    {
                        ProcessStartInfo psi = new ProcessStartInfo
                        {
                            FileName = exe,
                            Arguments = "--app=\"" + url + "\" --window-size=1320,920",
                            UseShellExecute = false
                        };
                        Process.Start(psi);
                        return;
                    }
                    catch { }
                }
            }

            // Fallback: open in user's default browser
            Process.Start(new ProcessStartInfo(url) { UseShellExecute = true });
        }

        private static void RunHttpLoop(TcpListener listener)
        {
            while (!_shouldQuit)
            {
                TcpClient client = null;
                try
                {
                    client = listener.AcceptTcpClient();
                    ThreadPool.QueueUserWorkItem(HandleClient, client);
                }
                catch
                {
                    if (client != null) { try { client.Close(); } catch { } }
                    break;
                }
            }
        }

        private static void HandleClient(object state)
        {
            using (TcpClient client = (TcpClient)state)
            {
                try
                {
                    client.ReceiveTimeout = 3000;
                    client.SendTimeout = 5000;
                    using (NetworkStream ns = client.GetStream())
                    {
                        byte[] reqBuf = new byte[2048];
                        int n = ns.Read(reqBuf, 0, reqBuf.Length);
                        if (n <= 0) return;

                        string reqLine = Encoding.ASCII.GetString(reqBuf, 0, n);
                        int sp1 = reqLine.IndexOf(' ');
                        int sp2 = sp1 > 0 ? reqLine.IndexOf(' ', sp1 + 1) : -1;
                        string path = (sp1 > 0 && sp2 > sp1) ? reqLine.Substring(sp1 + 1, sp2 - sp1 - 1) : "/";
                        int qIdx = path.IndexOf('?');
                        if (qIdx >= 0) path = path.Substring(0, qIdx);

                        Interlocked.Exchange(ref _lastPingTicks, DateTime.UtcNow.Ticks);

                        if (path == "/ping")
                        {
                            WriteResponse(ns, "204 No Content", "text/plain", new byte[0]);
                        }
                        else if (path == "/quit")
                        {
                            WriteResponse(ns, "204 No Content", "text/plain", new byte[0]);
                            _shouldQuit = true;
                        }
                        else if (path == "/favicon.ico")
                        {
                            WriteResponse(ns, "200 OK", "image/x-icon", _icoBytes);
                        }
                        else
                        {
                            _hasServedMain = true;
                            WriteResponse(ns, "200 OK", "text/html; charset=utf-8", _htmlBytes);
                        }
                    }
                }
                catch { }
            }
        }

        private static void WriteResponse(NetworkStream ns, string status, string contentType, byte[] body)
        {
            string hdr =
                "HTTP/1.1 " + status + "\r\n" +
                "Content-Type: " + contentType + "\r\n" +
                "Content-Length: " + body.Length + "\r\n" +
                "Cache-Control: no-store\r\n" +
                "Connection: close\r\n\r\n";
            byte[] hdrBytes = Encoding.ASCII.GetBytes(hdr);
            ns.Write(hdrBytes, 0, hdrBytes.Length);
            if (body.Length > 0)
                ns.Write(body, 0, body.Length);
            ns.Flush();
        }
    }
}
"""


def build_standalone_html(icon_data_uri: str) -> str:
    """Create the 100% offline standalone HTML workstation with 4-theme switcher & desktop lifecycle hooks."""
    with open(os.path.join(BUILD_DIR, "template_studio.html"), "r", encoding="utf-8") as f:
        tpl = f.read()
    with open(os.path.join(BUILD_DIR, "packed_payload.b64"), "r", encoding="ascii") as f:
        b64 = f.read().strip()

    assert "__SID_BUNDLE_GZIP_B64__" in tpl
    html = tpl.replace("__SID_BUNDLE_GZIP_B64__", b64)

    # Replace CDN Tailwind tag with embedded favicon + offline CSS (keep optional async CDN unnecessary!)
    old_head_script = '<script src="https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js"></script>'
    assert old_head_script in html
    new_head = (
        f'<link rel="icon" type="image/png" href="{icon_data_uri}" />\n'
        + STANDALONE_CSS.strip("\n")
    )
    html = html.replace(old_head_script, new_head, 1)

    # Add Theme Switcher button in top header bar right beside the Deck / Ocarina tab switcher
    target_tabs = """      <div class="flex items-center gap-2">
        <button id="tabDeckBtn" """
    replacement_tabs = """      <div class="flex flex-wrap items-center gap-2">
        <button id="themeCycleBtn" onclick="cycleDesktopTheme()" title="Switch Retro Hardware Color Theme" class="px-3 py-1.5 rounded-lg text-xs font-mono font-semibold bg-[var(--secondary)] text-[var(--secondary-foreground)] border border-[var(--border)] hover:border-[var(--primary)] transition">
          THEME: HYRULE DARK
        </button>
        <button id="tabDeckBtn" """
    assert target_tabs in html
    html = html.replace(target_tabs, replacement_tabs, 1)

    # Inject theme cycler + desktop loopback heartbeat/shutdown hooks before </script>
    desktop_js = """
    // =========================================================================
    // Standalone Desktop Theme Switcher & Native Exe Lifecycle Hooks
    // =========================================================================
    const DESKTOP_THEMES = [
      { id: "dark",  label: "HYRULE DARK",  lightClass: false },
      { id: "c64",   label: "CBM-64 BLUE",  lightClass: false },
      { id: "crt",   label: "CRT GREEN",    lightClass: false },
      { id: "light", label: "STUDIO LIGHT", lightClass: true  }
    ];
    let desktopThemeIdx = 0;

    function cycleDesktopTheme() {
      desktopThemeIdx = (desktopThemeIdx + 1) % DESKTOP_THEMES.length;
      const th = DESKTOP_THEMES[desktopThemeIdx];
      document.documentElement.setAttribute("data-theme", th.id);
      document.documentElement.classList.toggle("light", th.lightClass);
      const btn = document.getElementById("themeCycleBtn");
      if (btn) btn.textContent = "THEME: " + th.label;
      showToast("Switched workstation palette to " + th.label);
    }

    if (location.protocol === "http:") {
      setInterval(() => { fetch("/ping", { cache: "no-store" }).catch(() => {}); }, 4000);
      document.addEventListener("visibilitychange", () => {
        if (!document.hidden) fetch("/ping", { cache: "no-store" }).catch(() => {});
      });
      window.addEventListener("pagehide", () => {
        try { navigator.sendBeacon("/quit"); } catch (e) {}
      });
    }
  </script>"""
    assert "  </script>" in html
    # Replace only the final </script>
    last_idx = html.rfind("  </script>")
    html = html[:last_idx] + desktop_js + html[last_idx + len("  </script>"):]
    return html


def main():
    ico_path = os.path.join(BUILD_DIR, "sid_of_time.ico")
    icon_uri = build_ico_file(ico_path)
    print(f"Generated multi-resolution C64+Triforce icon: {ico_path} ({os.path.getsize(ico_path)/1024:.1f} KB)")

    standalone_html = build_standalone_html(icon_uri)
    standalone_html_path = os.path.join(ROOT, "oot_c64_sid_studio.html")
    with open(standalone_html_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(standalone_html)
    print(f"Wrote offline standalone HTML: {standalone_html_path} ({len(standalone_html)/1024:.1f} KB)")

    gz_html_path = os.path.join(BUILD_DIR, "app.html.gz")
    with gzip.open(gz_html_path, "wb", compresslevel=9) as gf:
        gf.write(standalone_html.encode("utf-8"))
    print(f"Compressed embedded app resource: {gz_html_path} ({os.path.getsize(gz_html_path)/1024:.1f} KB)")

    cs_path = os.path.join(BUILD_DIR, "SidOfTimeLauncher.cs")
    with open(cs_path, "w", encoding="utf-8", newline="\n") as cf:
        cf.write(CSHARP_LAUNCHER.strip() + "\n")

    exe_path = os.path.join(ROOT, "SID_of_Time_C64_OST.exe")
    cmd = [
        CSC_EXE,
        "/nologo",
        "/target:winexe",
        "/optimize+",
        f"/out:{exe_path}",
        f"/win32icon:{ico_path}",
        f"/resource:{gz_html_path},app.html.gz",
        f"/resource:{ico_path},app.ico",
        cs_path,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"csc.exe compilation failed:\nSTDOUT: {res.stdout}\nSTDERR: {res.stderr}")

    print(f"Compiled standalone Windows executable: {exe_path} ({os.path.getsize(exe_path)/1024:.1f} KB)")


if __name__ == "__main__":
    main()
