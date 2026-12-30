using System.Runtime.InteropServices;

namespace PoE2VietHoa.Services;

internal static class NativeMethods
{
    public const int VkControl = 0x11;

    [DllImport("user32.dll")]
    public static extern short GetAsyncKeyState(int vKey);

    [DllImport("user32.dll")]
    public static extern IntPtr GetForegroundWindow();

    [DllImport("user32.dll")]
    public static extern bool GetWindowRect(IntPtr hWnd, out Rect rect);

    [DllImport("user32.dll")]
    public static extern bool GetClientRect(IntPtr hWnd, out Rect rect);

    [DllImport("user32.dll")]
    public static extern bool ClientToScreen(IntPtr hWnd, ref Point lpPoint);

    [DllImport("user32.dll")]
    public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint processId);

    [DllImport("user32.dll")]
    public static extern bool GetCursorPos(out Point pt);

    public static readonly IntPtr HwndTopmost = new(-1);

    public const uint SwpNosize = 0x0001;
    public const uint SwpNomove = 0x0002;
    public const uint SwpNoactivate = 0x0010;
    public const uint SwpShowwindow = 0x0040;

    [DllImport("user32.dll", SetLastError = true)]
    public static extern bool SetWindowPos(
        IntPtr hWnd, IntPtr hWndInsertAfter, int x, int y, int cx, int cy, uint uFlags);

    [StructLayout(LayoutKind.Sequential)]
    public struct Point
    {
        public int X;
        public int Y;
    }

    [StructLayout(LayoutKind.Sequential)]
    public struct Rect
    {
        public int Left;
        public int Top;
        public int Right;
        public int Bottom;

        public int Width => Right - Left;
        public int Height => Bottom - Top;
    }

    public static bool IsKeyDown(int virtualKey) =>
        (GetAsyncKeyState(virtualKey) & 0x8000) != 0;

    /// <summary>PoE thường focus HWND con, không phải MainWindowHandle.</summary>
    public static bool IsForegroundProcess(uint expectedPid)
    {
        var fg = GetForegroundWindow();
        if (fg == IntPtr.Zero)
            return false;

        GetWindowThreadProcessId(fg, out var pid);
        if (expectedPid != 0 && pid == expectedPid)
            return true;

        try
        {
            var name = System.Diagnostics.Process.GetProcessById((int)pid).ProcessName;
            return name.Equals("PathOfExile", StringComparison.OrdinalIgnoreCase)
                   || name.Equals("PathOfExile_x64", StringComparison.OrdinalIgnoreCase);
        }
        catch
        {
            return false;
        }
    }

    private const uint InputKeyboard = 1;
    private const uint KeyeventfKeyup = 0x0002;
    private const uint KeyeventfScancode = 0x0008;
    [DllImport("user32.dll")]
    private static extern uint MapVirtualKey(uint uCode, uint uMapType);

    [DllImport("user32.dll")]
    private static extern bool AttachThreadInput(uint idAttach, uint idAttachTo, bool fAttach);

    [DllImport("kernel32.dll")]
    private static extern uint GetCurrentThreadId();

    [DllImport("user32.dll", SetLastError = true)]
    private static extern uint SendInput(uint nInputs, INPUT[] pInputs, int cbSize);

    [StructLayout(LayoutKind.Sequential)]
    private struct INPUT
    {
        public uint type;
        public InputUnion U;
    }

    [StructLayout(LayoutKind.Explicit)]
    private struct InputUnion
    {
        [FieldOffset(0)] public MOUSEINPUT mi;
        [FieldOffset(0)] public KEYBDINPUT ki;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct MOUSEINPUT
    {
        public int dx;
        public int dy;
        public uint mouseData;
        public uint dwFlags;
        public uint time;
        public IntPtr dwExtraInfo;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct KEYBDINPUT
    {
        public ushort wVk;
        public ushort wScan;
        public uint dwFlags;
        public uint time;
        public IntPtr dwExtraInfo;
    }

    /// <summary>Phím số 1–5 (ô bình PoE) qua SendInput khi process game đang focus.</summary>
    public static bool TryTapDigitKey(uint gamePid, int digit)
    {
        if (digit is < 1 or > 5)
            return false;

        if (!IsForegroundProcess(gamePid))
            return false;

        var fg = GetForegroundWindow();
        var vk = (ushort)(0x30 + digit);
        var scan = (ushort)MapVirtualKey(vk, 0);

        var fgThread = GetWindowThreadProcessId(fg, out _);
        var ourThread = GetCurrentThreadId();
        var attached = fgThread != ourThread && AttachThreadInput(ourThread, fgThread, true);

        try
        {
            var down = new INPUT
            {
                type = InputKeyboard,
                U = new InputUnion
                {
                    ki = new KEYBDINPUT { wVk = vk, wScan = scan, dwFlags = 0 }
                }
            };
            var up = new INPUT
            {
                type = InputKeyboard,
                U = new InputUnion
                {
                    ki = new KEYBDINPUT { wVk = vk, wScan = scan, dwFlags = KeyeventfKeyup }
                }
            };

            if (SendInput(1, [down], Marshal.SizeOf<INPUT>()) == 1)
            {
                Thread.Sleep(35);
                if (SendInput(1, [up], Marshal.SizeOf<INPUT>()) == 1)
                    return true;
            }

            var downSc = new INPUT
            {
                type = InputKeyboard,
                U = new InputUnion
                {
                    ki = new KEYBDINPUT { wVk = 0, wScan = scan, dwFlags = KeyeventfScancode }
                }
            };
            var upSc = new INPUT
            {
                type = InputKeyboard,
                U = new InputUnion
                {
                    ki = new KEYBDINPUT
                    {
                        wVk = 0,
                        wScan = scan,
                        dwFlags = KeyeventfKeyup | KeyeventfScancode
                    }
                }
            };

            return SendInput(2, [downSc, upSc], Marshal.SizeOf<INPUT>()) == 2;
        }
        finally
        {
            if (attached)
                AttachThreadInput(ourThread, fgThread, false);
        }
    }
}