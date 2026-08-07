#!/usr/bin/python
# -*- coding:utf-8 -*-

from itertools import count
import re
import socket
import struct
import time, sys, io
from config import Config
import copy
import logging
from const import *
from message import *
import math, util, datetime, threading
import websocket
import json

class EGO500(object):
    def __init__(self, id, client, ip="192.168.31.7", port=9331, min_height=0.0):
        self.ip = ip
        self.port = port
        self.type = type
        self.id = id
        self.min_height = min_height
        self.target = (self.ip, 9331)
        self.target32 = (self.ip, 9332)
        # self.forkState = ForkState.FORKIN
        self.sendSuccess = True
        self.client = client
        self.barcodeForcheck = ''
        self._state_lock = threading.Lock()
        self._table_lock = threading.Lock()
        self.robotState = RobotState.IDLE
        self.actionType = ActionType.IDLE
        self.sn = 0x00
        self.point_total = 0x00
        self.warnText = ""
        self.infoText = ""
        self.barcode = ""
        self.scanPoint = {}
        self.scanType = {}
        self.scanSuccess = False
        self.orderSuccess = False
        self.isStatic = True
        self.taskStaticCount = 0
        self.trafficStaticCount = 0
        self.status = {"id": self.id, "state": self.robotState.value, "online": True, "button00": 1, "button01": 1,
                       "energyLevel": 0, "currentSpeed": 0}
        self.status["defaultMaxSpeed"] = 1
        self.status["mapSwitchFlag"] = 0
        self.status["mapIdentifier"] = ""
        self.maxSpeed = -1
        t1 = threading.Thread(target=self.loop_send, name="LoopSendThread")
        t1.start()
        t2 = threading.Thread(target=self.loop_operation, name="LoopOperationThread")
        t2.start()

        # 新增 WebSocket 配置（根据图片信息）
        self.ws_url = "ws://192.168.31.7:1202"  # 图片中的服务器地址
        self.ws = None
        self._init_websocket()
    
    def _init_websocket(self):
        """初始化 WebSocket 连接"""
        try:
            self.ws = websocket.create_connection(self.ws_url)
            logging.info("WebSocket connected OK")
        except Exception as e:
            logging.error(f"WebSocket 连接失败: {e}")

    def loop_send(self):
        while True:
            # set max speed
            if (self.maxSpeed > 0):
                if (abs(self.status["defaultMaxSpeed"] - self.maxSpeed) > 0.05):
                    logging.info("default speed:" + str(self.status["defaultMaxSpeed"]))
                    self.sendMaxSpeed(self.maxSpeed)
            time.sleep(0.08)

    def loop_operation(self):
        prev_button01 = 1
        while True:
            time.sleep(0.5)
            # 定制按钮:左入库上架
            current_button01 = self.status["button01"]
            if ((prev_button01 != current_button01) and (current_button01 == 0)):
                logging.info("trigger manual redo_scan")
                self.redo_scan()
            prev_button01 = self.status["button01"]

    def get_point_total(self):
        self.point_total = self.point_total + 1
        if (self.point_total == 0xff):
            self.point_total = 0x00
        return self.point_total

    def get_sn(self):
        self.sn = self.sn + 1
        if (self.sn == 0xff):
            self.sn = 0x00
        return self.sn

    #############
    # 获取状态
    def get_status(self):
        try:
            self.update_status()
        except Exception as e:
            logging.info("update status err: " + str(e))
        return self.status

    # 更新状态
    def update_status(self):

        sn = self.get_sn()
        msg = ReadStatus31(sn)
        self.send_status31(msg)
        # logging.info("二维码："+str(self.status["barCode"]))
        # msg = ReadStatus32(sn)
        # self.send_status32(msg)
        if (self.actionType == ActionType.LIFTING):
            if (abs(self.status["currentHeight"]) >= 0.36):
                self.setActionType(ActionType.IDLE)
        if (self.actionType == ActionType.WAIT_DOWN):
            if (abs(self.status["currentHeight"]) <= 0.04):
                time.sleep(1)
                self.setActionType(ActionType.IDLE)

        # if(self.actionType == ActionType.WAIT_ROTATE):

        self.status["actionType"] = self.actionType.value
        self.status["state"] = self.robotState.value
        # self.status["forkState"] = self.forkState.value
        self.status["warn"] = self.warnText
        self.status["info"] = self.infoText

        # logging.info(str(self.status["currentTheta"]))

        if self.robotState == RobotState.MOVED:
            if (self.actionType == ActionType.WAIT_SHELVESADJUST):
                self.setActionType(ActionType.IDLE)

        # 有任务静止超过2分钟，报任务超时
        if self.robotState == RobotState.MOVING:
            if (abs(self.status["currentSpeed"]) > 0.02):
                self.taskStaticCount = 0
            else:
                self.taskStaticCount = self.taskStaticCount + 1
            if (self.taskStaticCount > 120):
                # 如果有其他告警也不覆盖
                if (not self.warnText):
                    if(self.status["laserAvoid"]):
                        self.warnText = "被挡住"
                    else:
                        self.warnText = "静止超时"
            elif(self.status["mechanicalAvoid"]):
                if (not self.warnText):
                        self.warnText = "被碰撞"
            elif(self.status["stopAvoid"]):
                if (not self.warnText):
                    self.warnText = "急停按下"
            else:
                if (self.warnText == "静止超时"):
                    self.warnText = ""
                if (self.warnText == "管制超时"):
                    self.warnText = ""
                if (self.warnText == "被挡住"):
                    self.warnText = ""
                if (self.warnText == "被碰撞"):
                    self.warnText = ""
                if (self.warnText == "急停按下"):
                    self.warnText = ""
        
         # 开始移动就把错误清除
        if ( abs(self.status["currentSpeed"]) > 0.1 ):
            self.warnText = ""

        if (self.status["trafficControl"]):
            if (abs(self.status["currentSpeed"]) > 0.02):
                self.trafficStaticCount = 0
            else:
                self.trafficStaticCount = self.trafficStaticCount + 1
            if (self.trafficStaticCount > 360):
                # 如果有其他告警也不覆盖
                if (not self.warnText):
                    self.warnText = "管制超时"
            else:
                if (self.warnText == "管制超时"):
                    self.warnText = ""
    # logging.info("status: " + str(self.robotState))
        # if(self.robotState == RobotState.IDLE):
        # logging.info("update status idle")
        # logging.info("status: " + str(self.status))

    def read_float(self, data, start):
        adr = data[start:start + 2]
        length = data[start + 2:start + 4]
        value = data[start + 4:start + 8]
        val = struct.unpack('<f', value)[0]
        return val

    def read_byte(self, data, start):
        adr = data[start:start + 2]
        length = data[start + 2:start + 4]
        value = data[start + 4:start + 5]
        val = struct.unpack('<B', value)[0]
        return val

    def read_int8(self, data, start):
        adr = data[start:start + 2]
        length = data[start + 2:start + 4]
        value = data[start + 4:start + 5]
        val = struct.unpack('<b', value)[0]
        return val

    def read_uint32(self, data, start):
        adr = data[start:start + 2]
        length = data[start + 2:start + 4]
        value = data[start + 4:start + 8]
        val = struct.unpack('<I', value)[0]
        return val

    def read_first_address(self, data):
        adr = data[4:6]
        val = struct.unpack('<H', adr)[0]
        return val

    def read_str(self, data, start, len=16):
        adr = data[start:start + 2]
        length = data[start + 2:start + 4]
        value = data[start + 4:start + 3 + len]
        identifier = ''
        for item in value:
            if (int(item) > 0):
                identifier = identifier + chr(item)
            else:
                break
        return identifier

    # 返回value第num位的二进制值
    def get_mask_binary(self, value, num):
        mask = pow(2, num)
        return (value & mask) >> num

    # 先请求状态
    def send_status31(self, msg):
        message = msg.get_data()

        # logging.info("状态查询 " + message.hex(" "))
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.sendto(message, self.target)
            s.settimeout(0.5)  # 必须远小于1s的状态更新周期
            data, server_addr = s.recvfrom(1024)
            if not self.check_crc(data):
                return
            # logging.info("状态返回 " + data.hex(" ")) # python3.8以上才支持hex()函数里有参数
            # 解析返回值
            adr = self.read_first_address(data)
            if (adr != 0x100):
                logging.error("status32 response error: " + data.hex())
                return
            self.status["currentX"] = self.read_float(data, 4)
            self.status["currentY"] = self.read_float(data, 8)
            self.status["currentTheta"] = self.read_float(data, 12)
            ######
            self.status["energyVoltage"] = self.read_float(data, 20)  # voltage
            self.status["energyLevel"] = self.read_byte(data, 28)
            # 电量出现为0的情况，说明不支持电量获取，直接设置为100%
            if (self.status["energyLevel"] < 0.001):
                self.status["energyLevel"] = 100

            state = self.read_byte(data, 33)  # 255 空闲 1 运行中
            mode = self.read_byte(data, 38)  # 0 校准模式 1 手动模式 2 自动模式 3 错误模式
            avoid = self.read_uint32(data, 43)
            ##### SLAM 匹配
            self.status["laserBeams"] = self.read_float(data, 51)
            self.status["laserScan"] = self.read_float(data, 55)
            self.status["laserNone"] = self.read_float(data, 59)
            self.status["matchScore"] = self.read_float(data, 63)

            ##### 地图名称 4+4
            mapIdentifier = self.read_str(data, 71)
            if (mapIdentifier):
                self.status["mapIdentifier"] = mapIdentifier

            #### 地图切换标志 15+4
            self.status["mapSwitchFlag"] = self.read_byte(data, 90)

            #### 初始位置坐标
            self.status["initialX"] = self.read_float(data, 95)
            self.status["initialY"] = self.read_float(data, 99)
            self.status["initialTheta"] = self.read_float(data, 103)

            ### 交通管制
            self.status["trafficControl"] = (self.read_byte(data, 111) == 0)

            # self.status["barCode"] = self.read_barcode(data, 116, 32)
            ## 实时最大速度
            self.status["maxSpeed"] = self.read_float(data, 152)
            ## 设置的最大速度
            self.status["settedMaxSpeed"] = self.maxSpeed
            ## 默认最大速度
            self.status["defaultMaxSpeed"] = self.read_float(data, 160)
            ## 智能高度
            self.status["smartHeight"] = self.read_float(data, 168)
            ## 打开托盘识别
            # self.status["detectPallet"] = self.read_int8(data, 176)

            ## 是否脱轨
            self.status["outRail"] = (self.read_byte(data, 181) == 1)
            ## 反射板数量
            # self.status["reflectorCount"] = self.read_float(data, 186)
            ## 地图层
            self.status["mapLayer"] = self.read_float(data, 194)

            # speed yaw height
            self.status["currentSpeed"] = self.read_float(data, 202)
            self.status["currentYaw"] = self.read_float(data, 206)
            self.status["Height"] = self.read_float(data, 210)
            # logging.info("当前车体高度"+str(self.status["Height"] ))

            # currentHeight
            currentHeight = self.read_float(data, 218) * 0.01
            if (currentHeight > 0.2):
                self.status["load"] = True
            else:
                self.status["load"] = False
            self.status["currentHeight"] = currentHeight
            # logging.info("当前高度"+str(self.status["currentHeight"]))

            # 读码
            self.barcode = str(self.read_uint32(data, 226))
            # 读取型号
            self.status["model"] = int(self.read_byte(data, 234))

            # 反馈旋转角度
            self.status["angle"] = self.read_float(data,239)
            # logging.info("反馈角度："+str(self.status["angle"]))

            # 急停标志
            self.status["stopAvoid"] = self.read_byte(data,247) == 1

            # 碰撞防撞
            self.status["mechanicalAvoid"] = self.read_byte(data,252) == 1

            # 激光防撞
            self.status["laserAvoid"] = self.read_byte(data,257) == 1

            # 充电电流
            self.status["chargCurrent"] = self.read_float(data,262)



            # 0 255 空闲
            if (state == 255) or (state == 0):
                self.isStatic = True
                if (mode == 2):  # 自动模式才能移动完成
                    if self.robotState == RobotState.MOVING:
                        logging.info("change moved ,state " + str(state) + "robotState " + str(self.robotState))
                        self.setRobotState(RobotState.MOVED)


            #  1 运行 2生成路线
            elif (state == 1) or (state == 2):
                # 正在移动
                self.isStatic = False
                if (self.actionType != ActionType.PICKING):
                    self.setRobotState(RobotState.MOVING)


            # 错误模式
            if (mode == 3):
                self.setRobotState(RobotState.FAULT)  # 故障
            else:
                self.status["mode"] = mode

            # 重定位状态
            # 非运行状态下，匹配分数必须大于0.5
            if (self.status["state"] == 2):
                self.status["localize"] = True
            else:
                if (self.status["matchScore"] > 0.5):
                    self.status["localize"] = True
                else:
                    self.status["localize"] = False
            if (self.status["trafficControl"]):
                self.setRobotState(RobotState.TRAFFIC)

        return self.status

    def check_crc(self, data):
        crc16 = util.calc_crc16(data[2:])
        if (crc16 == data[0:2]):
            return True
        else:
            logging.error("receive status data crc error")
            return False

    ##############################################################
    # 切换地图
    def relocation(self, point, mapName):
        self.setActionType(ActionType.RELOCATIONING)
        self.send_relocation_point(point)
        self.send_relocation_map(mapName)
        time.sleep(1)
        self.send_relocation_init()
        self.send_relocation_start()
        count = 0
        while(True):
            time.sleep(3)
            count = count + 1
            if (count > 30):
                logging.info("切图超时")
                return
            if self.status["mapSwitchFlag"] == 2:
                logging.info("切图中")
                self.sound("4")
                continue
            if (self.status["mapSwitchFlag"] == 1) and (self.status["mapIdentifier"] == mapName):
                logging.info("切图成功: " + mapName)
                self.sound("5")
                self.setActionType(ActionType.IDLE)
                return

    # 初始化
    def initialization(self,point):
        self.setActionType(ActionType.RELOCATIONING)
        self.send_initialization_point(point)
        time.sleep(1)
        self.send_initialization_start()
        time.sleep(3)
        self.setActionType(ActionType.IDLE)

    def send_initialization_point(self, point):
        sn = self.get_sn()
        msg = WriteMessage(sn, None, None)
        msg.pack_initialization_point(point)
        self.send(msg)
        logging.info("send initialization point " + str(point))

    def send_initialization_start(self):
        sn = self.get_sn()
        msg = WriteMessage(sn, 0x1340, 0x01)
        msg.pack_unsignedchar(0x01)
        self.send(msg)


    def send_relocation_point(self, point):
        sn = self.get_sn()
        msg = WriteMessage(sn, None, None)
        msg.pack_relocation_point(point)
        self.send(msg)
        logging.info("send relocation point " + str(point))

    def send_relocation_map(self, mapName):
        sn = self.get_sn()
        msg = WriteMessage(sn, None, None)
        msg.pack_relocation_map(mapName)
        self.send(msg)

    def send_relocation_init(self):
        sn = self.get_sn()
        msg = WriteMessage(sn, 0xe0, 0x01)
        msg.pack_unsignedchar(0x01)
        self.send(msg)

    def send_relocation_start(self):
        sn = self.get_sn()
        msg = WriteMessage(sn, 0x340, 0x01)
        msg.pack_unsignedchar(0x00)
        self.send(msg)

    ######## 取货
    def pick(self):
        t = threading.Thread(target=self.pick_loop, name="pick_loop")
        t.start()

    def checkpick(self,angle):
        t = threading.Thread(target=self.check_pick_loop, args=(angle,), name="check_pick_loop")
        t.start()

    def startTask(self, taskId, taskName):
        logging.info("开始任务" + str(taskId))
        if("入库" in taskName):
            logging.info("入库开发语音播报")
            self.sound("10")
        if("补车" in taskName):
            self.sound("15")
            logging.info("补车开始语音播报")
        if("出库" in taskName):
            self.sound("9")
            logging.info("出库开始语音播报")
        if("空车" in taskName):
            self.sound("16")
            logging.info("空车开始语音播报")
        if("库位搬运" in taskName):
            self.sound("7")
            logging.info("库位搬运播报")
        if("到点" in taskName):
            logging.info("到点播报")
            self.sound("8")

    def finshTask(self,taskId, taskName):
        logging.info("任务完成" + str(taskId))
        if("入库" in taskName):
            logging.info("入库任务结束播报")
            self.sound("20")
        if("出库" in taskName):
            logging.info("出库任务结束播报")
            self.sound("19")

    def pick_loop(self):
        logging.info("start pick loop ")
        # 检测料架
        self.setActionType(ActionType.PICKING)
        time.sleep(1)
        if (self.barcode == '0'):
            self.soundCheckLoad(True)
            self.warnText = '无法识别料车'
        while (self.barcode == '0'):
            time.sleep(1)
            if (self.robotState == RobotState.IDLE):
                if (self.warnText == "无法识别料车"):
                    self.warnText = ""
                return
        if (self.warnText == "无法识别料车"):
            self.warnText = ""
        self.soundCheckLoad(False)
        self.status["barCode"] = self.barcode
        # 校准
        logging.info("start check")
        self.sound("14")
        self.save_model(self.status["model"])
        self.send_model(6)
        time.sleep(1)
        self.send_trigger_event("qrrun")
        while (self.status["model"] == 6):
            time.sleep(1)
            if (self.robotState == RobotState.IDLE):
                return
        logging.info("model: " + str(self.status["model"]))
        # logging.info("start checkangle")
        # while (abs(angle - self.status["currentTheta"]) > 0.1):
        #     self.warnText = "料架摆放错误"
        #     logging.info("料架摆放错误")
        #     time.sleep(1)
        #     if (self.robotState == RobotState.IDLE):
        #         return
        # 顶升
        logging.info("start lift")
        self.sound("13")
        self.send_lift(1)
        while ((abs(self.status["currentHeight"]) <= 0.35)):
            time.sleep(1)
            if (self.robotState == RobotState.IDLE):
                return
        self.setActionType(ActionType.IDLE)

    def check_pick_loop(self, angle):
        logging.info("start pick loop "+str(angle))
        # 检测料架
        self.setActionType(ActionType.PICKING)
        time.sleep(1)
        if (self.barcode == '0'):
            self.soundCheckLoad(True)
        while (self.barcode == '0'):
            time.sleep(1)
            if (self.robotState == RobotState.IDLE):
                return
        self.soundCheckLoad(False)
        self.status["barCode"] = self.barcode
        # 校准
        logging.info("start check")
        self.sound("14")
        self.send_model(6)
        time.sleep(1)
        self.send_trigger_event("qrrun")
        while (self.status["model"] != 5):
            time.sleep(1)
            if (self.robotState == RobotState.IDLE):
                return
        logging.info("model: " + str(self.status["model"]))
        logging.info("start checkangle")
        while (abs(angle - self.status["currentTheta"]) > 0.1):
            self.warnText = "料架摆放错误"
            logging.info("料架摆放错误")
            time.sleep(1)
            if (self.robotState == RobotState.IDLE):
                return
        # 顶升
        logging.info("start lift")
        self.send_lift(1)
        while ((abs(self.status["currentHeight"]) <= 0.35)):
            time.sleep(1)
            if (self.robotState == RobotState.IDLE):
                return
        self.setActionType(ActionType.IDLE)

    def changeModel(self,value):
        self.setActionType(ActionType.WAIT_CHANGE_MODEL)
        self.send_model(value)
        time.sleep(3);
        self.setActionType(ActionType.IDLE)

    def rotate_loop(self,value):
        logging.info("send rotate: " + str(value))
        self.setActionType(ActionType.WAIT_ROTATE)
        if(value == 1.5707 or value == -1.5707):
            value = value * -1
        sn = self.get_sn()
        msg = WriteMessage(sn, 0x688, 0x04)
        msg.pack_float(value)
        self.send(msg)
        if (value != 0):
            while (True):
                # logging.info("反馈角度："+str(self.status["angle"]))
                if (abs(self.status["angle"] - value) <= 0.02):
                    self.setActionType(ActionType.IDLE)
                    return
                if (self.robotState == RobotState.IDLE):
                    return
        time.sleep(15)
        self.setActionType(ActionType.IDLE)

    def changeAvoidanceZone_loop(self,value,type):
        self.setActionType(ActionType.WAIT_AVOID)
        logging.info("send changeAvoidancceZone: " + str(value))
        sn = self.get_sn()
        msg = WriteMessage(sn, None, None)
        msg.pack_change_avoidance(value)
        self.send(msg)
        time.sleep(2)
        if(type=='2' or type == '3'):
            sn = self.get_sn()
            msg = WriteMessage(sn, None, None)
            data = [1,1,1,1,0,0,0,0,0]
            msg.pack_shield_shelves(data)
            self.send(msg)
            time.sleep(2)
        else:
            sn = self.get_sn()
            msg = WriteMessage(sn, None, None)
            data = [0, 0, 0, 0, 0, 0, 0, 0, 0]
            msg.pack_shield_shelves(data)
            self.send(msg)
            time.sleep(2)
        self.setActionType(ActionType.IDLE)

    def save_model(self,value):
        logging.info("save model: " + str(value))
        sn = self.get_sn()
        msg = WriteMessage(sn, 0x1011, 0x01)
        msg.pack_unsignedchar(value)
        self.send(msg)

    def send_model(self, value):
        logging.info("send model: " + str(value))
        sn = self.get_sn()
        msg = WriteMessage(sn, 0x11, 0x01)
        msg.pack_unsignedchar(value)
        self.send(msg)

        # 二维码校准事件

    def qrrun(self):
        logging.info("send qrrun")
        self.setActionType(ActionType.LIFTING)
        self.send_trigger_event("qrrun")

    def send_trigger_event(self, event):
        sn = self.get_sn()
        msg = WriteMessage(sn, None, None)
        msg.pack_trigger_event(event)
        self.send(msg)

    ###################################################################

    def setRobotState(self, state):
        with self._state_lock:
            if (state != RobotState.IDLE) and (state != RobotState.MOVING):
                logging.info("set robotState: " + str(state))
            self.robotState = state

    def rawSetActionType(self, type):
        with self._state_lock:
            self.actionType = type

    def setActionType(self, type):
        if (type != ActionType.IDLE):
            self.setRobotState(RobotState.ACTING)
            self.rawSetActionType(type)
        if (type == ActionType.IDLE):
            self.setRobotState(RobotState.IDLE)
            self.rawSetActionType(ActionType.IDLE)
        logging.info("setActionType robotState = " + str(self.robotState._name_) + " actionType = " + str(
            self.actionType._name_))

    # 移动
    def route(self, points):
        endIndex = len(points) - 1
        points[0]["kind"] = 0  # 起始点
        points[endIndex]["kind"] = 3  # 结束点
        points_copy = points.copy()  # 浅复制
        for i in range(1, endIndex):
            # if (points_copy[i]["action"] == 2):
            # 无动作 过程点
            action = points_copy[i]["action"]
            if (action == 6):
                index = points.index(points_copy[i])
                points[index]["kind"] = 1

            # 升降动作，结束点和开始点
            else:
                index = points.index(points_copy[i])
                points[index]["kind"] = 0
                points[index]["action"] = 6
                point_new = copy.copy(points[index])
                point_new["kind"] = 3
                point_new["action"] = action
                points.insert(index, point_new)

        for j in range(0, len(points)):
            if (self.status["model"] == 3):
                points[j]["x"] = points[j]["qrX"]
                points[j]["y"] = points[j]["qrY"]
                points[j]["theta"] = points[j]["qrTheta"]
            self.write_point(points[j]["kind"], points[j], j)

        logging.info("route points:" + str(points))
        # 开始移动
        logging.info("write start points ")
        self.write_start()
        # kind: 点类型 0 起始点 1 过程点 2暂停点 3 结束点

    # point: 点信息
    # seq: 点在路线里的顺序
    def write_point(self, kind, point, seq):
        sn = self.get_sn()
        total = self.get_point_total()
        msg = WriteMessage(sn, None, None)
        msg.pack_point(kind, point, seq, total)
        self.send(msg)

    # 开始移动
    def write_start(self):
        sn = self.get_sn()
        msg = WriteMessage(sn, 0x250, 0x01)
        msg.pack_unsignedchar(0x02)
        self.send(msg)

    # 转向
    def turn(self, value):
        logging.info("发送命令 转向 " + str(value))
        sn = self.get_sn()
        msg = WriteMessage(sn, 0x44, 0x04)
        msg.pack_float(value)
        self.send32(msg)

    def checkLoad(self):
        logging.info("发送命令检测是否有料架")
        self.setActionType(ActionType.SCANNING)
        if (self.status["barCode"] == '0'):
            self.soundCheckLoad(True)
            self.warnText = "没有料架"
        else:
            self.soundCheckLoad(False)
            time.sleep(1)
            self.setActionType(ActionType.IDLE)
            if (self.warnText == "没有料架"):
                self.warnText = ""

    def soundCheckLoad(self, sound):
        sn = self.get_sn()
        msg = WriteMessage(sn, 0x342, 0x04)
        if (sound):
            msg.pack_int(0x01)
        else:
            msg.pack_int(0x00)
        self.send(msg)

    def switchArea(self, channel):
        logging.info("send switchArea: " + str(channel))
        sn = self.get_sn()
        msg = WriteMessage(sn, 0x1cd, 0x01)
        msg.pack_unsignedchar(int(channel))
        self.send32(msg)
        self.sound("channel" + str(channel) + ".mp3")

    def head_adjust(self, point, d):
        deltaX = d * math.cos(point["theta"])
        deltaY = d * math.sin(point["theta"])
        point["x"] += deltaX
        point["y"] += deltaY

        return point

    def setInfo(self, level, text):
        logging.info(level + ": " + text)
        if level == "warn":
            self.warnText = text
            self.infoText = ""
        if level == "info":
            self.warnText = ""
            self.infoText = text

    def warn(self, type, info):
        logging.info("get warn type: " + type)
        if type == WarnType.INFO_TEXT.value:
            self.setInfo("info", info)
        if type == WarnType.WARN_TEXT.value:
            self.setInfo("warn", info)
        if type == WarnType.ORDER_ERROR.value:
            self.setInfo("warn", info)
            self.sound("noorder.mp3")
            self.send_inFork()
        if type == WarnType.ORDER_SUCCESS.value:
            self.setInfo("info", info)
            self.orderSuccess = True
            self.setActionType(ActionType.IDLE)
        if type == "10":
            self.setInfo("warn", "没有库位可放")
            self.sound("noloc.mp3")

    def waitOrder(self):
        if (self.orderSuccess):
            self.setActionType(ActionType.IDLE)
        else:
            self.setActionType(ActionType.WAIT_ORDER)

    def sound(self, name):
        logging.info("send sound: " + name)
        sn = self.get_sn()
        msg = WriteMessage(sn, None, None)
        msg.pack_sound(name)
        self.send(msg)

    def idle(self):
        self.rawSetActionType(ActionType.IDLE)
        self.setRobotState(RobotState.IDLE)
        self.pause(False)
        self.soundCheckLoad(False)
        # self.sound("1")


    def send_lift(self, value):
        logging.info("send lift: " + str(value))
        # if(value < self.min_height):
        #     value = self.min_height
        sn = self.get_sn()
        if(value == -1):
            self.sound("3")
            msg = WriteMessage(sn, 0x2b0, 0x04)
            msg.pack_string("downFork")

        if(value == 1):
            self.sound("2")
            msg = WriteMessage(sn, 0x2b0, 0x04)
            msg.pack_string("upFork")
        self.send(msg)

    def rotate(self, value):
        t = threading.Thread(target=self.rotate_loop, args=(value,),name="rotate_loop")
        t.start()


    def platformOn(self):
        self.setActionType(ActionType.WAIT_JACKING)
        # 打开顶升旋转
        self.send_jackingRotation(1)
        # 关闭避障激光
        self.send_avoid(1)
        time.sleep(2)
        self.setActionType(ActionType.IDLE)

    def platformOff(self):
        self.setActionType(ActionType.WAIT_JACKING)
        # 打开顶升旋转
        self.send_jackingRotation(0)
        # 关闭避障激光
        self.send_avoid(0)
        time.sleep(2)
        self.setActionType(ActionType.IDLE)

    def jackingRotation(self, value):
        self.setActionType(ActionType.WAIT_JACKING)
        logging.info("send jackingRotation: " + str(value))
        sn = self.get_sn()
        msg = WriteMessage(sn, 0x341, 0x01)
        msg.pack_int(value)
        self.send(msg)
        time.sleep(2)
        self.setActionType(ActionType.IDLE)

    def changeAvoidanceZone(self,value,type):
        # self.setActionType(ActionType.WAIT_AVOID)
        # logging.info("send changeAvoidancceZone: " + str(value))
        # sn = self.get_sn()
        # msg = WriteMessage(sn, None, None)
        # msg.pack_change_avoidance(value)
        # self.send(msg)
        # time.sleep(2)
        # self.setActionType(ActionType.IDLE)
        t = threading.Thread(target=self.changeAvoidanceZone_loop, args=(value,type),name="changeAvoidanceZone_loop")
        t.start()


    def shieldShelves(self,value):
        self.setActionType(ActionType.WAIT_shield)
        logging.info("send shieldShelves: " + str(value))
        sn = self.get_sn()
        msg = WriteMessage(sn, None, None)
        msg.pack_shield_shelves(value)
        self.send(msg)
        time.sleep(2)
        self.setActionType(ActionType.IDLE)

    def shelvesAdjust(self,value):
        self.setActionType(ActionType.WAIT_SHELVESADJUST)
        logging.info("send shelvesAdjust: " + str(value))
        sn = self.get_sn()
        msg = WriteMessage(sn, 0x343, 0x01)
        msg.pack_int(value)
        self.send(msg)
        # time.sleep(1)
        # self.setActionType(ActionType.IDLE)

    def send_jackingRotation(self, value):
        sn = self.get_sn()
        msg = WriteMessage(sn, 0x2900, 0x01)
        msg.pack_int(value)
        self.send(msg)

    # 伸出状态升降
    def lift(self, value, wait):
        logging.info("send lift: " + str(value) + " " + str(wait))
        logging.info("current height: " + str(self.status["currentHeight"]))
        # if(abs(self.status["currentHeight"] - value) <= 0.02):
        #     self.setActionType(ActionType.IDLE)
        #     return
        if (value == 1):
            self.setActionType(ActionType.LIFTING)
        elif (value == -1):
            self.setActionType(ActionType.LIFTING)
        self.send_lift(value)
        time.sleep(10)
        self.setActionType(ActionType.IDLE)

    def spin(self, value, wait):
        logging.info("send lift: " + str(value) + " " + str(wait))
        self.send_spin(value)

    def isReachHeight(self, height):
        return (abs(self.status["currentHeight"] - height) <= 0.02)

    def avoid(self, value):
        logging.info("发送命令 设置防撞")

        sn = self.get_sn()
        # 设置地址
        self.setActionType(ActionType.AVOID)
        msg = WriteMessage(sn, 0x162, 0x01)
        # 设置值：1 屏蔽 0 打开
        msg.pack_signedchar(value)
        self.send(msg)
        time.sleep(1)
        if (self.sendSuccess):
            self.setActionType(ActionType.IDLE)

    def send_avoid(self, value):
        sn = self.get_sn()
        # 设置地址
        msg = WriteMessage(sn, 0x162, 0x01)
        # 设置值：1 屏蔽 0 打开
        msg.pack_signedchar(value)
        self.send(msg)

    def switchMode(self, value):
        logging.info("send switch mode: " + str(value))
        sn = self.get_sn()
        msg = WriteMessage(sn, 0x162, 0x01)
        msg.pack_unsignedchar(value)
        self.send32(msg)
        if (self.sendSuccess):
            self.setActionType(ActionType.IDLE)

    def close(self, type, value):
        logging.info("发送命令 设置防撞")

        sn = self.get_sn()
        # 设置地址
        if (type == "laser"):
            msg = WriteMessage(sn, 0x178, 0x01)
        if (type == "arm"):
            msg = WriteMessage(sn, 0x179, 0x01)
        if (type == "mechenical"):
            msg = WriteMessage(sn, 0x17a, 0x01)
        if (type == "plate"):
            msg = WriteMessage(sn, 0x17b, 0x01)
        # 设置值：1 屏蔽 0 打开
        msg.pack_unsignedchar(value)
        self.send32(msg)
        if (self.sendSuccess):
            self.setActionType(ActionType.IDLE)

    def setMaxSpeed(self, value):
        self.maxSpeed = value

    def sendMaxSpeed(self, value):
        logging.info("send max speed: " + str(value))
        sn = self.get_sn()
        msg = WriteMessage(sn, 0x22c, 0x04)
        msg.pack_float(value)
        self.send(msg)

    def speed(self, value):
        logging.info("发送命令 设置速度")
        sn = self.get_sn()
        msg = WriteMessage(sn, 0x118, 0x04)
        msg.pack_float(value)
        self.send(msg)

    def move(self, value):
        logging.info("发送命令 速度 " + str(value))
        # sn = self.get_sn()
        # msg = WriteMessage(sn, 0x40, 0x04)
        # msg.pack_float(value)
        # self.send(msg)

        if value > 0:
            speed = 1
        else:
            speed = -1


        if not self.ws or not self.ws.connected:
            self._init_websocket()  # 断线重连
        
        # 构建符合图片协议的 JSON 消息
        cmd = {
            "packet": {
                "cmd": "region",
                "region": "cmd_vel",
                "index": 1
            },
            "msg": {
                "xvel": speed,
                "yvel": 0,        # Y方向固定为0
                "thetavel": 0,
                "isRemote": True    # 标记远程控制
            }
        }
        
        try:
            self.ws.send(json.dumps(cmd))
            logging.info(f"发送移动指令: {cmd}")
        except Exception as e:
            logging.error(f"指令发送失败: {e}")


    def reset(self):
        logging.info("发送命令 复位")
        sn = self.get_sn()
        msg = WriteMessage(sn, 0x1800, 0x01)
        msg.pack_unsignedchar(0x01)
        self.send(msg)

    def cancel(self):
        logging.info("cacel route")
        sn = self.get_sn()
        msg = WriteMessage(sn, 0x1f, 0x01)
        msg.pack_unsignedchar(0x01)
        self.send(msg)

    def send_pause(self, isPause):
        logging.info("send cmd pause: " + str(isPause))
        sn = self.get_sn()
        msg = WriteMessage(sn, 0x231, 0x01)
        if (isPause):
            msg.pack_unsignedchar(0x00)
        else:
            msg.pack_unsignedchar(0x01)
        self.send(msg)

    
    def pauseTask(self, isPause):
        logging.info("send cmd pauseTask: " + str(isPause))
        sn = self.get_sn()
        msg = WriteMessage(sn, 0x1231, 0x01)
        if (isPause):
            msg.pack_unsignedchar(0x00)
        else:
            msg.pack_unsignedchar(0x01)
        self.send(msg)


    def check_pause(self):
        while (self.robotState != RobotState.MOVING):
            self.update_status()
            time.sleep(100)
        self.send_pause(True)

    def pause(self, isPause):
        if (isPause):
            # t1 = threading.Thread(target=self._pickByStep, name="check_pause")
            # t1.start()
            self.send_pause(True)
        else:
            self.send_pause(False)

    def network_fail(self, isFail):
        logging.info("send network: " + str(isFail))
        sn = self.get_sn()
        msg = WriteMessage(sn, 0x237, 0x01)
        if (isFail):
            msg.pack_unsignedchar(0x00)
        else:
            msg.pack_unsignedchar(0x01)
        self.send(msg)

    # 发送
    def send(self, msg):
        with self._table_lock:
            # 发送失败,循环重发
            for i in range(10):
                if self.raw_send(msg, self.target):
                    break

    def raw_send(self, msg, target):
        try:
            self.sendSuccess = False
            message = msg.get_data()
            # logging.info("raw send " + message.hex())
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.sendto(message, target)
                s.settimeout(0.5)
                data, server_addr = s.recvfrom(1024)
                # logging.info("raw response " + data.hex())
                # 04 写回复
                if (data[2] == 0x04) & (data[3] == message[3]):
                    self.sendSuccess = True
            return True
        except Exception as e:
            logging.info("send err: " + str(e))
            return False

    def read_test(self):
        sn = self.get_sn()
        msg = ReadMessage(sn, 0x2054, 0x10)
        msg.pack()
        self.send(msg)


if __name__ == '__main__':
    agv = EGO500("dkfjkdf", None, ip="192.168.31.7")

    val = [0,1,0,0]
    agv.changeAvoidanceZone(val)



    # agv.read_test()
    # agv.relocation(point01)
    # print(agv.get_status())
    point01 = {'id': 20001, 'x': -17.072847366333008, 'y': 7.263115406036377, 'height': -1, 'Kind': 1,
               'theta': 0.02876407280564308, 'line': 0, 'action': 6}
    point001 = {'id': 20001, 'x': -16.872847366333008, 'y': 7.263115406036377, 'height': -1, 'Kind': 1,
                'theta': 0.02876407280564308, 'line': 0, 'action': 6}
    point02 = {'id': 20000, 'x': -15.3875093460083, 'y': 7.309926986694336, 'height': -1, 'Kind': 1,
               'theta': 0.04700597748160362, 'line': 0, 'action': 6}
    point03 = {'id': 20003, 'x': -17.072847366333008, 'y': 7.263115406036377, 'height': -1, 'Kind': 1,
               'theta': 0.02876407280564308, 'line': 0, 'action': 6}
    # agv.relocation(point02)
    points = [point01, point001]

    # points = [point01, point02, point03]
    agv.route(points)
    # agv.move(points)
    # # agv.write_pickup(0x02, 0.5)


