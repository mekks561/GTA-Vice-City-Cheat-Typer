# -*- coding: utf-8 -*-
"""窗口与进程：前台信息、按键状态、游戏窗口探测、前台抢占、DPI 缩放。"""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import os
import time

from ..const import IS_WIN
from .bindings import kernel32, user32


def foreground_info() -> tuple[str, str]:
    """返回 (窗口标题, 进程文件名)"""
    try:
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return "", ""
        n = user32.GetWindowTextLengthW(hwnd)
        buf = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(hwnd, buf, n + 1)
        exe = ""
        pid = wt.DWORD(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value:
            h = kernel32.OpenProcess(0x1000, False, pid.value)  # QUERY_LIMITED_INFORMATION
            if h:
                try:
                    size = wt.DWORD(1024)
                    pbuf = ctypes.create_unicode_buffer(1024)
                    if kernel32.QueryFullProcessImageNameW(h, 0, pbuf, ctypes.byref(size)):
                        exe = os.path.basename(pbuf.value)
                finally:
                    kernel32.CloseHandle(h)
        return buf.value, exe
    except Exception:
        return "", ""


def is_key_down(vk: int) -> bool:
    return bool(user32.GetAsyncKeyState(vk) & 0x8000)


# --- 游戏窗口自动检测 --------------------------------------------------------
KNOWN_GAME_EXES = (
    "gta-vc.exe",
    "gta3-vc.exe",
    "gtavc.exe",
    "vicecity.exe",
    "playgtavc.exe",
    "gtavc-wing64-shipping.exe",
    "grand theft auto vice city.exe",
)


def find_game_window() -> tuple[int, str, str]:
    """枚举顶层窗口，按进程名/标题找 GTA VC；返回 (hwnd, title, exe)，找不到为 (0, '', '')"""
    result = [0, "", ""]
    my_pid = kernel32.GetCurrentProcessId()
    proc_cache: dict[int, str] = {}

    def _exe_of(hwnd) -> str:
        pid = wt.DWORD(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if not pid.value:
            return ""
        if pid.value in proc_cache:
            return proc_cache[pid.value]
        exe = ""
        h = kernel32.OpenProcess(0x1000, False, pid.value)
        if h:
            try:
                size = wt.DWORD(1024)
                pbuf = ctypes.create_unicode_buffer(1024)
                if kernel32.QueryFullProcessImageNameW(h, 0, pbuf, ctypes.byref(size)):
                    exe = os.path.basename(pbuf.value)
            finally:
                kernel32.CloseHandle(h)
        proc_cache[pid.value] = exe
        return exe

    def _enum(hwnd, _lparam):
        if result[0]:
            return False
        if not user32.IsWindowVisible(hwnd):
            return True
        n = user32.GetWindowTextLengthW(hwnd)
        if n <= 0:
            return True
        buf = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(hwnd, buf, n + 1)
        title = buf.value
        pid = wt.DWORD(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value == my_pid:
            return True  # 跳过自己（本工具窗口标题也含 "Vice City"）
        exe = _exe_of(hwnd)
        el, tl = exe.lower(), title.lower()
        if el in KNOWN_GAME_EXES or "vice city" in tl or "vicecity" in el:
            result[:] = [int(hwnd), title, exe]
            return False
        return True

    try:
        user32.EnumWindows(ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)(_enum), 0)
    except Exception:
        return 0, "", ""
    return tuple(result) if result[0] else (0, "", "")


def force_foreground(hwnd: int) -> bool:
    """仅供自检使用：把自己的窗口顶到前台（普通用户点击窗口时不需要）"""
    if not hwnd:
        return False
    fg = user32.GetForegroundWindow()
    fg_tid = user32.GetWindowThreadProcessId(fg, None) if fg else 0
    my_tid = kernel32.GetCurrentThreadId()
    if fg_tid:
        user32.AttachThreadInput(my_tid, fg_tid, True)
    try:
        user32.BringWindowToTop(hwnd)
        user32.SetForegroundWindow(hwnd)
    finally:
        if fg_tid:
            user32.AttachThreadInput(my_tid, fg_tid, False)
    time.sleep(0.12)
    return user32.GetForegroundWindow() == hwnd


def enable_dpi_awareness() -> None:
    """开启 DPI 感知。必须在 tk.Tk() 之前调用：先建窗口再声明，Tk 已按 96 DPI 初始化，
    系统会把整窗位图拉伸，字就糊了（125%/150% 缩放下最明显）。"""
    if not IS_WIN:
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # PROCESS_SYSTEM_DPI_AWARE
        return
    except Exception:
        pass
    try:
        user32.SetProcessDPIAware()  # Win7/8 回退
    except Exception:
        pass


def ui_scale(root) -> float:
    """界面缩放系数（96 DPI = 1.0）。VCCT_UI_SCALE 可强制指定，用于三档截图核对。"""
    forced = os.environ.get("VCCT_UI_SCALE", "").strip()
    if forced:
        try:
            return max(0.8, min(2.5, float(forced)))
        except ValueError:
            pass
    try:
        return max(1.0, min(2.0, root.winfo_fpixels("1i") / 96.0))
    except Exception:
        return 1.0
