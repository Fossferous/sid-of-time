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
