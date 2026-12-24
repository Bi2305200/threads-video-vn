using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Drawing;
using System.Windows.Forms;
using System.Runtime.InteropServices;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

[assembly: AssemblyTitle("Lướt Studio")]
[assembly: AssemblyProduct("Lướt Studio")]
[assembly: AssemblyVersion("2.0.0.0")]

static class Program {
    static readonly Assembly app = Assembly.GetExecutingAssembly();
    internal static readonly string home = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"LuotStudio");
    internal static readonly string appDir = Path.Combine(home,"app",app.ManifestModule.ModuleVersionId.ToString("N").Substring(0,12));
    internal static readonly string data = Path.Combine(home,"data");
    internal static string work, python;
    internal static bool fresh,diagnostic;
    [DllImport("user32.dll")] static extern bool SetProcessDPIAware();

    internal static void Log(string value){
        try {File.AppendAllText(Path.Combine(home,"startup.log"),DateTime.Now+" "+value+Environment.NewLine);}catch{}
    }
    static void Unpack(string file,string destination,string prefix) {
        using(Stream s=app.GetManifestResourceStream(file))
        using(ZipArchive zip = new ZipArchive(s,ZipArchiveMode.Read)){
            foreach(ZipArchiveEntry e in zip.Entries){
                if(!e.FullName.StartsWith(prefix,StringComparison.OrdinalIgnoreCase)||e.Name.Length==0)continue;
                string p=Path.GetFullPath(Path.Combine(destination,e.FullName.Substring(prefix.Length)));
                if(!p.StartsWith(destination+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase))throw new IOException("Bad package entry.");
                Directory.CreateDirectory(Path.GetDirectoryName(p));
                if(file=="python.zip" && File.Exists(p)&&new FileInfo(p).Length==e.Length)continue;
                using(Stream input=e.Open())using(FileStream f=File.Create(p))input.CopyTo(f);
            }
        }
    }
    static void Setup(){
        Directory.CreateDirectory(home);
        Directory.CreateDirectory(appDir);
        Unpack("application.zip",appDir,"");
        AppDomain.CurrentDomain.AssemblyResolve+=(sender,args)=>{
            string name = new AssemblyName(args.Name).Name;
            if(name!="Microsoft.Web.WebView2.Core"&&name!="Microsoft.Web.WebView2.WinForms")return null;
            return Assembly.LoadFrom(Path.Combine(appDir,name+".dll"));
        };
        string codex=Environment.GetEnvironmentVariable("CODEX_HOME")??Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),".codex");
        string path=Path.Combine(codex,"skills","threads-video-vn","local-runtime.txt");
        work=Environment.GetEnvironmentVariable("TVV_HOME");
        if(String.IsNullOrWhiteSpace(work)&&File.Exists(path))work=File.ReadAllText(path).Trim();
        if(!String.IsNullOrWhiteSpace(work)&&Directory.Exists(work)){
            python=Path.Combine(work,".venv","Scripts","python.exe");
            if(File.Exists(python)&&File.Exists(Path.Combine(work,".venv","Lib","site-packages","vieneu","__init__.py")))return;
        }
        fresh=true;
        work=data;
        Directory.CreateDirectory(data);
        string runtime=Path.Combine(home,"python-3.12.10");
        if(!File.Exists(Path.Combine(runtime,".complete"))){
            Unpack("python.zip",runtime,"tools/");
            File.WriteAllText(Path.Combine(runtime,".complete"),"3.12.10");
        }
        python=Path.Combine(runtime,"python.exe");
    }
    [STAThread]
    static void Main(string[] args){
        diagnostic=Array.IndexOf(args,"--check")>=0;
        using(Mutex one=new Mutex(false,@"Local\LuotStudio.App.2")){
            if(!one.WaitOne(0))return;
            try {
                SetProcessDPIAware();
                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                Setup();
                Run();
            }catch(Exception ex){
                Log(ex.ToString());
                if(!diagnostic)MessageBox.Show("Chưa mở được ứng dụng. Kiểm tra Microsoft Edge WebView2 Runtime và dung lượng ổ đĩa.\n"+ex.Message,"Lướt Studio");
                Environment.ExitCode=1;
            }finally{one.ReleaseMutex();}
        }
    }
    [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
    static void Run(){Application.Run(new Studio());}
}

class Studio:Form{
    WebView2 browser=new WebView2();
    Process worker;
    bool closing,busy;
    public Studio(){
        Text="Lướt Studio";
        Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        BackColor=Color.FromArgb(247,247,244);
        MinimumSize=new Size(830,615);
        StartPosition=FormStartPosition.CenterScreen;
        Rectangle area=Screen.PrimaryScreen.WorkingArea;
        Size=new Size(Math.Min(1392,area.Width-20),Math.Min(910,area.Height-20));
        if(Program.diagnostic){ShowInTaskbar=false;StartPosition=FormStartPosition.Manual;Location=new Point(-5000,-5000);Size=new Size(1350,880);}
        Controls.Add(browser);
        browser.Dock=DockStyle.Fill;
        Load+=async(s,e)=>await Init();
        FormClosing+=CloseApp;
    }
    async Task Init(){
        try {
            CoreWebView2Environment.SetLoaderDllFolderPath(Program.appDir);
            var env=await CoreWebView2Environment.CreateAsync(null,Path.Combine(Program.home,"WebView"));
            await browser.EnsureCoreWebView2Async(env);
            var w=browser.CoreWebView2;
            w.Settings.AreDevToolsEnabled=false;
            w.Settings.AreDefaultContextMenusEnabled=false;
            w.Settings.IsStatusBarEnabled=false;
            w.Settings.AreHostObjectsAllowed=false;
            bool opening=true;
            w.NavigationStarting+=(s,e)=>{
                if(!opening || !(e.Uri=="about:blank" || e.Uri.StartsWith("data:text/html")))e.Cancel=true;
                opening=false;
            };
            w.NewWindowRequested+=(s,e)=>e.Handled=true;
            w.WebMessageReceived+=(s,e)=>{
                if(e.Source!="about:blank")return;
                string msg=e.WebMessageAsJson;
                if(msg.Length>40000)return;
                if(msg=="\"start\""){if(worker==null)StartBackend();return;}
                if(msg=="\"busy\""){busy=true;return;}
                if(msg=="\"idle\""){busy=false;return;}
                if(msg=="\"choose\""){
                    using(var f=new FolderBrowserDialog()){
                       f.Description="Chọn thư mục lưu clip và ảnh bìa";
                       if(f.ShowDialog()==DialogResult.OK&&worker!=null&&!busy){
                           string encoded=Convert.ToBase64String(Encoding.UTF8.GetBytes(f.SelectedPath));
                           Post("{\"cmd\":\"folder\",\"value\":\""+encoded+"\"}");
                       }
                    }
                    return;
                }
                Post(msg);
            };
            w.NavigateToString(File.ReadAllText(Path.Combine(Program.appDir,"desktop","studio.html")));
            if(Program.diagnostic)await Diagnose();
        }catch(Exception ex){
            Program.Log(ex.ToString());
            Environment.ExitCode=1;
            if(!Program.diagnostic)MessageBox.Show("Cần Microsoft Edge WebView2 Runtime để mở cửa sổ.\n"+ex.Message,Text);
            Close();
        }
    }
    void Post(string message){
        if(worker!=null&&!worker.HasExited)worker.StandardInput.WriteLine(Convert.ToBase64String(Encoding.UTF8.GetBytes(message)));
    }
    async Task Diagnose(){
        for(int i=0;i<70;i++){
            await Task.Delay(200);
            string r=await browser.CoreWebView2.ExecuteScriptAsync("document.body.dataset.state || ''");
            if(r=="\"ready\""||r=="\"error\""){
                await Task.Delay(800);
                using(var ms=File.Create(Path.Combine(Program.home,"check.png")))
                    await browser.CoreWebView2.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,ms);
                File.WriteAllText(Path.Combine(Program.home,"check.txt"),r);
                Environment.ExitCode=(r=="\"ready\""?0:2);
                Close();return;
            }
        }
        Environment.ExitCode=3;Close();
    }
    void OnUI(Action task){
        if(!closing&&IsHandleCreated)try{BeginInvoke(task);}catch(InvalidOperationException){}
    }
    void StartBackend(){
        var info=new ProcessStartInfo(Program.python,"-X utf8 -u desktop\\worker.py");
        info.WorkingDirectory=Program.appDir;
        info.UseShellExecute=false;
        info.CreateNoWindow=true;
        info.RedirectStandardInput=true;info.RedirectStandardOutput=true;info.RedirectStandardError=true;
        info.StandardOutputEncoding=Encoding.UTF8;
        info.StandardErrorEncoding=Encoding.UTF8;
        string videos=Environment.GetFolderPath(Environment.SpecialFolder.MyVideos);
        if(String.IsNullOrWhiteSpace(videos))videos=Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments);
        var v=info.EnvironmentVariables;
        v.Remove("PYTHONHOME");v.Remove("PYTHONPATH");
        v["PYTHONNOUSERSITE"]="1";v["PYTHONDONTWRITEBYTECODE"]="1";
        v["TVV_WORK"]=Program.work;
        v["TVV_OUTPUT"]=Path.Combine(videos,"Luot Studio");
        v["TVV_FRESH"]=Program.fresh?"1":"0";
        v["TVV_THREE_DIR"]=Path.Combine(Program.appDir,"three");
        v["HF_HOME"]=Path.Combine(Program.work,"models");
        v["HF_HUB_DISABLE_TELEMETRY"]="1";
        v["HF_HUB_DISABLE_XET"]="1";v["HF_HUB_DOWNLOAD_TIMEOUT"]="100";
        v["OMP_NUM_THREADS"]="5";v["NUMBA_CACHE_DIR"]=Path.Combine(Program.work,"numba");
        worker=new Process{StartInfo=info,EnableRaisingEvents=true};
        worker.OutputDataReceived+=(s,e)=>{
            if(e.Data==null||!e.Data.StartsWith("TVV{"))return;
            OnUI(()=>{if(!closing)browser.CoreWebView2.PostWebMessageAsJson(e.Data.Substring(3));});
        };
        worker.ErrorDataReceived+=(s,e)=>{if(!String.IsNullOrWhiteSpace(e.Data))Program.Log(e.Data);};
        worker.Exited+=(s,e)=>OnUI(()=>{if(!closing)browser.CoreWebView2.PostWebMessageAsJson("{\"type\":\"exit\"}");});
        worker.Start();worker.BeginOutputReadLine();worker.BeginErrorReadLine();
    }
    void CloseApp(object sender,FormClosingEventArgs e){
        if(busy&&!Program.diagnostic&&MessageBox.Show("Clip đang dựng. Đóng ứng dụng sẽ dừng lần xuất này. Bạn muốn đóng không?",Text,MessageBoxButtons.YesNo)!=DialogResult.Yes){e.Cancel=true;return;}
        closing=true;
        try{if(worker!=null&&!worker.HasExited){
            worker.StandardInput.Close();
            if(!worker.WaitForExit(1200)){
                var stop=new ProcessStartInfo(Path.Combine(Environment.SystemDirectory,"taskkill.exe"),"/T /F /PID "+worker.Id){UseShellExecute=false,CreateNoWindow=true};
                using(var child=Process.Start(stop))child.WaitForExit(3000);
            }
        }}catch(Exception ex){Program.Log(ex.Message);}
        browser.Dispose();
    }
}
