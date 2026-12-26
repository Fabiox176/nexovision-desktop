// Windows x64 / .NET Framework 4.8. Bootstrap only the pinned dependency set.
using System;
using System.Diagnostics;
using System.Drawing;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Reflection;
using System.Security.Cryptography;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;

[assembly: AssemblyTitle("NexoVision Desktop")]
[assembly: AssemblyProduct("NexoVision Desktop")]
[assembly: AssemblyCopyright("Copyright (c) 2026 Fabio Romero")]
[assembly: AssemblyVersion("1.1.0.0")]
[assembly: AssemblyInformationalVersion("1.1.0")]

internal static class Launcher {
    const string Title = "NexoVision Desktop 1.1.0";
    static readonly string Root = AppDomain.CurrentDomain.BaseDirectory;
    static readonly string App = Path.Combine(Root, "app");
    static readonly string Deps = Path.Combine(Root, "deps");
    static readonly bool Spanish = CultureInfo.CurrentUICulture.TwoLetterISOLanguageName == "es";
    static string T(string es, string en) { return Spanish ? es : en; }
    static string Quote(string path) { return "\"" + path + "\""; }

    static void Download(Uri address, string dest) {
        for (int attempt = 1; ; attempt++) {
            try {
                var req = (HttpWebRequest)WebRequest.Create(address);
                req.UserAgent = "NexoVision/1.1.0";
                req.Timeout = 60000;
                req.ReadWriteTimeout = 60000;
                using (var response = req.GetResponse()) {
                    if (response.ResponseUri.Scheme != Uri.UriSchemeHttps)
                        throw new InvalidDataException("HTTPS");
                    using (var input = response.GetResponseStream())
                    using (var output = File.Create(dest)) {
                        var buffer = new byte[65536];
                        int count;
                        while ((count = input.Read(buffer, 0, buffer.Length)) > 0) {
                            if (output.Length + count > 160 * 1024 * 1024)
                                throw new InvalidDataException("Size limit");
                            output.Write(buffer, 0, count);
                        }
                    }
                }
                return;
            } catch (WebException) {
                if (attempt >= 3) throw;
                Thread.Sleep(1000 * attempt);
            }
        }
    }

    static void Prepare(bool offline, Action<int,string> status) {
        var work = Path.Combine(Root, ".prepare-" + Guid.NewGuid().ToString("N"));
        string cache = Path.Combine(work, "in");
        string ready = Path.Combine(work, "ready");
        string python = Path.Combine(work, "host");
        string step = T("Carpeta de trabajo", "Working folder");
        try {
            Directory.CreateDirectory(cache);
            ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;
            using (var input = new StreamReader(Assembly.GetExecutingAssembly()
                                              .GetManifestResourceStream("archives"))) {
                string row;
                int index = 0;
                while ((row = input.ReadLine()) != null) {
                    var fields = row.Split(new char[]{' '}, StringSplitOptions.RemoveEmptyEntries);
                    var url = new Uri(fields[1]);
                    if (url.Scheme != "https") throw new InvalidDataException("HTTPS");
                    step = Path.GetFileName(url.LocalPath);
                    string local = Path.Combine(Root, "downloads", step);
                    string dest = Path.Combine(cache, step);
                    status(index++, step);
                    if (File.Exists(local)) File.Copy(local, dest);
                    else if (offline) throw new FileNotFoundException(step);
                    else Download(url, dest);
                    using (var hash = SHA256.Create())
                    using (var file = File.OpenRead(dest)) {
                        string actual = BitConverter.ToString(hash.ComputeHash(file)).Replace("-", "");
                        if (!actual.Equals(fields[0], StringComparison.OrdinalIgnoreCase))
                            throw new InvalidDataException(T("SHA-256 incorrecto. Descartá el archivo y volvé a descargarlo.", "SHA-256 mismatch. Discard the file and download it again."));
                    }
                }
                if (index != 33) throw new InvalidDataException("Manifest");
            }
            step = T("Preparando motor de video", "Preparing video engine");
            status(33, step);
            ZipFile.ExtractToDirectory(Path.Combine(cache, "python-3.12.10-embed-amd64.zip"), python);
            var cmd = new ProcessStartInfo(Path.Combine(python,"python.exe"),
                "-B " + Quote(Path.Combine(App,"package_portable.py")) + " " +
                Quote(cache) + " " + Quote(ready) + " --assemble");
            cmd.UseShellExecute = false;
            cmd.CreateNoWindow = true;
            cmd.WorkingDirectory = python;
            using (var proc = Process.Start(cmd)) {
                proc.WaitForExit();
                if (proc.ExitCode != 0) throw new InvalidDataException("Assembly");
            }
            Directory.Move(ready, Deps);
        } catch (Exception e) {
            string reason = e is InvalidDataException ? e.Message : e.GetType().Name;
            throw new IOException(step + " (" + reason + ")", e);
        } finally {
            try { if (Directory.Exists(work)) Directory.Delete(work, true); }
            catch (IOException) {}
            catch (UnauthorizedAccessException) {}
        }
    }

    static void ProgressWindow() {
        using (var dialog = new Form()) {
            dialog.Text = Title;
            dialog.ClientSize = new Size(540, 144);
            dialog.StartPosition = FormStartPosition.CenterScreen;
            dialog.FormBorderStyle = FormBorderStyle.FixedDialog;
            dialog.ControlBox = false;
            dialog.BackColor = Color.FromArgb(16,24,35);
            var heading = new Label { Left=22, Top=18, Width=500, Height=32,
                Font=new Font("Segoe UI",13,FontStyle.Bold), ForeColor=Color.FromArgb(89,223,198),
                Text=T("Preparando NexoVision", "Preparing NexoVision") };
            var detail = new Label { Left=23, Top=60, Width=500, Height=31, ForeColor=Color.White,
                                     AutoEllipsis=true };
            var bar = new ProgressBar { Left=24, Top=99, Width=490, Maximum=34, Height=12 };
            dialog.Controls.AddRange(new Control[]{heading,detail,bar});
            Exception failure = null;
            dialog.Shown += async delegate {
                try {
                    await Task.Run(() => Prepare(false, (i,s) => dialog.Invoke(new Action(() => {
                        bar.Value = i;
                        detail.Text = (i+1) + " / 34    " + s;
                    }))));
                } catch (Exception e) { failure = e; }
                dialog.Close();
            };
            dialog.ShowDialog();
            if (failure != null) throw failure;
        }
    }

    [STAThread]
    static int Main(string[] args) {
        bool offline = args.Length == 1 && args[0] == "--prepare-offline";
        bool batch = offline || (args.Length == 1 && args[0] == "--prepare");
        try {
            if (!File.Exists(Path.Combine(App,"main.py"))) throw new IOException("app/main.py");
            using (var mutex = new Mutex(false, @"Local\NexoVision.Prepare.1.1.0")) {
                try {
                    if (!mutex.WaitOne(0)) throw new IOException(T("Preparación en curso", "Setup in progress"));
                } catch (AbandonedMutexException) {}
                try {
                    if (!Directory.Exists(Deps)) {
                        if (batch) Prepare(offline, (i,s) => {});
                        else {
                            Application.EnableVisualStyles();
                            var text = T("Primer inicio. Se necesitan 33 componentes de Python, PyPI, VideoLAN y GitHub (291 MiB). Se usarán los archivos de la carpeta downloads si están disponibles. Se verificará cada archivo antes de usarlo.\n\n¿Preparar ahora y descargar lo que falte?",
                                "First start requires 33 components from Python, PyPI, VideoLAN and GitHub (291 MiB). Local files in downloads take priority. Each file will be verified.\n\nPrepare now and download missing files?");
                            if (MessageBox.Show(text, Title, MessageBoxButtons.YesNo,
                                MessageBoxIcon.Information) != DialogResult.Yes) return 1;
                            ProgressWindow();
                        }
                    }
                } finally { mutex.ReleaseMutex(); }
            }
            string exe = Path.Combine(Deps,"runtime","pythonw.exe");
            foreach (string f in new string[]{exe,Path.Combine(Deps,"engine","libvlc.dll"),
                    Path.Combine(Deps,"runtime","PySide6","QtWidgets.pyd")})
                if (!File.Exists(f)) throw new IOException(T("Instalación incompleta", "Incomplete installation"));
            if (!batch) Process.Start(new ProcessStartInfo(exe, "-B " + Quote(Path.Combine(App,"main.py"))) {
                UseShellExecute = false, WorkingDirectory = Root });
            return 0;
        } catch (Exception e) {
            if (!batch) MessageBox.Show(T("No se pudo iniciar el visor. Revisá la conexión, el espacio disponible y los archivos locales. Si continúa, volvé a extraer el paquete en una carpeta nueva.",
                "Could not start. Check connectivity, disk space and local files. If this persists, extract into a fresh folder.") +
                "\n\n" + e.Message, Title, MessageBoxButtons.OK, MessageBoxIcon.Error);
            else Console.Error.WriteLine(e.ToString());
            return 2;
        }
    }
}
