using System;
using System.Diagnostics;
using System.IO;
using System.Text;
using System.Windows.Forms;

// Tiny launcher: starts the bundled Python GUI without a console window.
// Dragging an audio file onto DrumScoreAI.exe opens the GUI with it preloaded.
static class Program
{
    [STAThread]
    static void Main(string[] args)
    {
        string dir = AppDomain.CurrentDomain.BaseDirectory;
        string py = Path.Combine(dir, @".venv\Scripts\pythonw.exe");
        string script = Path.Combine(dir, "gui.py");

        if (!File.Exists(py) || !File.Exists(script))
        {
            MessageBox.Show(
                "找不到运行环境。\n\n请把 DrumScoreAI.exe 放在 DrumScoreAI 文件夹里（和 .venv、gui.py 同目录）再运行。",
                "DrumScoreAI", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return;
        }

        var sb = new StringBuilder();
        sb.Append('"').Append(script).Append('"');
        foreach (string a in args)
        {
            sb.Append(' ').Append('"').Append(a).Append('"');
        }

        try
        {
            var psi = new ProcessStartInfo(py, sb.ToString());
            psi.WorkingDirectory = dir;
            psi.UseShellExecute = false;
            Process.Start(psi);
        }
        catch (Exception ex)
        {
            MessageBox.Show("启动失败：" + ex.Message, "DrumScoreAI",
                MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }
}
