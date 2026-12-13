# -*- coding: utf-8 -*-
"""注入自检：在隐藏的原生 Win32 窗口上验证「扫描码 → 虚拟键 → WM_CHAR」全链路。"""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import time

from ..const import IS_WIN
from .bindings import imm32, user32
from .keyboard import VK_BY_NAME, press_key
from .window import force_foreground

# --- 注入自检（原生 Win32 窗口） ---------------------------------------------
# 为什么不用 Tk 的文本框做验证：Tk 的窗口会自己管理输入法上下文，在中文 IME 环境下
# 注入的扫描码会被转成 VK_PACKET（WM_KEYDOWN wParam=229），一个字符都收不到——这是
# Tk 显示层的问题，不代表注入失效（游戏走 DirectInput 读设备状态，两者是不同通道）。
# 原生窗口没有这层干扰，能确定性验证"扫描码 → 虚拟键 → WM_CHAR"全链路。
_RAW_PROBE_CLASS = "VC_CheatTyper_RawProbe"


def raw_char_probe(text: str, hold_ms: int = 25, gap_ms: int = 45) -> tuple[bool, str]:
    """隐藏原生窗口上验证注入。返回 (是否取得前台, 实际收到的字符串)。阻塞调用。"""
    if not IS_WIN:
        return False, ""
    events: list[str] = []
    WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)
    proto_holder = {}

    def _wndproc(h, m, wp, lp):
        if m == 0x0102:  # WM_CHAR
            events.append(chr(int(wp)))
            return 0
        if m == 0x0010:  # WM_CLOSE
            user32.DestroyWindow(h)
            return 0
        if m == 0x0002:  # WM_DESTROY
            # 1.9.1：绝不在这里 PostQuitMessage。
            # 本函数用的是「PeekMessage + 截止时间」自泵循环，不是 GetMessage 主循环；
            # 每次 DestroyWindow 留下的 WM_QUIT 会让**下一次**探针刚进泵就 break，
            # 表现为同进程第二次调用永远收不到任何字符。
            return 0
        return user32.DefWindowProcW(h, m, wp, lp)

    cb = WNDPROC(_wndproc)
    proto_holder["cb"] = cb  # 防止回调被 GC（窗口类被注销前必须一直活着）
    # 1.9.1：窗口类必须每次唯一并在结束时注销。
    # 旧实现固定类名 + 局部 WNDPROC：第二次调用时 RegisterClassW 报 1410
    # ("class already exists") 后直接复用旧类，而旧类的回调对象早已被回收 →
    # 窗口过程是野指针，WM_CHAR 全丢。
    cls_name = f"{_RAW_PROBE_CLASS}_{time.time_ns()}"
    user32.UnregisterClassW.argtypes = (wt.LPCWSTR, wt.HINSTANCE)
    user32.UnregisterClassW.restype = wt.BOOL

    class _WC(ctypes.Structure):
        _fields_ = [
            ("style", wt.UINT),
            ("lpfnWndProc", WNDPROC),
            ("cbClsExtra", ctypes.c_int),
            ("cbWndExtra", ctypes.c_int),
            ("hInstance", wt.HINSTANCE),
            ("hIcon", wt.HICON),
            ("hCursor", wt.HANDLE),
            ("hbrBackground", wt.HBRUSH),
            ("lpszMenuName", wt.LPCWSTR),
            ("lpszClassName", wt.LPCWSTR),
        ]

    wc = _WC()
    wc.lpfnWndProc = cb
    wc.lpszClassName = cls_name
    wc.hbrBackground = 6
    user32.RegisterClassW.argtypes = (ctypes.POINTER(_WC),)
    if not user32.RegisterClassW(ctypes.byref(wc)):
        return False, ""
    user32.CreateWindowExW.restype = wt.HWND
    user32.CreateWindowExW.argtypes = (
        wt.DWORD,
        wt.LPCWSTR,
        wt.LPCWSTR,
        wt.DWORD,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        wt.HWND,
        wt.HMENU,
        wt.HINSTANCE,
        ctypes.c_void_p,
    )
    hwnd = user32.CreateWindowExW(0, cls_name, "注入自检", 0x00CF0000, 220, 220, 360, 96, None, None, None, None)
    if not hwnd:
        user32.UnregisterClassW(cls_name, None)
        return False, ""
    user32.ShowWindow.argtypes = (wt.HWND, ctypes.c_int)
    user32.ShowWindow(hwnd, 5)
    user32.UpdateWindow(hwnd)

    got_fg = force_foreground(hwnd)
    if got_fg:
        try:
            if imm32:
                imm32.ImmAssociateContext(hwnd, None)
        except Exception:
            pass
        time.sleep(0.2)
        try:
            for ch in text:
                vk = VK_BY_NAME.get(ch.lower())
                if vk is None:
                    break
                # 1.9.1：自检窗口可能在发送途中被别的程序抢走前台（浏览器弹窗等）。
                # 丢前台后剩余字符会打到别处，诊断就会误报"丢字"，所以逐字重新抢回。
                if user32.GetForegroundWindow() != hwnd:
                    force_foreground(hwnd)
                    time.sleep(0.05)
                press_key(vk, hold_ms)
                time.sleep(gap_ms / 1000.0)
        except OSError:
            pass

    # 泵消息收集 WM_CHAR
    msg = wt.MSG()
    deadline = time.time() + 1.5
    user32.GetMessageW.argtypes = (ctypes.POINTER(wt.MSG), wt.HWND, wt.UINT, wt.UINT)
    user32.TranslateMessage = user32.TranslateMessage
    while time.time() < deadline:
        peeked = user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1)  # PM_REMOVE
        if peeked:
            if msg.message == 0x0012:  # WM_QUIT
                break
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))
        elif events and time.time() > deadline - 1.2:
            break
        else:
            time.sleep(0.01)
    try:
        user32.DestroyWindow(hwnd)
    except Exception:
        pass
    user32.UnregisterClassW(cls_name, None)  # 不留野指针类名
    return got_fg, "".join(events)
