# -*- coding: utf-8 -*-
"""输入法（IME）守卫：发送期间临时摘掉窗口的输入上下文，结束后恢复。"""

from __future__ import annotations

from .bindings import imm32


# --- 输入法（IME）处理 -------------------------------------------------------
# 中文键盘布局会给窗口挂一个输入上下文，把注入击键变成 VK_PACKET 吞掉。
# 发送期间临时摘掉关联，发送结束再挂回去；任何一步失败都只是降级，不影响主流程。
class ImeGuard:
    def __init__(self, hwnd: int, enable: bool = True):
        self.hwnd = hwnd
        self.enable = enable
        self.old = None
        self.applied = False

    def __enter__(self):
        if not (self.enable and imm32 and self.hwnd):
            return self
        try:
            ctx = imm32.ImmGetContext(self.hwnd)
            if ctx:
                self.old = imm32.ImmAssociateContext(self.hwnd, None)
                self.applied = True
        except Exception:
            self.applied = False
        return self

    def __exit__(self, *exc):
        if self.applied and self.old:
            try:
                imm32.ImmAssociateContext(self.hwnd, self.old)
            except Exception:
                pass
        return False
