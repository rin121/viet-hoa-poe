using System.Diagnostics;
using System.Windows;

namespace PoE2VietHoa.Services;

public static class SingleInstance
{
    public static bool BlockIfAnotherRunning()
    {
        var self = Environment.ProcessId;
        var others = Process.GetProcessesByName("PoE2VietHoa")
            .Where(p => p.Id != self)
            .ToArray();
        if (others.Length == 0)
            return false;

        var pids = string.Join(", ", others.Select(p => $"{p.Id}"));
        foreach (var p in others)
            p.Dispose();

        MessageBox.Show(
            "PoE2 Việt Hóa đang chạy nền (overlay).\n\n" +
            $"PID: {pids}\n\n" +
            "Task Manager → tab Chi tiết (Details) → tìm PoE2VietHoa.exe " +
            "(tab Ứng dụng thường không hiện).\n\n" +
            "Hoặc chạy PoE2-VietHoa\\Dong-Tat-PoE2.bat rồi mở shortcut lại.",
            "PoE2 Việt Hóa",
            MessageBoxButton.OK,
            MessageBoxImage.Information);
        return true;
    }
}