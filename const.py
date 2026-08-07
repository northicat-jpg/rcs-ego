#!/usr/bin/python
# -*- coding:utf-8 -*-

from enum import Enum


class ActionType(Enum):
    IDLE = 0                  # 空闲
    START_WAIT_LIFTING = 1    # 开始升降
    WAIT_LIFTING = 2          # 升降
    START_WAIT_OUTFORK = 3    # 开始伸出
    WAIT_OUTFORK = 4          # 伸出
    WAIT_START_INFORK = 5     # 开始缩回
    WAIT_INFORK = 6           # 缩回
    LIFTING = 7               # 边走边升降
    OUTFORK = 8               # 边走边伸出
    INFORK = 9                # 边走边缩回
    MAPSWITCHING = 10         # 地图切换中
    PAUSED = 11               # 暂停，交通管制
    RELOCATIONING = 12          # 定位中
    AVOID = 13                # 设置屏蔽动作
    SCANNING = 15             # 读码中
    CHECKING = 16             # 读码核对中
    WAIT_SCAN = 17            # 等待动作
    WAIT_ORDER = 19           # 等待订单
    WAIT_SMART_LIFTING = 21   # 等待智能升降
    WAIT_DETECT_PALLET = 23   # 等待托盘检测
    WAIT_JACKING = 24
    PICKING = 25
    WAIT_DOWN = 26          # 等待下降
    WAIT_ROTATE = 27
    WAIT_SHELVESADJUST = 28
    WAIT_AVOID = 29
    WAIT_shield = 30
    WAIT_CHANGE_MODEL = 31


class WarnType(Enum):
    INFO_TEXT = "0"
    WARN_TEXT = "1"
    ORDER_ERROR = "100"
    ORDER_SUCCESS = "101"

class RobotState(Enum):
    UNKNOWN = 0     # 未知
    IDLE = 1        # 空闲
    MOVING = 2      # 移动中
    MOVED = 3       # 移动完成
    ACTING = 4      # 动作中
    CHARGING = 6    # 充电中
    TRAFFIC = 7     # 交通管制中
    FAULT = 98      # 报错
    OTHER = 99      # 其他

class ForkState(Enum):
    FORKIN = 0 # 缩回
    FORKHALF = 1 # 半伸
    FORKOUT = 2 # 伸出
