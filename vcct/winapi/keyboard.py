# -*- coding: utf-8 -*-
"""键名/键码表与键盘注入原语（SendInput 扫描码注入、修饰键兜底松开）。"""

from __future__ import annotations

import ctypes
import time

from .bindings import INPUT, INPUT_KEYBOARD, KEYEVENTF_KEYUP, KEYEVENTF_SCANCODE, user32

# ----------------------------------------------------------------------------
# 键名 / 键码
# ----------------------------------------------------------------------------
VK_BY_NAME: dict[str, int] = {}
NAME_BY_VK: dict[int, str] = {}


def _reg(name: str, vk: int, pretty: str | None = None) -> None:
    VK_BY_NAME[name.lower()] = vk
    NAME_BY_VK.setdefault(vk, pretty or name.upper())


for _i in range(1, 25):
    _reg(f"F{_i}", 0x6F + _i, f"F{_i}")
for _c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
    _reg(_c, ord(_c), _c)
for _d in "0123456789":
    _reg(_d, ord(_d), _d)
for _i in range(10):
    _reg(f"NUM{_i}", 0x60 + _i, f"小键盘{_i}")
_reg("SPACE", 0x20, "空格")
_reg("TAB", 0x09, "Tab")
_reg("ENTER", 0x0D, "回车")
_reg("ESC", 0x1B, "Esc")
_reg("BACKSPACE", 0x08, "退格")
_reg("INSERT", 0x2D, "Insert")
_reg("DELETE", 0x2E, "Delete")
_reg("HOME", 0x24, "Home")
_reg("END", 0x23, "End")
_reg("PAGEUP", 0x21, "PageUp")
_reg("PAGEDOWN", 0x22, "PageDown")
_reg("UP", 0x26, "↑")
_reg("DOWN", 0x28, "↓")
_reg("LEFT", 0x25, "←")
_reg("RIGHT", 0x27, "→")
_reg("MINUS", 0xBD, "-")
_reg("EQUAL", 0xBB, "=")
_reg("COMMA", 0xBC, ",")
_reg("PERIOD", 0xBE, ".")
_reg("SLASH", 0xBF, "/")
_reg("SEMICOLON", 0xBA, ";")
_reg("QUOTE", 0xDE, "'")
_reg("LBRACKET", 0xDB, "[")
_reg("RBRACKET", 0xDD, "]")
_reg("BACKSLASH", 0xDC, "\\")
_reg("GRAVE", 0xC0, "`")

MODIFIER_VKS = {
    0x11: "ctrl",
    0xA2: "ctrl",
    0xA3: "ctrl",
    0x10: "shift",
    0xA0: "shift",
    0xA1: "shift",
    0x12: "alt",
    0xA4: "alt",
    0xA5: "alt",
    0x5B: "win",
    0x5C: "win",
}
BARE_SAFE_VKS = set(range(0x70, 0x88))  # F1-F24：不需要修饰键也不会被当成打字吞掉


# ----------------------------------------------------------------------------
# 键盘注入
# ----------------------------------------------------------------------------
def _key_item(vk: int, keyup: bool) -> INPUT:
    inp = INPUT(type=INPUT_KEYBOARD)
    inp.ki.wVk = 0
    inp.ki.wScan = user32.MapVirtualKeyW(vk, 0)  # MAPVK_VK_TO_VSC
    flags = KEYEVENTF_SCANCODE
    if keyup:
        flags |= KEYEVENTF_KEYUP
    inp.ki.dwFlags = flags
    return inp


def _send(items: list[INPUT]) -> None:
    n = len(items)
    arr = (INPUT * n)(*items)
    sent = user32.SendInput(n, arr, ctypes.sizeof(INPUT))
    if sent != n:
        raise OSError(ctypes.get_last_error(), "SendInput 被拒绝（可能目标程序权限更高）")


def send_key(vk: int, keyup: bool) -> None:
    """单键按下/抬起原语（供发送引擎注入，一次 SendInput 只发一个键）。"""
    _send([_key_item(vk, keyup)])


# 需要兜底松开的修饰键：左右 Ctrl / 左右 Shift / 左右 Win
RELEASE_VKS = (0xA2, 0xA3, 0xA0, 0xA1, 0x5B, 0x5C)


def release_modifiers() -> None:
    """兜底松开所有修饰键。

    用在两处：发送前（用户可能正按着 Ctrl 触发热键，不松开就变成"变速跑"）、
    退出前（异常/强杀后残留的按下状态会让角色一直跑，必须清干净）。
    """
    for vk in RELEASE_VKS:
        try:
            send_key(vk, True)
        except OSError:
            pass


def vk_for_char(ch: str) -> int | None:
    """字符 -> 虚拟键码；None 表示本工具无法输入该字符。"""
    return VK_BY_NAME.get(str(ch).lower())


def press_key(vk: int, hold_ms: int) -> None:
    """按下 -> 保持 -> 抬起。保持时间是关键：游戏按帧轮询，同帧内下抬会被漏掉。"""
    send_key(vk, False)
    try:
        time.sleep(max(0, hold_ms) / 1000.0)
    finally:
        # 抬起放 finally：中途异常/被取消时绝不留残键（角色一直跑很难受）
        send_key(vk, True)
