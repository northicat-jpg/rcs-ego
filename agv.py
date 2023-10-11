#!/usr/bin/python
# -*- coding:utf-8 -*-

import socket
import struct
import time,sys
from crccheck.crc import Crc16X25
from config import Config
import copy
import logging


class Message(object):
    # CRC16-X25
    def crc16(self, data):
        crcinst = Crc16X25()
        crcinst.process(data)
        self.crc16 = crcinst.finalbytes()

    def __init__(self, cmd, sn, adr, length):
        self.cmd = cmd
        self.sn = sn
        self.adr = adr
        self.length = length
    
    def pack(self):
        data = b''
        data += struct.pack("<B", self.cmd)
        data += struct.pack("<B", self.sn)
        data += struct.pack("<H", self.adr)
        data += struct.pack("<H", self.length)
        self.crc16(data)
        self.data = self.crc16 + data

        return self.data

    def get_data(self):
        return self.data

    def pack_float(self, val):
        data = b''
        data += struct.pack("<B", self.cmd)
        data += struct.pack("<B", self.sn)
        data += struct.pack("<H", self.adr)
        data += struct.pack("<H", self.length)
        data += struct.pack('<f', val)
        self.crc16(data)
        self.data =  self.crc16 + data
        return self.data

    def pack_int(self, val):
        data = b''
        data += struct.pack("<B", self.cmd)
        data += struct.pack("<B", self.sn)
        data += struct.pack("<H", self.adr)
        data += struct.pack("<H", self.length)
        data += struct.pack('<i', val)
        self.crc16(data)
        self.data =  self.crc16 + data
        return self.data

    def pack_point(self, kind, point, seq, total):
        data = b''
        print("pack point " +  str(point))
        data += struct.pack("<B", self.cmd)
        data += struct.pack("<B", self.sn)
        # 节点编号
        data += struct.pack("<H", 0x24c)
        data += struct.pack("<H", 0x04)
        data += struct.pack('<I', point["id"])
        # 地图层,节点属性，动作编号
        data += struct.pack("<H", 0x255)
        data += struct.pack("<H", 0x03)
        data += struct.pack('<B', 0x0)
        data += struct.pack('<B', kind)  # 节点属性 0 起始点 1 过程点 2 暂停点 3 结束点
        data += struct.pack('<B', point["action"]) # 动作编号 0 无动作 1 开始升降 2 结束升降 3 静止升降 4 开始动作 5 结束动作 6 静止动作
        # 坐标/高度
        data += struct.pack("<H", 0x260)
        data += struct.pack("<H", 0x10)
        data += struct.pack('<f', point["x"])
        data += struct.pack('<f', point["y"])
        data += struct.pack('<f', point["theta"])
        data += struct.pack('<f', point["height"])

        # 小地牛升降
        if (point["action"] == 5):
            data += struct.pack("<H", 0x2f0)
            data += struct.pack("<H", 0x10)
            if(point["height"] > 0.01):
                data += struct.pack('<16s', b'upfork.lua')
            else:
                data += struct.pack('<16s', b'downfork.lua')
        # 路线类型
        data += struct.pack("<H", 0x253)
        data += struct.pack("<H", 0x01)
        data += struct.pack('<B', point["line"])

        # 直线曲线 半径中间点
        if (point["line"] == 2):
            data += struct.pack("<H", 0x2e0)
            data += struct.pack("<H", 0x04)
            data += struct.pack('<f', point["attrs"]["x"])
            data += struct.pack("<H", 0x2e4)
            data += struct.pack("<H", 0x0c)
            data += struct.pack('<f', point["attrs"]["x"])
            data += struct.pack('<f', point["attrs"]["y"])
            data += struct.pack('<f', point["attrs"]["theta"])
        
        # 路径编号，通信编号
        data += struct.pack("<H", 0x251)
        data += struct.pack("<H", 0x02)
        data += struct.pack('<B', seq)
        data += struct.pack('<B', total)

        self.crc16(data)
        self.data =  self.crc16 + data
        return self.data

    def pack_unsignedchar(self, val):
        data = b''
        data += struct.pack("<B", self.cmd)
        data += struct.pack("<B", self.sn)
        data += struct.pack("<H", self.adr)
        data += struct.pack("<H", self.length)
        data += struct.pack('<B', val)
        self.crc16(data)
        self.data = self.crc16 + data
        return self.data

    def pack_location(self, point):
        data = b''
        data += struct.pack("<B", self.cmd)
        data += struct.pack("<B", self.sn)

        # x y theta
        data += struct.pack('<H', 0xf0)
        data += struct.pack('<H', 0x0c)
        data += struct.pack('<f', point["x"])
        data += struct.pack('<f', point["y"])
        data += struct.pack('<f', point["theta"])

        self.crc16(data)
        self.data = self.crc16 + data
        return self.data
    
    def pack_status(self):
        data = b''
        data += struct.pack("<B", self.cmd)
        data += struct.pack("<B", self.sn)
 
        # x y theta
        data += struct.pack("<H", 0x100)
        data += struct.pack("<H", 0x0c)

        # speed yaw height
        data += struct.pack("<H", 0x50)
        data += struct.pack("<H", 0x0c)
        
        # 电压
        data += struct.pack("<H", 0x38)
        data += struct.pack("<H", 0x04)

        # 电量百分比
        data += struct.pack("<H", 0x3f)
        data += struct.pack("<H", 0x01)

        # 状态: 255 从正常到空闲 0 是异常到空闲 1 生成路线中 2是运行状态
        data += struct.pack("<H", 0x211)
        data += struct.pack("<H", 0x01)

        # 模式: 0 校准模式 1 手动模式 2 自动模式 3 错误模式
        data += struct.pack("<H", 0x3c)
        data += struct.pack("<H", 0x01)

        # 控制板基本信息: 包含防撞等
        data += struct.pack("<H", 0x30)
        data += struct.pack("<H", 0x04)

        # SLAM匹配
        data += struct.pack("<H", 0x2054)
        data += struct.pack("<H", 0x10)

        # 地图名称 15长度
        data += struct.pack("<H", 0x320)
        data += struct.pack("<H", 0x0f)

        self.crc16(data)
        self.data = self.crc16 + data
        return self.data

class ReadStatus(Message):
    def __init__(self, sn):
        Message.__init__(self, 0x01, sn, None, None)
        self.pack_status()

class ReadMessage(Message):
    def __init__(self, sn, adr, length):
        Message.__init__(self, 0x01, sn, adr, length)

class WriteMessage(Message):
    def __init__(self, sn, adr, length):
        Message.__init__(self, 0x02, sn, adr, length)

class AGV(object):

    def __init__(self, id, ip="192.168.31.8", port=9331, type="fork"):
        self.ip = ip
        self.port = port
        self.type = type
        self.id = id
        self.target = (self.ip, self.port)
        self.status = {"id": self.id, "state":0, "online":True, "energyLevel":0, "currentSpeed":0}
        self.sn = 0x00
        self.point_total = 0x00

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
        msg = ReadStatus(sn)
        self.send_status(msg)

    def read_float(self, data, start):
        adr = data[start:start+2]
        length = data[start+2:start+4]
        value = data[start+4:start+8]
        val  = struct.unpack('<f',value)[0]
        return val

    def read_byte(self, data, start):
        adr = data[start:start+2]
        length = data[start+2:start+4]
        value = data[start+4:start+5]
        val  = struct.unpack('<B',value)[0]
        return val

    def read_uint32(self, data, start):
        adr = data[start:start+2]
        length = data[start+2:start+4]
        value = data[start+4:start+8]
        val  = struct.unpack('<I',value)[0]
        return val
    
    def read_str(self, data, start):
        adr = data[start:start+2]
        length = data[start+2:start+4]
        value = data[start+4:start+19]
        identifier = ''
        for item in value:
            if (int(item) > 0):
                identifier = identifier + chr(item)
            else:
                break
        return identifier

    # 返回value第num位的二进制值   
    def get_mask_binary(self, value, num):
        mask = pow(2,num)
        return (value & mask) >> num

    # 请求状态
    def send_status(self, msg):
        message = msg.get_data()
        logging.info("状态查询 " + message.hex(" "))
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.sendto(message, self.target)
            s.settimeout(0.5) # 必须远小于1s的状态更新周期
            data, server_addr = s.recvfrom(1024)
            logging.info("状态返回 " + data.hex(" ")) # python3.8以上才支持hex()函数里有参数
            # 解析返回值
            self.status["currentX"] = self.read_float(data, 4)
            self.status["currentY"] = self.read_float(data, 8)
            self.status["currentTheta"] = self.read_float(data, 12) 
            #####
            self.status["currentSpeed"] = self.read_float(data, 20) # speed
            self.status["currentYaw"] = self.read_float(data, 24) # yaw   
            self.status["currentHeight"] = self.read_float(data, 28) # height
            ######
            self.status["energyVoltage"] = self.read_float(data, 36) # voltage 
            self.status["energyLevel"] = self.read_byte(data, 44)
            # 电量出现为0的情况，说明不支持电量获取，直接设置为100% 
            if(self.status["energyLevel"] < 0.001):
                self.status["energyLevel"] = 100
            
            state = self.read_byte(data, 49) # 255 空闲 1 运行中
            mode = self.read_byte(data, 54) # 0 校准模式 1 手动模式 2 自动模式 3 错误模式
            avoid = self.read_uint32(data, 59)
            ##### SLAM 匹配
            self.status["laserBeams"] = self.read_float(data, 67)
            self.status["laserScan"] = self.read_float(data, 71)
            self.status["laserNone"] = self.read_float(data, 75)
            self.status["matchScore"] = self.read_float(data, 79)

            ##### 地图名称
            self.status["mapIdentifier"] = self.read_str(data, 87)

            # 0 未知 1 空闲 2 运行
            if (state == 255) or (state == 0):
                if (mode == 2): # 自动模式才是空闲
                    self.status["state"] = 1
                else: # 其他模式空闲为其他
                    self.status["state"] = 5 
            elif (state == 1) or (state == 2):
                self.status["state"] = 2
            else:
                logging.info("返回未知状态 => " + str(state))
                self.status["state"] = 0
            
            # 手自动模式
            if (mode == 3):
                self.status["state"] = 4 # 故障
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

            # 防撞信息
            self.status["mechanicalAvoid"] = self.get_mask_binary(avoid, 17) == 1
            self.status["laserAvoid"] = self.get_mask_binary(avoid, 18) == 1
            self.status["armAvoid"] = self.get_mask_binary(avoid, 19) == 1 
            self.status["plateAvoid"] = self.get_mask_binary(avoid, 20) == 1

        return self.status

    ##############################################################
    # 重定位
    def relocation(self, point):
        self.send_loaction(point)
        self.start_reloaction()

    def send_loaction(self, point):
        sn = self.get_sn()
        msg = WriteMessage(sn,None, None)
        msg.pack_location(point)
        self.send(msg)
        logging.info("成功发送重定位点 " + str(point))

    # 开始重定位
    def start_reloaction(self):
        sn = self.get_sn()
        msg = WriteMessage(sn, 0xe0, 0x01)
        msg.pack_unsignedchar(0x01)
        self.send(msg)
        
    ###################################################################
    # 移动
    def route(self, points):
        #print("move ", points)
        endIndex = len(points)-1
        points[0]["kind"] = 0 # 起始点
        points[endIndex]["kind"] = 3 # 结束点
        points_copy = points.copy() # 浅复制
        for i in range(1, endIndex):
            # if (points_copy[i]["action"] == 2):
            # 无动作 过程点
            action =  points_copy[i]["action"]   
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
            self.write_point(points[j]["kind"], points[j], j)
    
        # 开始移动
        self.write_start()
        
    # kind: 点类型 0 起始点 1 过程点 2暂停点 3 结束点
    # point: 点信息
    # seq: 点在路线里的顺序
    def write_point(self, kind, point, seq):
        sn = self.get_sn()
        total = self.get_point_total()
        msg = WriteMessage(sn,None, None)
        msg.pack_point(kind, point, seq, total)
        self.send(msg)

    # 开始移动
    def write_start(self):
        sn = self.get_sn()
        msg = WriteMessage(sn, 0x250, 0x01)
        msg.pack_unsignedchar(0x02)
        self.send(msg)
    
    # 升降
    def lift(self, value):
        logging.info("发送命令 升降 " + str(value)) 
        logging.info(str(self.type))
        sn = self.get_sn()
        if(self.type == "mini"):
            msg = WriteMessage(sn, 0x170, 0x04)
            if(value > 0.01):
                msg.pack_int(1)
            else:
                msg.pack_int(-1) 
        else:
            msg = WriteMessage(sn, 0x240, 0x04)
            msg.pack_float(value)
        self.send(msg)

    # 转向
    def turn(self, value):
        logging.info("发送命令 转向 " + str(value)) 
        sn = self.get_sn()
        msg = WriteMessage(sn, 0x44, 0x04)
        msg.pack_float(value)
        self.send(msg)
    
    def move(self, value):
        logging.info("发送命令 速度 " + str(value)) 
        sn = self.get_sn()
        msg = WriteMessage(sn, 0x40, 0x04)
        msg.pack_float(value)
        self.send(msg)

    def reset(self):
        logging.info("发送命令 手动模式")
        sn = self.get_sn()
        msg = WriteMessage(sn, 0x3c, 0x01)
        msg.pack_unsignedchar(0x01)
        self.send(msg)

    def pause(self, isPause):
        sn = self.get_sn()
        msg = WriteMessage(sn, 0x231, 0x01)
        if (isPause):
            msg.pack_unsignedchar(0x00)
        else:
            msg.pack_unsignedchar(0x01)
        self.send(msg)
      
    # 发送
    def send(self, msg):
        # 发送失败,循环重发
        while(not self.raw_send(msg)):
            pass

    def raw_send(self, msg):
        try:
            message = msg.get_data()
            logging.info("发送指令 " + message.hex(" "))
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.sendto(message, self.target)
                s.settimeout(0.5)
                data, server_addr = s.recvfrom(1024)
                logging.info("指令回复 " + data.hex(" "))
                # for read test
                # for i in range(1, 5):
                #     print(str(i) + " " +  str(self.read_float(data, 4*i)))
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

    agv = AGV("dkfjkdf",ip="192.168.31.8")
    logging.info("haha")
    #agv.read_test()
    #agv.relocation(point01)
    #print(agv.get_status())
    point01 = {
        "id":1,
        "x":4.53167,
        "y":-0.9,
        "theta": 3.14,
        "height":-1,
        "line":0,
        "action":6 
    }
    

    point02 = {
        "id":2,
        "x":0.5,
        "y":-0.9,
        "theta": 3.14,
        "height":0,
        "line":0,
        "action":6
    }
    #agv.relocation(point02)


    point03 = {
        "id":3,
        "x":-2,
        "y":-0.9,
        "theta": 3.14,
        "height":0.5,
        "line":0,
        # "attrs": {
        #     "theta": -1.576290011405945,
        #     "x": -3.4944268444567106,
        #     "y": -2.383874308080575
        # },
        "action":2
    }

    point031 = {
        "id":3,
        "x":-2,
        "y":-0.9,
        "theta": 3.14,
        "height":0.5,
        "line":0,
        # "attrs": {
        #     "theta": -1.576290011405945,
        #     "x": -3.4944268444567106,
        #     "y": -2.383874308080575
        # },
        "action":6
    }

    point04 = {
        "id":4,
        "x":-3.5,
        "y":-3.398329973220825,
        "theta": -1.5762900114059448,
        "height":0.5,
        "line":2,
        #       "attrs": {
        #     "theta": -1.576290011405945,
        #     "x": -3.4944268444567106,
        #     "y": -2.383874308080575
        # },
        "action":6
    }

    point041 = {
        "id":4,
        "x":-3.5,
        "y":-3.398329973220825,
        "theta": -1.5762900114059448,
        "height":0.5,
        "line":2,
        #       "attrs": {
        #     "theta": -1.576290011405945,
        #     "x": -3.4944268444567106,
        #     "y": -2.383874308080575
        # },
        "action":2
    }

    point042 = {
        "id":4,
        "x":-3.5,
        "y":-3.398329973220825,
        "theta": -1.5762900114059448,
        "height":0.5,
        "line":2,
        #       "attrs": {
        #     "theta": -1.576290011405945,
        #     "x": -3.4944268444567106,
        #     "y": -2.383874308080575
        # },
        "action":6
    }

    points = [point01, point041]
    #points = [point04, point03, point02, point01]
    #points = [point01, point02, point03, point031, point04, point041, point042]
    #points = [point01, point02, point03]
    #points = [point03, point02, point01]
    agv.route(points)
    #agv.move(points)
    # # agv.write_pickup(0x02, 0.5)

     
 
