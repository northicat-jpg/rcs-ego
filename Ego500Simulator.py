#!/usr/bin/python
# -*- coding:utf-8 -*-

import random,math
import logging,time
import re
from const import *
import json
import threading

class Ego500Simulator(object):

    def __init__(self, id, client, ip=9331, port="192.168.43.106", mapIdentifier="zscj", initial=[0,0,0],):
        self.id = id
        self.startMapIdentifier = mapIdentifier
        self.initialX = initial[0]
        self.initialY = initial[1]
        self.client = client
        self.initialTheta = initial[2]
        
        # 状态初始化
        self.init_status()
        self.commandStart = True
        self.status["barcode"] = 9

      # 初始状态
    def init_status(self):
        self.count = 0
        self.points = []
        self.prevPoint = {}
        self.speed = 0.4

        self.status = {"id": self.id, "online":True}
        self.status["currentX"] = self.initialX
        self.status["currentY"] = self.initialY
        self.status["currentTheta"] = self.initialTheta
        self.status["currentSpeed"] =0 # speed
        self.status["channel"] = 0 # speed
        self.status["currentHeight"] = 0 # height
        self.status["currentYaw"] = 0 # yaw   
        self.status["energyVoltage"] = 2.47 + random.random() * 10 # voltage 
        self.status["energyLevel"] = 80
        self.status["mapIdentifier"] = self.startMapIdentifier
        self.robotState = RobotState.IDLE
        self.actionType = ActionType.IDLE
        self.forkState = ForkState.FORKIN
        self.status["mode"] = 2
        self.status["mechanicalAvoid"] = False
        self.status["laserAvoid"] = False
        self.status["defaultMaxSpeed"] = 1
        self.status["maxSpeed"] = 1
        self.status["armAvoid"] = False
        self.status["barCode"] = "9"
        self.status["plateAvoid"] = False
        self.status["localize"] = True
        self.status["laserClose"] = False
        self.status["armClose"] = False
        self.status["mechanicalClose"] = False
        self.status["plateClose"] = False
        
        return self.status

    def get_status(self):
        self.update_status()
        self.status["state"] = self.robotState.value
        self.status["forkState"] = self.forkState.value
        # logging.info(self.status)
        return self.status

    def switchMode(self, value):
        logging.info("switch mode")
        self.commandStart = False
    
    def cancel(self):
        logging.info("cacel route")
        self.commandStart = True
        # while(self.commandStart):
        #     time.sleep(1)
        #     logging.info("while")

    def warn(self, type, info):
        if type == "1":
            logging.info("no order found")

    # 获取长度
    def get_length(self, x0, y0, x1, y1):
        return math.sqrt((x0 - x1)**2 + (y0 - y1)**2)

    # 求圆心
    def get_centre(self, p0, p1, r):
        c1={}
        c2={}
        if p1[0] == p0[0]:
            y0 = y1 = (p0[1]+p1[1]) / 2
            deltay = (y0-p0[1]) ** 2
            deltax = math.sqrt(r ** 2 - deltay)
            x0 = p1[0] - deltax
            x1 = p1[0] + deltax
        else:
            C1 = (p1[0]**2 + p1[1]**2 - p0[0]**2 - p0[1]**2) / 2 / (p1[0] - p0[0])
            C2 = (p1[1] - p0[1]) / (p1[0] - p0[0])
            A = 1 + C2**2
            B = 2 * (p0[0] - C1) * C2 - 2*p0[1]
            C = (p0[0]-C1)**2 + p0[1]**2 - r**2
            y0 = (-B + math.sqrt(B*B - 4 * A * C)) / 2 / A
            y1 = (-B - math.sqrt(B*B - 4 * A * C)) / 2 / A
            x0 = C1 - C2 * y0
            x1 = C1 - C2 * y1
        c1["x"] = x0
        c1["y"] = y0
        c2["x"] = x1
        c2["y"] = y1
        return c1, c2

    def pointWithLine(self, p1, p2, p0):
        result = (p2["x"]-p1["x"]) * (p0["y"]-p1["y"]) - (p2["y"]-p1["y"]) * (p0["x"]-p1["x"])
        return result/abs(result)

    def goStepArc(self, centre, radius, stepTheta):
         # 当前夹角
        beta = math.atan2(self.status["currentY"]-centre["y"], self.status["currentX"]-centre["x"])
        # 新的夹角
        currentBeta = beta + stepTheta
        # 极坐标与直角坐标的转化：https://zhuanlan.zhihu.com/p/55877880
        self.status["currentX"] = centre["x"] + radius*math.cos(currentBeta)
        self.status["currentY"] = centre["y"] + radius*math.sin(currentBeta)

    def goArc(self, start, cross, target, flag):
        if(flag > 0):
            logging.info("走直线圆弧：start: " + json.dumps(start) + json.dumps(cross) + " target: " + json.dumps(target))
        else:
            logging.info("走圆弧直线：start: " + json.dumps(target) + json.dumps(cross) + " target: " + json.dumps(start))
        r = self.radius(start, cross, target)
        c1, c2 = self.get_centre([cross["x"], cross["y"]], [target["x"], target["y"]], r)
        # 判断圆心与直线起点 是否在弦的同侧  
        # 判断点在线的左右侧算法 https://blogging.csdn.net/jiangdragon/article/details/7518773
        sweep_flag = self.pointWithLine(cross, target, start)
        # 走过的圆弧长度， 0.2m/节    
        deltaTheta = flag*self.angleSign(cross["theta"], target["theta"], sweep_flag) * 0.2 / r
        # 判断圆心位置
        sweep_flag_c1 = self.pointWithLine(cross, target, c1)
        if(flag < 0):
            if ( ( sweep_flag*sweep_flag_c1) < 0 ):
                self.goStepArc(c2, r, deltaTheta)
            else:
                self.goStepArc(c1, r, deltaTheta)
        else:
            if ( ( sweep_flag*sweep_flag_c1) > 0 ):
                self.goStepArc(c1, r, deltaTheta)
            else:
                self.goStepArc(c2, r, deltaTheta)
        self.status["currentTheta"] = self.angleAdd(self.status["currentTheta"], deltaTheta) 

    def goLine(self, target, length, step):
        costheta = (target["x"] - self.status["currentX"]) / length
        sintheta = (target["y"] - self.status["currentY"]) / length
        self.status["currentX"] += costheta * step 
        self.status["currentY"] += sintheta * step

    # 读取条码并进行核对
    def checkBarcode(self, barcodeList):
        logging.info( self.status["barCode"] in barcodeList )

    # 到当前点位
    def goPoint(self, point):
        self.status["currentX"] = point["x"]
        self.status["currentY"] = point["y"]
        self.status["currentTheta"] = point["theta"]

    def update_status(self):
        # self.status["energyVoltage"] = 2.47 + random.random() * 1
        # if(self.robotState == RobotState.CHARGING): # 充电
        #     self.status["energyLevel"] = self.status["energyLevel"] + 1
        #     if(self.status["energyLevel"] >= 100):
        #         self.robotState = RobotState.IDLE
        #     return
        # else:
        #     self.status["energyLevel"] = self.status["energyLevel"] - 1
        #     if (self.status["energyLevel"] < 10):
        #         self.status["energyLevel"] = 10

        # 交通管制暂停移动
        if (self.actionType == ActionType.PAUSED):
            self.robotState = RobotState.TRAFFIC
            return

        if ( len(self.points) > 0 ): # 终点
            target = self.points[0]
            length = self.get_length(self.status["currentX"], self.status["currentY"], target["x"], target["y"])
            if (length >= self.speed):
                if(not self.prevPoint):
                    self.prevPoint = target
                if(self.prevPoint["line"] == 0):
                    # 直线
                    self.goLine(target, length, self.speed)
                else:
                    step = self.speed / 2 # 圆弧减速
                    cross = self.prevPoint["attrs"]
                    lengthCross = self.get_length(cross["x"], cross["y"],  self.status["currentX"], self.status["currentY"])
                    isLine2Arc = (abs(self.prevPoint["theta"]-cross["theta"]) < 0.01)
                    if (not self.prevPoint["cross"]):
                        if(lengthCross >= step):
                            if isLine2Arc:
                                self.goLine(cross, lengthCross, step)
                            else:
                                self.goArc(target, cross, self.prevPoint, -1)
                        else:
                            # 到达交点
                            self.goPoint(cross)
                            self.prevPoint["cross"] = True
                    else:
                        if isLine2Arc:
                            self.goArc(self.prevPoint, cross, target, 1)
                        else:
                            self.goLine(target, length, step)
                self.robotState = RobotState.MOVING 
            else:
                # 目标点成为当前点
                self.goPoint(target)
                self.prevPoint = target
                self.points.pop(0)
        if  (self.robotState == RobotState.MOVING) & (len(self.points) == 0 ): # 没有点要走
            self.robotState = RobotState.MOVED # IDLE

    def sign(self, s, c, t):
        return (t-s)/(abs(t-s))

    def scan(self):
        logging.info("send scan")
        self.setActionType(ActionType.SCANNING)
        self.client.publish_message("order", self.status["barCode"])
        self.setActionType(ActionType.IDLE)
        
    
    def switchArea(self, channel):
        self.status["channel"] = channel

    def checkBarcodeNoWait(self, barcodeList):
        self.barcodeForcheck = barcodeList
        logging.info("check barcode nowait: " + str(barcodeList))
        if self.moving_scan():
            logging.info(self.status["barCode"])
            if (self.status["barCode"] in barcodeList):
                while(self.robotState != RobotState.MOVED):
                    time.sleep(1)
                    self.update_status()
                self.idle()
                self.sound("barcode1.mp3")
            else:
                self.sound("barcode0.mp3")

    def scanForOrderNoWait(self, times):
        logging.info("send scanForOrderNoWait")
        if self.send_scan(times):
            self.client.publish_message("order", self.status["barCode"])

    def send_scan(self, count=2):
        while(not self.raw_send_scan(count)):
            time.sleep(1)
            count = count - 1
            if(count<0):
                return False
        return True

    def sound(self, name):
        logging.info("sound: " + name)

    def moving_scan(self):
        while(not self.raw_send_scan(5)):
            if(self.robotState == RobotState.MOVING):
                continue
            self.sound("duma0.mp3")
            return False
        self.sound("duma1.mp3")
        return True

    def raw_send_scan(self, count):
        if (count == 5):
            return True
        else:
            return False

    def angleAdd(self, theta, step):
        current = theta + step
        if (current < math.pi):
            return current + math.pi*2
        if (current > math.pi):
            return current - math.pi*2
        return current        
 
    def angleSign(self, s, t, flag):
        if (s*t >= 0):
            return (t-s)/abs(t-s)
        # 不同符号的为顺时针或逆时针
        return flag
    
    def setMaxSpeed(self,value):
        return

    def setActionType(self, type):
        self.robotState = RobotState.ACTING
        self.actionType = type
        if(type == ActionType.IDLE):
            self.actionType = ActionType.IDLE
            self.robotState = RobotState.IDLE
        logging.info("setActionType " + "robotState = " + str(self.robotState._name_) + " actionType = "  + str(self.actionType._name_))

    def route(self, points):
        self.robotState = RobotState.MOVING
        for i in range(0, len(points)):
            point = points[i]
            if (point["line"] == 2):
                point["cross"] = False
        self.points = points
        self.prevPoint = {}

    def radius(self, sourcePoint, crossPoint, targetPoint):
        sc = math.sqrt((crossPoint["x"] - sourcePoint["x"]) ** 2 + (crossPoint["y"] - sourcePoint["y"]) ** 2)
        tc = math.sqrt((crossPoint["x"] - targetPoint["x"]) ** 2 + (crossPoint["y"] - targetPoint["y"]) ** 2)
        st = math.sqrt((sourcePoint["x"] - targetPoint["x"]) ** 2 + (sourcePoint["y"] - targetPoint["y"]) ** 2)
        radius = tc/(2*math.sqrt(1-((st**2-tc**2-sc**2)/(2*tc*sc))**2))
        return radius

    def charge(self):
        self.robotState = RobotState.CHARGING

    def relocation(self, point, mapName):

        self.goPoint(point)
        logging.info("relocation", self.status)
        self.setActionType(ActionType.RELOCATIONING)
        self.status["mapIdentifier"] = mapName
        time.sleep(2)
        self.idle()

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
        if("库位搬运" in taskName):
            logging.info("库位搬运结束")

    # 转向
    def turn(self, value):
        self.status["currentTheta"] += value

    def switchMap(self, name):
        logging.info("发送命令 切换地图 " + str(name)) 
        self.status["mapIdentifier"] = name
        self.setActionType(ActionType.MAPSWITCHING)
        time.sleep(1)
        self.setActionType(ActionType.IDLE)
    
    def idle(self):
        self.actionType = ActionType.IDLE
        self.robotState = RobotState.IDLE
    
    # 升降
    def lift(self, value, wait):
        logging.info("send lift: " + str(value) + " " + str(wait))
        logging.info("current height: " + str(self.status["currentHeight"]))
        # if(abs(self.status["currentHeight"] - value) <= 0.02):
        #     self.setActionType(ActionType.IDLE)
        #     return
        # if (value == 1):
        #     self.setActionType(ActionType.LIFTING)
        # elif (value == -1):
        #     self.setActionType(ActionType.WAIT_DOWN)
        # self.send_lift(value)
        self.setActionType(ActionType.IDLE)




    def liftByInFork(self, value, wait):
        logging.info("发送命令 升降 " + str(value)) 
        self.status["currentHeight"] = value
         # 必须处于伸出状态才能抬升
        if (self.forkState != ForkState.FORKIN):
            logging.info("not forkout state, can not lift")
            return
        if wait:
            self.setActionType(ActionType.START_WAIT_LIFTING)
            time.sleep(2)
        self.setActionType(ActionType.IDLE)


    # 伸出
    def outFork(self, wait):
        logging.info("发送命令 伸出") 
        if wait:
            self.setActionType(ActionType.START_WAIT_OUTFORK)
            time.sleep(1) 
        self.forkState = ForkState.FORKOUT
        self.setActionType(ActionType.IDLE)

     # 过程伸出
    def outForkByPass(self):
        logging.info("发送命令 过程伸出") 
        time.sleep(1) 
        self.forkState = ForkState.FORKOUT

    def rotate(self, value):
        logging.info("send rotate: " + str(value))
        self.setActionType(ActionType.WAIT_ROTATE)
        time.sleep(2)
        self.setActionType(ActionType.IDLE)

    # 缩回
    def inFork(self, wait):
        logging.info("发送命令 缩回") 
        if wait:
            self.setActionType(ActionType.WAIT_START_INFORK)
            time.sleep(1)
        self.forkState = ForkState.FORKIN
        self.setActionType(ActionType.IDLE)

    def avoid(self, value):
        logging.info("发送命令 设置防撞")
        self.setActionType(ActionType.AVOID)
        time.sleep(2)
        self.setActionType(ActionType.IDLE)


    def speed(self, type, value):
        logging.info("发送命令 设置速度")
        self.setActionType(ActionType.IDLE)
        self.speed = value

    
    def move(self, value):
        logging.info("发送命令 速度 " + str(value)) 


    def reset(self):
        logging.info("发送命令 重置")
        self.init_status()

    def network_fail(self, isFail):
        self.pause(isFail)

    def pause(self, isPause):
        if (isPause):
            self.actionType = ActionType.PAUSED
        else:
            self.actionType = ActionType.IDLE
            self.robotState = RobotState.IDLE

        
    def pick(self,angle):
        logging.info("start pick loop")
        time.sleep(1)
        self.setActionType(ActionType.IDLE)

    def platformOn(self):
        logging.info("发送命令平台开")
        self.setActionType(ActionType.WAIT_JACKING)
        time.sleep(2)
        self.setActionType(ActionType.IDLE)

    def platformOff(self):
        logging.info("发送命令平台关")
        self.setActionType(ActionType.WAIT_JACKING)
        time.sleep(2)
        self.setActionType(ActionType.IDLE)

    def pick_loop(self, angle):
        logging.info("start pick loop")
        # 检测料架
        self.setActionType(ActionType.PICKING)
        time.sleep(1)
        while (self.status["angle"] != angle):
            time.sleep(1)
            if (self.robotState == RobotState.IDLE):
                return
        self.setActionType(ActionType.IDLE)

if __name__ == '__main__':
    agv = Ego500Simulator("dkfjkdf", "192.168.1.103", 9331)
    print(agv.get_status())

     
 
