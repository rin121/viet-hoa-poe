using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Interop;

namespace PoE2VietHoa.Services;

/// <summary>RegisterHotKey tr�n HWND WPF   b�o qua <see cref="HotkeyPressed"/>.</summary>
internal sealed class GlobalHotkey : IDisposable
{
    private const int WmHotkey = 0x0312;

    private readonly IntPtr _hwnd;
    private readonly HwndSource _source;
    private readonly int _id;
    private bool _registered;

    public event Action? HotkeyPressed;

    public GlobalHotkey(WindowInteropHelper window, int hotkeyId)
    {
        _hwnd = window.EnsureHandle();
        _id = hotkeyId;
        _source = HwndSource.FromHwnd(_hwnd) ?? throw new InvalidOperationException("Khong lay duoc HwndSource.");
        _source.AddHook(WndProc);
    }

    public bool TryRegister(uint modifiers, uint virtualKey)
    {
        Unregister();
        _registered = RegisterHotKey(_hwnd, _id, modifiers, virtualKey);
        return _registered;
    }

    public void Unregister()
    {
        if (!_registered)
            return;

        UnregisterHotKey(_hwnd, _id);
        _registered = false;
    }

    private IntPtr WndProc(IntPtr hwnd, int msg, IntPtr wParam, IntPtr lParam, ref bool handled)
    {
        if (msg == WmHotkey && wParam.ToInt32() == _id)
        {
            HotkeyPressed?.Invoke();
            handled = true;
        }

        return IntPtr.Zero;
    }

    public void Dispose()
    {
        Unregister();
        _source.RemoveHook(WndProc);
    }

    [DllImport("user32.dll", SetLastError = true)]
    private static extern bool RegisterHotKey(IntPtr hWnd, int id, uint fsModifiers, uint vk);

    [DllImport("user32.dll", SetLastError = true)]
    private static extern bool UnregisterHotKey(IntPtr hWnd, int id);
}