namespace PoE2VietHoa.Config;

public static class AppPaths
{
    /// <summary>
    /// Thư mục chứa PoE2VietHoa.exe (không dùng BaseDirectory — single-file giải nén vào %TEMP%\.net).
    /// </summary>
    public static string PackageDirectory
    {
        get
        {
            var processPath = Environment.ProcessPath;
            if (!string.IsNullOrWhiteSpace(processPath))
            {
                var dir = Path.GetDirectoryName(processPath);
                if (!string.IsNullOrEmpty(dir))
                    return Path.GetFullPath(dir);
            }

            return Path.GetFullPath(AppContext.BaseDirectory);
        }
    }
}