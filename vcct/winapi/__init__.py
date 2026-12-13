# -*- coding: utf-8 -*-
"""1.7：Win32 原语（ctypes 结构体、SendInput、前台判定、IME 守卫、DPI）。

这是唯一允许直接调用 Win32 API 的包；其余模块通过它间接使用。
实现按职责拆在 bindings / keyboard / window / ime / probe / privilege 六个子模块，
本文件只做重导出，`from vcct.winapi import X` 全部继续可用。
"""

from __future__ import annotations

from .bindings import (
    ERROR_ACCESS_DENIED,
    ERROR_HOTKEY_ALREADY_REGISTERED,
    GA_ROOT,
    GWL_EXSTYLE,
    HARDWAREINPUT,
    INPUT,
    INPUT_KEYBOARD,
    KEYBDINPUT,
    KEYEVENTF_KEYUP,
    KEYEVENTF_SCANCODE,
    MOD_ALT,
    MOD_CONTROL,
    MOD_NOREPEAT,
    MOD_SHIFT,
    MOD_WIN,
    MOUSEINPUT,
    ULONG_PTR,
    WM_APP,
    WM_APP_RELOAD,
    WM_HOTKEY,
    WM_QUIT,
    WS_EX_NOACTIVATE,
    WS_EX_TOOLWINDOW,
    WS_EX_TOPMOST,
    add_window_exstyle,
    get_window_exstyle,
    imm32,
    kernel32,
    user32,
)
from .ime import ImeGuard
from .keyboard import (
    BARE_SAFE_VKS,
    MODIFIER_VKS,
    NAME_BY_VK,
    RELEASE_VKS,
    VK_BY_NAME,
    _key_item,
    _send,
    press_key,
    release_modifiers,
    send_key,
    vk_for_char,
)
from .privilege import process_elevated, self_elevated, shell_execute_runas, window_pid
from .probe import raw_char_probe
from .window import KNOWN_GAME_EXES, enable_dpi_awareness, find_game_window, force_foreground, foreground_info, is_key_down, ui_scale

__all__ = [
    # 函数
    "get_window_exstyle",
    "add_window_exstyle",
    "send_key",
    "release_modifiers",
    "press_key",
    "vk_for_char",
    "foreground_info",
    "is_key_down",
    "find_game_window",
    "force_foreground",
    "raw_char_probe",
    "enable_dpi_awareness",
    "ui_scale",
    "window_pid",
    "process_elevated",
    "self_elevated",
    "shell_execute_runas",
    # 类 / 结构体
    "ImeGuard",
    "KEYBDINPUT",
    "MOUSEINPUT",
    "HARDWAREINPUT",
    "INPUT",
    # ctypes 对象
    "user32",
    "kernel32",
    "imm32",
    "ULONG_PTR",
    # 键名 / 键码数据
    "VK_BY_NAME",
    "NAME_BY_VK",
    "MODIFIER_VKS",
    "BARE_SAFE_VKS",
    "RELEASE_VKS",
    "KNOWN_GAME_EXES",
    # 常量
    "INPUT_KEYBOARD",
    "KEYEVENTF_KEYUP",
    "KEYEVENTF_SCANCODE",
    "WM_HOTKEY",
    "WM_QUIT",
    "WM_APP",
    "WM_APP_RELOAD",
    "MOD_ALT",
    "MOD_CONTROL",
    "MOD_SHIFT",
    "MOD_WIN",
    "MOD_NOREPEAT",
    "ERROR_HOTKEY_ALREADY_REGISTERED",
    "ERROR_ACCESS_DENIED",
    "WS_EX_TOPMOST",
    "WS_EX_TOOLWINDOW",
    "WS_EX_NOACTIVATE",
    "GWL_EXSTYLE",
    "GA_ROOT",
    # 发送原语（供发送引擎按块注入，调用方按既有名字导入）
    "_key_item",
    "_send",
]
