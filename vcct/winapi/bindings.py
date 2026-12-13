# -*- coding: utf-8 -*-
"""Win32 基础：ctypes 结构体、INPUT 联合体、常量与 API 原型（导入即生效）。"""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt

from ..const import IS_WIN

# ----------------------------------------------------------------------------
# Win32 基础
# ----------------------------------------------------------------------------
if IS_WIN:
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    try:
        imm32 = ctypes.WinDLL("imm32")
    except OSError:  # 极少数精简系统没有 imm32，降级为不处理输入法
        imm32 = None

ULONG_PTR = ctypes.c_size_t


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wt.WORD), ("wScan", wt.WORD), ("dwFlags", wt.DWORD), ("time", wt.DWORD), ("dwExtraInfo", ULONG_PTR)]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wt.LONG),
        ("dy", wt.LONG),
        ("mouseData", wt.DWORD),
        ("dwFlags", wt.DWORD),
        ("time", wt.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [("uMsg", wt.DWORD), ("wParamL", wt.WORD), ("wParamH", wt.WORD)]


class _INPUTUNION(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT), ("hi", HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [("type", wt.DWORD), ("u", _INPUTUNION)]


INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008

WM_HOTKEY = 0x0312
WM_QUIT = 0x0012
WM_APP = 0x8000
WM_APP_RELOAD = WM_APP + 1

MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_WIN, MOD_NOREPEAT = 0x0001, 0x0002, 0x0004, 0x0008, 0x4000

ERROR_HOTKEY_ALREADY_REGISTERED = 1409
ERROR_ACCESS_DENIED = 5

WS_EX_TOPMOST = 0x00000008
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000
GWL_EXSTYLE = -20
GA_ROOT = 2

if IS_WIN:
    user32.SendInput.argtypes = (wt.UINT, ctypes.POINTER(INPUT), ctypes.c_int)
    user32.SendInput.restype = wt.UINT
    user32.MapVirtualKeyW.argtypes = (wt.UINT, wt.UINT)
    user32.MapVirtualKeyW.restype = wt.UINT
    user32.GetAsyncKeyState.argtypes = (ctypes.c_int,)
    user32.GetAsyncKeyState.restype = ctypes.c_short
    user32.GetForegroundWindow.restype = wt.HWND
    user32.GetWindowTextLengthW.argtypes = (wt.HWND,)
    user32.GetWindowTextLengthW.restype = ctypes.c_int
    user32.GetWindowTextW.argtypes = (wt.HWND, wt.LPWSTR, ctypes.c_int)
    user32.GetWindowTextW.restype = ctypes.c_int
    user32.GetWindowThreadProcessId.argtypes = (wt.HWND, ctypes.POINTER(wt.DWORD))
    user32.GetWindowThreadProcessId.restype = wt.DWORD
    user32.RegisterHotKey.argtypes = (wt.HWND, ctypes.c_int, wt.UINT, wt.UINT)
    user32.RegisterHotKey.restype = wt.BOOL
    user32.UnregisterHotKey.argtypes = (wt.HWND, ctypes.c_int)
    user32.UnregisterHotKey.restype = wt.BOOL
    user32.GetMessageW.argtypes = (ctypes.POINTER(wt.MSG), wt.HWND, wt.UINT, wt.UINT)
    user32.GetMessageW.restype = ctypes.c_int
    user32.PostThreadMessageW.argtypes = (wt.DWORD, wt.UINT, wt.WPARAM, wt.LPARAM)
    user32.PostThreadMessageW.restype = wt.BOOL
    user32.PeekMessageW.argtypes = (ctypes.POINTER(wt.MSG), wt.HWND, wt.UINT, wt.UINT, wt.UINT)
    user32.PeekMessageW.restype = wt.BOOL
    kernel32.GetCurrentThreadId.restype = wt.DWORD
    kernel32.OpenProcess.argtypes = (wt.DWORD, wt.BOOL, wt.DWORD)
    kernel32.OpenProcess.restype = wt.HANDLE
    kernel32.QueryFullProcessImageNameW.argtypes = (wt.HANDLE, wt.DWORD, wt.LPWSTR, ctypes.POINTER(wt.DWORD))
    kernel32.QueryFullProcessImageNameW.restype = wt.BOOL
    kernel32.CloseHandle.argtypes = (wt.HANDLE,)
    kernel32.CreateMutexW.argtypes = (ctypes.c_void_p, wt.BOOL, wt.LPCWSTR)
    kernel32.CreateMutexW.restype = wt.HANDLE
    user32.GetFocus.argtypes = (wt.HWND,)
    user32.GetFocus.restype = wt.HWND
    user32.SetForegroundWindow.argtypes = (wt.HWND,)
    user32.SetForegroundWindow.restype = wt.BOOL
    user32.BringWindowToTop.argtypes = (wt.HWND,)
    user32.BringWindowToTop.restype = wt.BOOL
    user32.AttachThreadInput.argtypes = (wt.DWORD, wt.DWORD, wt.BOOL)
    user32.AttachThreadInput.restype = wt.BOOL
    user32.GetAncestor.argtypes = (wt.HWND, wt.UINT)
    user32.GetAncestor.restype = wt.HWND
    if imm32:
        imm32.ImmAssociateContext.argtypes = (wt.HWND, wt.HANDLE)
        imm32.ImmAssociateContext.restype = wt.HANDLE
        imm32.ImmGetContext.argtypes = (wt.HWND,)
        imm32.ImmGetContext.restype = wt.HANDLE
    user32.IsWindowVisible.argtypes = (wt.HWND,)
    user32.IsWindowVisible.restype = wt.BOOL
    user32.EnumWindows.argtypes = (ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM), wt.LPARAM)
    user32.EnumWindows.restype = wt.BOOL
    user32.DefWindowProcW.restype = ctypes.c_ssize_t
    user32.DefWindowProcW.argtypes = (wt.HWND, wt.UINT, ctypes.c_size_t, ctypes.c_ssize_t)
    user32.TranslateMessage.argtypes = (ctypes.POINTER(wt.MSG),)
    user32.TranslateMessage.restype = wt.BOOL
    user32.DispatchMessageW.argtypes = (ctypes.POINTER(wt.MSG),)
    user32.DispatchMessageW.restype = ctypes.c_ssize_t
    user32.DestroyWindow.argtypes = (wt.HWND,)
    user32.DestroyWindow.restype = wt.BOOL
    user32.UpdateWindow.argtypes = (wt.HWND,)
    user32.UpdateWindow.restype = wt.BOOL
    kernel32.GetCurrentProcessId.restype = wt.DWORD
    # GetWindowLongPtrW 在 64 位 python 上存在；32 位回退到 GetWindowLongW
    _GetLongPtr = getattr(user32, "GetWindowLongPtrW", None)
    _SetLongPtr = getattr(user32, "SetWindowLongPtrW", None)
    if _GetLongPtr is not None and _SetLongPtr is not None:
        _GetLongPtr.argtypes = (wt.HWND, ctypes.c_int)
        _GetLongPtr.restype = ctypes.c_ssize_t
        _SetLongPtr.argtypes = (wt.HWND, ctypes.c_int, ctypes.c_ssize_t)
        _SetLongPtr.restype = ctypes.c_ssize_t
    else:
        user32.GetWindowLongW.argtypes = (wt.HWND, ctypes.c_int)
        user32.GetWindowLongW.restype = ctypes.c_long
        user32.SetWindowLongW.argtypes = (wt.HWND, ctypes.c_int, ctypes.c_long)
        user32.SetWindowLongW.restype = ctypes.c_long


def get_window_exstyle(hwnd: int) -> int:
    fn = getattr(user32, "GetWindowLongPtrW", None)
    if fn is not None:
        return int(fn(hwnd, GWL_EXSTYLE))
    return int(user32.GetWindowLongW(hwnd, GWL_EXSTYLE))


def add_window_exstyle(hwnd: int, bits: int) -> None:
    fn = getattr(user32, "SetWindowLongPtrW", None)
    cur = get_window_exstyle(hwnd)
    if fn is not None:
        fn(hwnd, GWL_EXSTYLE, cur | bits)
    else:
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, cur | bits)
