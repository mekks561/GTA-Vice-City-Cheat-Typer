# -*- coding: utf-8 -*-
"""出厂默认值：内置秘籍表与全新配置骨架。"""

from __future__ import annotations

import uuid

from ..const import DEFAULT_GAME, DEFAULT_SETTINGS, STORE_APP, STORE_VERSION


def _c(name, code, hotkey, group, note):
    return {"id": uuid.uuid4().hex[:8], "name": name, "code": code, "hotkey": hotkey, "group": group, "note": note, "interval_ms": 0}


def default_cheats() -> list[dict]:
    return [
        # 武器
        _c("一级武器", "THUGSTOOLS", "F1", "武器", "指虎/球棒/燃烧瓶/手枪/霰弹…重复输入可无限弹药"),
        _c("二级武器", "PROFESSIONALTOOLS", "F2", "武器", "武士刀/357/SPAS12/M4/火箭筒…"),
        _c("三级武器", "NUTTERTOOLS", "F3", "武器", "电锯/手雷/加特林…"),
        # 生存
        _c("满血", "ASPIRINE", "F4", "生存", "开车时同时修轮胎"),
        _c("满护甲", "PRECIOUSPROTECTION", "F5", "生存", "护甲补满"),
        # 通缉
        _c("清除通缉", "LEAVEMEALONE", "F6", "通缉", "通缉星级归零"),
        _c("通缉 +2 星", "YOUWONTTAKEMEALIVE", "F7", "通缉", "每次 +2 星，慎用"),
        # 载具生成（默认不使用 F12：该键常被系统/调试器占用）
        _c("犀牛坦克", "PANZER", "F8", "载具", "在最近的车辆生成点出现"),
        _c("Sabre Turbo", "GETTHEREFAST", "F9", "载具", "肌肉跑车"),
        _c("高尔夫球车", "BETTERTHANWALKING", "F10", "载具", "Caddy"),
        _c("灵车", "THELASTRIDE", "F11", "载具", "Romero's Hearse"),
        _c("Love Fist 加长车", "ROCKANDROLLCAR", "Shift+F1", "载具", "加长礼车"),
        _c("垃圾车", "RUBBISHCAR", "Shift+F2", "载具", "Trashmaster"),
        # 载具特性
        _c("水上行驶", "SEAWAYS", "Shift+F3", "改装", "车辆可在水面行驶，再输一次取消"),
        _c("飞行汽车", "COMEFLYWITHME", "Shift+F4", "改装", "低重力，空中可控；直升机操作会变怪"),
        _c("操控提升", "GRIPISEVERYTHING", "Shift+F5", "改装", "抓地力/转向改善"),
        _c("超大轮子", "LOADSOFLITTLETHINGS", "Shift+F6", "改装", "车轮变大，重复输入继续变"),
        _c("隐形车", "WHEELSAREALLINEED", "Shift+F7", "改装", "只显示车轮"),
        _c("炸毁所有车", "BIGBANG", "Shift+F8", "改装", "附近车辆全部爆炸，会波及自己"),
        # 交通
        _c("全绿灯", "GREENLIGHT", "Shift+F9", "交通", "所有红绿灯变绿"),
        _c("疯狂驾驶", "MIAMITRAFFIC", "Shift+F10", "交通", "NPC 驾驶变得激进"),
        # 天气
        _c("晴天", "ALOVELYDAY", "Shift+F11", "天气", "晴朗天气"),
        _c("多云", "APLEASANTDAY", "Ctrl+Shift+F1", "天气", "阴天/多云"),
        _c("暴雨", "CATSANDDOGS", "Ctrl+Shift+F2", "天气", "风暴天气"),
        # 市民
        _c("市民暴动", "FIGHTFIGHTFIGHT", "Ctrl+Shift+F3", "市民", "★不可撤销：存盘后会永久影响存档"),
        _c("武装女性", "CHICKSWITHGUNS", "Ctrl+Shift+F4", "市民", "比基尼女性持枪"),
        _c("人人持枪", "OURGODGIVENRIGHTTOBEARARMS", "Ctrl+Shift+F5", "市民", "★不可撤销，会严重影响任务"),
        _c("女性跟随", "FANNYMAGNET", "Ctrl+Shift+F6", "市民", "特定女性会跟随 Tommy"),
    ]


def default_store() -> dict:
    return {
        "app": STORE_APP,
        "version": STORE_VERSION,
        "settings": dict(DEFAULT_SETTINGS),
        "active_profile": "默认",
        "profiles": [{"name": "默认", "cheats": default_cheats(), "game": DEFAULT_GAME}],
        "stats": {},
        "today": {"date": "", "count": 0},
        "games": [],
        "packs": [],
        "ui": {},
        "history": [],
        "targets": [],
        "strategies": {},
    }
