#!/usr/bin/python
# -*- coding:utf-8 -*-
import logging
import struct
import util
class Message(object):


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
        
        self.data = util.calc_crc16(data) + data

        return self.data

    def get_data(self):
        return self.data

    def pack_switchMap(self,mapName):
        data = b''
        data += struct.pack("<B", self.cmd)
        data += struct.pack("<B", self.sn)

        data += struct.pack("<H", 0x330)
        data += struct.pack("<H", 0x10)
        data += struct.pack('<16s', mapName.encode())

        self.data = util.calc_crc16(data) + data
        return self.data

    def pack_switchMap_point(self,point):
        data = b''
        data += struct.pack("<B", self.cmd)
        data += struct.pack("<B", self.sn)

        # x y theta
        data += struct.pack('<H', 0xf0)
        data += struct.pack('<H', 0x0c)
        data += struct.pack('<f', point["x"])
        data += struct.pack('<f', point["y"])
        data += struct.pack('<f', point["theta"])

        self.data = util.calc_crc16(data) + data
        return self.data

    def pack_switchMap_map(self,name):
        data = b''
        data += struct.pack("<B", self.cmd)
        data += struct.pack("<B", self.sn)

        data += struct.pack("<H", 0x330)
        data += struct.pack("<H", 0x10)
        data += struct.pack('<16s', name.encode())

        self.data = util.calc_crc16(data) + data
        return self.data
    
    def pack_trigger_event(self,event):
        data = b''
        data += struct.pack("<B", self.cmd)
        data += struct.pack("<B", self.sn)

        data += struct.pack("<H", 0x2b0)
        data += struct.pack("<H", 0x10)
        data += struct.pack('<16s', event.encode())

        self.data = util.calc_crc16(data) + data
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


    def pack_float(self, val):
        data = b''
        data += struct.pack("<B", self.cmd)
        data += struct.pack("<B", self.sn)
        data += struct.pack("<H", self.adr)
        data += struct.pack("<H", self.length)
        data += struct.pack('<f', val)
        
        self.data = util.calc_crc16(data) + data
        return self.data
    
    # 4 位
    def pack_int(self, val):
        data = b''
        data += struct.pack("<B", self.cmd)
        data += struct.pack("<B", self.sn)
        data += struct.pack("<H", self.adr)
        data += struct.pack("<H", self.length)
        data += struct.pack('<i', val)
        
        self.data = util.calc_crc16(data) + data
        return self.data

    def pack_string(self, val):
        data = b''
        data += struct.pack("<B", self.cmd)
        data += struct.pack("<B", self.sn)
        data += struct.pack("<H", self.adr)
        data += struct.pack("<H", 0x10)
        data += struct.pack('<16s', val.encode())
        self.data = util.calc_crc16(data) + data
        return self.data


    def pack_point(self, kind, point, seq, total):
        data = b''
        # print("pack point " +  str(point))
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
        data += struct.pack('<B', point["action"]) # 动作编号   6 无动作
        # 坐标/高度
        data += struct.pack("<H", 0x260)

        data += struct.pack("<H", 0x10)
        data += struct.pack('<f', point["x"])
        data += struct.pack('<f', point["y"])
        data += struct.pack('<f', point["theta"])
        data += struct.pack('<f', point["height"])

        # 触发事件
        data += struct.pack("<H", 0x290)
        data += struct.pack("<H", 0x10)
        data += struct.pack('<16s', '\0'.encode())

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

        
        self.data = util.calc_crc16(data) + data
        return self.data

    def pack_unsignedchar(self, val):
        data = b''
        data += struct.pack("<B", self.cmd)
        data += struct.pack("<B", self.sn)
        data += struct.pack("<H", self.adr)
        data += struct.pack("<H", self.length)
        data += struct.pack('<B', val)
        
        self.data =util.calc_crc16(data) + data
        return self.data
    
    def pack_relocation_map(self,name):
        data = b''
        data += struct.pack("<B", self.cmd)
        data += struct.pack("<B", self.sn)

        data += struct.pack("<H", 0x330)
        data += struct.pack("<H", 0x10)
        data += struct.pack('<16s', name.encode())

        self.data = util.calc_crc16(data) + data
        return self.data

    #　1个字节
    def pack_signedchar(self, val):
        data = b''
        data += struct.pack("<B", self.cmd)
        data += struct.pack("<B", self.sn)
        data += struct.pack("<H", self.adr)
        data += struct.pack("<H", self.length)
        data += struct.pack('<b', val)
        
        self.data =util.calc_crc16(data) + data
        return self.data

    def pack_relocation_point(self, point):
        data = b''
        data += struct.pack("<B", self.cmd)
        data += struct.pack("<B", self.sn)

        # x y theta
        data += struct.pack('<H', 0xf0)
        data += struct.pack('<H', 0x0c)
        data += struct.pack('<f', point["x"])
        data += struct.pack('<f', point["y"])
        data += struct.pack('<f', point["theta"])

        self.data = util.calc_crc16(data) + data
        return self.data
    
    def pack_initialization_point(self,point):
        data = b''
        data += struct.pack("<B", self.cmd)
        data += struct.pack("<B", self.sn)

        # x y theta
        data += struct.pack('<H', 0x13f0)
        data += struct.pack('<H', 0x0c)
        data += struct.pack('<f', point["x"])
        data += struct.pack('<f', point["y"])
        data += struct.pack('<f', point["theta"])

        self.data = util.calc_crc16(data) + data
        return self.data

    def pack_change_avoidance(self,value):
        data = b''
        data += struct.pack("<B", self.cmd)
        data += struct.pack("<B", self.sn)

        data += struct.pack('<H', 0xc08)
        data += struct.pack('<H', 0x04)
        data += struct.pack('<b', value[0])
        data += struct.pack('<b', value[1])
        data += struct.pack('<b', value[2])
        data += struct.pack('<b', value[3])

        self.data = util.calc_crc16(data) + data
        logging.info(self.data.hex())
        return self.data

    def pack_shield_shelves(self,value):
        data = b''
        data += struct.pack("<B", self.cmd)
        data += struct.pack("<B", self.sn)

        data += struct.pack('<H', 0xc00)
        data += struct.pack('<H', 0x08)
        data += struct.pack('<b', value[0])
        data += struct.pack('<b', value[1])
        data += struct.pack('<b', value[2])
        data += struct.pack('<b', value[3])
        data += struct.pack('<b', value[4])
        data += struct.pack('<b', value[5])
        data += struct.pack('<b', value[6])
        data += struct.pack('<b', value[7])

        self.data = util.calc_crc16(data) + data
        logging.info(self.data.hex())
        return self.data


    def pack_scan(self):
        data = b''
        data += struct.pack("<B", self.cmd)
        data += struct.pack("<B", self.sn)

        
        data += struct.pack("<H", 0x950)
        data += struct.pack("<H", 0x20)
        data += struct.pack('<32s', ''.encode())

        data += struct.pack("<H", 0x900)
        data += struct.pack("<H", 0x10)
        data += struct.pack('<16s', 'start'.encode())

        self.data = util.calc_crc16(data) + data
        return self.data

    def pack_sound(self, name):
        data = b''
        data += struct.pack("<B", self.cmd)
        data += struct.pack("<B", self.sn)

        
        data += struct.pack("<H", 0x350)
        data += struct.pack("<H", 0x10)
        data += struct.pack('<16s', name.encode())

        self.data = util.calc_crc16(data) + data
        return self.data

    def pack_chargeCmd(self, cmd):
        data = b''
        data += struct.pack("<B", self.cmd)
        data += struct.pack("<B", self.sn)

        data += struct.pack("<H", 0x8080)
        data += struct.pack("<H", 0x10)
        data += struct.pack('<16s', cmd.encode())

        
        self.data =util.calc_crc16(data) + data
        return self.data
    
    def pack_status31(self):
        data = b''
        data += struct.pack("<B", self.cmd)
        data += struct.pack("<B", self.sn)
 
        # x y theta
        data += struct.pack("<H", 0x100)
        # data += struct.pack("<H", 0x800)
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
        # data += struct.pack("<H", 0x812)
        data += struct.pack("<H", 0x0f)

        data += struct.pack("<H", 0x340)
        data += struct.pack("<H", 0x01)

        # 初始位置坐标
        data += struct.pack("<H", 0xf0)
        data += struct.pack("<H", 0x0c)

        # 交通管制
        data += struct.pack("<H", 0x231)
        data += struct.pack("<H", 0x01)

        # 条码
        data += struct.pack("<H", 0x950)
        data += struct.pack("<H", 0x20)

        # 实时最大速度
        data += struct.pack("<H", 0x22c)
        data += struct.pack("<H", 0x04)

        # 默认最大速度
        data += struct.pack("<H", 0x220)
        data += struct.pack("<H", 0x04)

        # 智能高度
        data += struct.pack("<H", 0xa00)
        data += struct.pack("<H", 0x04)

        # 打开托盘识别
        data += struct.pack("<H", 0xa10)
        data += struct.pack("<H", 0x01)

        # 是否脱轨
        data += struct.pack("<H", 0xa10)
        data += struct.pack("<H", 0x01)

        # 反射板数量
        data += struct.pack("<H", 0x20a8)
        data += struct.pack("<H", 0x04)

        # 地图层
        data += struct.pack("<H", 0x20ac)
        data += struct.pack("<H", 0x04)

        # speed yaw height
        data += struct.pack("<H", 0x20)
        data += struct.pack("<H", 0x0c)

        # currentHeight
        data += struct.pack("<H", 0x690)
        data += struct.pack("<H", 0x04)

        # 反馈旋转角度
        # data += struct.pack("<H", 0x694)
        # data += struct.pack("<H", 0x04)

        # 读码
        data += struct.pack("<H", 0x190)
        data += struct.pack("<H", 0x04)

         # 读取型号
        data += struct.pack("<H", 0x11)
        data += struct.pack("<H", 0x01)

        # 反馈旋转角度
        data += struct.pack("<H", 0x694)
        data += struct.pack("<H", 0x04)

        # 急停标志
        data += struct.pack("<H", 0x150)
        data += struct.pack("<H", 0x01)

        # 碰撞防撞
        data += struct.pack("<H", 0x151)
        data += struct.pack("<H", 0x01)

        # 激光防撞
        data += struct.pack("<H", 0x152)
        data += struct.pack("<H", 0x01)

        # 充电电流
        data += struct.pack("<H", 0x80)
        data += struct.pack("<H", 0x04)

        # #二维码导航下 x y theta
        # data += struct.pack("<H", 0x800)
        # data += struct.pack("<H", 0x0c)
        #
        # #二维码导航下的当前地图名称
        # data += struct.pack("<H", 0x812)
        # data += struct.pack("<H", 0x0f)




        # print(data)
        self.data =util.calc_crc16(data) + data
        return self.data

    def pack_status32(self):
        data = b''
        data += struct.pack("<B", self.cmd)
        data += struct.pack("<B", self.sn)
 
        # speed yaw height
        data += struct.pack("<H", 0x180)
        data += struct.pack("<H", 0x0c)

        # 电压
        data += struct.pack("<H", 0x1dc)
        data += struct.pack("<H", 0x04)

        # 电量百分比
        data += struct.pack("<H", 0x1d0)
        data += struct.pack("<H", 0x01)

        # 模式: 0 校准模式 1 手动模式 2 自动模式 3 错误模式
        data += struct.pack("<H", 0x160)
        data += struct.pack("<H", 0x01)

        # 控制板标志
        data += struct.pack("<H", 0x164)
        data += struct.pack("<H", 0x04)

        # 防撞标志
        data += struct.pack("<H", 0x168)
        data += struct.pack("<H", 0x04)

        # 屏蔽激光
        data += struct.pack("<H", 0x170)
        data += struct.pack("<H", 0x01)

        # 屏蔽叉臂
        data += struct.pack("<H", 0x171)
        data += struct.pack("<H", 0x01)

        # 屏蔽防撞
        data += struct.pack("<H", 0x172)
        data += struct.pack("<H", 0x01)

        # 屏蔽挡板
        data += struct.pack("<H", 0x173)
        data += struct.pack("<H", 0x01)

        # 关闭激光
        data += struct.pack("<H", 0x178)
        data += struct.pack("<H", 0x01)

        # 关闭叉臂
        data += struct.pack("<H", 0x179)
        data += struct.pack("<H", 0x01)

        # 关闭防撞
        data += struct.pack("<H", 0x17a)
        data += struct.pack("<H", 0x01)

        # 关闭挡板
        data += struct.pack("<H", 0x17b)
        data += struct.pack("<H", 0x01)

        # 当前切换通道
        data += struct.pack("<H", 0x1cc)
        data += struct.pack("<H", 0x01)

        # 用户通道
        data += struct.pack("<H", 0x1cd)
        data += struct.pack("<H", 0x01)

        # Input IO 11 按钮1
        data += struct.pack("<H", 0x5b)
        data += struct.pack("<H", 0x01)

        # Input IO 12 按钮2
        data += struct.pack("<H", 0x5c)
        data += struct.pack("<H", 0x01)

        # # Input IO 00
        # data += struct.pack("<H", 0x50)
        # data += struct.pack("<H", 0x01)

        # # Input IO 01
        # data += struct.pack("<H", 0x51)
        # data += struct.pack("<H", 0x01)

        # # Input IO 02
        # data += struct.pack("<H", 0x52)
        # data += struct.pack("<H", 0x01)

        # # Input IO 03
        # data += struct.pack("<H", 0x53)
        # data += struct.pack("<H", 0x01)

        # # Input IO 04
        # data += struct.pack("<H", 0x54)
        # data += struct.pack("<H", 0x01)

        # # Input IO 05
        # data += struct.pack("<H", 0x55)
        # data += struct.pack("<H", 0x01)

        # # Input IO 06
        # data += struct.pack("<H", 0x56)
        # data += struct.pack("<H", 0x01)

        # # Input IO 07
        # data += struct.pack("<H", 0x57)
        # data += struct.pack("<H", 0x01)

        # # Input IO 08
        # data += struct.pack("<H", 0x58)
        # data += struct.pack("<H", 0x01)

        # # Input IO 09
        # data += struct.pack("<H", 0x59)
        # data += struct.pack("<H", 0x01)

        # # Input IO 10
        # data += struct.pack("<H", 0x5a)
        # data += struct.pack("<H", 0x01)



        # # Input IO 13
        # data += struct.pack("<H", 0x5d)
        # data += struct.pack("<H", 0x01)

        # # Input IO 14
        # data += struct.pack("<H", 0x5e)
        # data += struct.pack("<H", 0x01)

        # # Input IO 15
        # data += struct.pack("<H", 0x5f)
        # data += struct.pack("<H", 0x01)

        
        self.data =util.calc_crc16(data) + data
        return self.data

    def pack_charger_status(self):
        data = b''
        data += struct.pack("<B", self.cmd)
        data += struct.pack("<B", self.sn)

        # 超时时间
        data += struct.pack("<H", 0x8010)
        data += struct.pack("<H", 0x04)

        # 伸缩距离
        data += struct.pack("<H", 0x8018)
        data += struct.pack("<H", 0x04)

        # 当前动作
        data += struct.pack("<H", 0x8030)
        data += struct.pack("<H", 0x01)

        # 伸缩状态
        data += struct.pack("<H", 0x8031)
        data += struct.pack("<H", 0x01)
 
        # 充电电压
        data += struct.pack("<H", 0x8040)
        data += struct.pack("<H", 0x04)

        # 充电电量
        data += struct.pack("<H", 0x8044)
        data += struct.pack("<H", 0x04)

        # 充电电流
        data += struct.pack("<H", 0x8048)
        data += struct.pack("<H", 0x04)

        # 电池温度
        data += struct.pack("<H", 0x804c)
        data += struct.pack("<H", 0x04)

        # 伸出到位时间
        data += struct.pack("<H", 0x8050)
        data += struct.pack("<H", 0x04)

        # 充电时间
        data += struct.pack("<H", 0x8054)
        data += struct.pack("<H", 0x04)

        # 到位伸出距离
        data += struct.pack("<H", 0x8058)
        data += struct.pack("<H", 0x04)

        # 当前充电时间
        data += struct.pack("<H", 0x8060)
        data += struct.pack("<H", 0x04)

        self.data =util.calc_crc16(data) + data
        return self.data

class ReadChargerStatus(Message):
    def __init__(self, sn):
        Message.__init__(self, 0x01, sn, None, None)
        self.pack_charger_status()

class ReadStatus31(Message):
    def __init__(self, sn):
        Message.__init__(self, 0x01, sn, None, None)
        self.pack_status31()

class ReadStatus32(Message):
    def __init__(self, sn):
        Message.__init__(self, 0x01, sn, None, None)
        self.pack_status32()

class ReadMessage(Message):
    def __init__(self, sn, adr, length):
        Message.__init__(self, 0x01, sn, adr, length)

class WriteMessage(Message):
    def __init__(self, sn, adr, length):
        Message.__init__(self, 0x02, sn, adr, length)