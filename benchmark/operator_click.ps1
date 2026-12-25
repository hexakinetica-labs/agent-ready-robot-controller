# The cell's technician clicks an operator-only control of HexaStudio for the bench (run_task.py --backend udp:
# HAL RUNTIME > ENABLE ALL and its CLOSE, which the agent link keeps read only). Finds the button by name with UI
# Automation and posts WM_LBUTTONDOWN/UP to the HexaStudio window that holds it; the user's cursor does not move.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File operator_click.ps1 -AppPid <pid> -Name "ENABLE ALL" [-NotMainWindow]
param([int]$AppPid, [string]$Name, [switch]$NotMainWindow, [string]$ObjectName = '')
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class OperatorClick {
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X; public int Y; }
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    delegate bool EnumProc(IntPtr hwnd, IntPtr lParam);
    [DllImport("user32.dll")] static extern bool EnumWindows(EnumProc callback, IntPtr lParam);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr hwnd);
    [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr hwnd, out RECT rect);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr hwnd, out uint pid);
    [DllImport("user32.dll")] static extern bool ScreenToClient(IntPtr hwnd, ref POINT point);
    [DllImport("user32.dll")] static extern bool PostMessage(IntPtr hwnd, uint msg, IntPtr wParam, IntPtr lParam);

    public static IntPtr TopWindowAt(uint pid, int x, int y) {
        IntPtr found = IntPtr.Zero;
        EnumWindows((hwnd, l) => {
            uint owner;
            GetWindowThreadProcessId(hwnd, out owner);
            RECT r;
            if (owner == pid && IsWindowVisible(hwnd) && GetWindowRect(hwnd, out r)
                && x >= r.Left && x < r.Right && y >= r.Top && y < r.Bottom) {
                found = hwnd;
                return false;
            }
            return true;
        }, IntPtr.Zero);
        return found;
    }

    public static void PostClick(IntPtr hwnd, int screenX, int screenY) {
        var p = new POINT(); p.X = screenX; p.Y = screenY;
        ScreenToClient(hwnd, ref p);
        IntPtr lParam = (IntPtr)((p.Y << 16) | (p.X & 0xFFFF));
        PostMessage(hwnd, 0x0200, IntPtr.Zero, lParam);            // WM_MOUSEMOVE
        PostMessage(hwnd, 0x0201, (IntPtr)0x0001, lParam);         // WM_LBUTTONDOWN, MK_LBUTTON
        System.Threading.Thread.Sleep(60);
        PostMessage(hwnd, 0x0202, IntPtr.Zero, lParam);            // WM_LBUTTONUP
    }
}
"@

$ae = [System.Windows.Automation.AutomationElement]
$mainHandle = (Get-Process -Id $AppPid).MainWindowHandle
$condition = New-Object System.Windows.Automation.AndCondition(
    (New-Object System.Windows.Automation.PropertyCondition($ae::ProcessIdProperty, $AppPid)),
    (New-Object System.Windows.Automation.PropertyCondition($ae::ControlTypeProperty,
        [System.Windows.Automation.ControlType]::Button)),
    (New-Object System.Windows.Automation.PropertyCondition($ae::NameProperty, $Name)))
foreach ($button in $ae::RootElement.FindAll([System.Windows.Automation.TreeScope]::Descendants, $condition)) {
    # Qt exposes the widget's objectName (with its parents') as the UIA AutomationId.
    if ($ObjectName -and -not $button.Current.AutomationId.Contains($ObjectName)) { continue }
    $rect = $button.Current.BoundingRectangle
    $x = [int]($rect.X + $rect.Width / 2)
    $y = [int]($rect.Y + $rect.Height / 2)
    $hwnd = [OperatorClick]::TopWindowAt([uint32]$AppPid, $x, $y)
    if ($hwnd -eq [IntPtr]::Zero) { continue }
    if ($NotMainWindow -and $hwnd -eq $mainHandle) { continue }
    [OperatorClick]::PostClick($hwnd, $x, $y)
    Write-Output "posted click on '$Name' at screen ($x,$y), window 0x$($hwnd.ToString('X'))"
    exit 0
}
Write-Output "ABORT: no visible button '$Name' found"
exit 4
