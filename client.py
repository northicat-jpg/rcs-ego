#!/usr/bin/python
# -*- coding:utf-8 -*-

from stomp_ws.client import Client
import json, logging,traceback,sys,threading,time,os
from config import Config
from version import version
##########
from Ego500 import EGO500
from Ego500Simulator import Ego500Simulator


class RCSClient(object):
    def __init__(self, url, id, secret):
        self.url = url
        self.id = id
        self.secret = secret
        self.stomp = Client(url)
        config = Config()
        self.config = config
        self.poweron = True
        self.dog = True
        t = threading.Thread(target=self.watchdog, name="WatchdogThread")
        t.start()
        if (config.value["type"] == "Ego500Simulator"):
            self.robot = Ego500Simulator(self.id, self, config.value["controller_ip"], config.value["controller_port"], config.value["map"], config.value["initial"])
        elif (config.value["type"] == "Ego500"):
            self.robot = EGO500(self.id, self, config.value["controller_ip"], config.value["controller_port"], config.value["min_height"])
        else:
            pass

    def watchdog(self):
        while True:
            if(not self.dog):
                # 没有喂狗，退出程序，让系统重启
                logging.info("not update watchdog, system exit")
                os._exit(1)
            self.dog = False
            time.sleep(5)

    def handle_routes(self, routes):
        #print(json.loads(frame))
        try:
            points = []
            #print("routes", routes)
            for route in routes:
                point = {}
                point["id"] = int(route["originalId"])
                point["x"] = route["x"]
                point["y"] = route["y"]
                point["theta"] = route["theta"]
                point["kind"] = 1
                # point["qrX"] = route["qrX"]
                # point["qrY"] = route["qrY"]
                # point["qrTheta"] = route["qrTheta"]
                point["height"] = -1
                point["action"] = 6
                point["line"] = 0
                if (route["pathType"]):
                    path_type = int(route["pathType"])
                    # 直线圆弧
                    if ((path_type == 2) or (path_type == 3)):
                        point["line"] = 2
                        point["attrs"] = json.loads(route["pathAttrs"]) 

                points.append(point)
            #print("points", points)
            logging.info("handle route")
            # self.robot.switchMode(0)
            self.robot.route(points)
        except Exception as e:
            logging.info("subscribe_route err" + traceback.format_exc())

    def subscribe_robot_command(self, frame):
        command = json.loads(frame.body)
        logging.info("command: " + str(command))
        # if(command["cmd"])
        cmd = command["cmd"]
        data = None
        # 标志是否等待动作执行完毕，默认要等待
        wait = True 
        if ("data" in command):
            data = command["data"]
            if data is not None:
                if("wait" in data):
                    wait = data["wait"]
        
        # 伸出升降
        if cmd == "lift":
            height = data["height"]
            self.robot.lift(float(height), wait)

        if cmd == "spin":
            angle = data["angle"]
            self.robot.spin(float(angle),wait)

        if cmd == "pickByStep":
            step = data["step"]
            height = data["height"]
            length = data["length"]
            self.robot.pickByStep(step, height, length)

        if cmd == "move":
            speed = data["speed"]
            self.robot.move(float(speed))
        if cmd == "turn":
            direction = data["direction"]
            theta = float(direction) * 3.1415926 / 180
            self.robot.turn(float(theta))
        if cmd == "pause":
            self.robot.pause(True)
        if cmd == "pauseTask":
            self.robot.pauseTask(True)
        if cmd == "continueTask":
            self.robot.pauseTask(False)
        if cmd == "avoid":
            self.robot.avoid(data["value"])
        if cmd == "powerOk":
            self.poweron = False
            logging.info("powerOk: " + str(self.poweron))
        if cmd == "switchMode":
            self.robot.switchMode(data["value"])
        if cmd == "close":
            self.robot.close(data["type"],data["value"])
        if cmd == "speed":
            self.robot.speed(data["value"])
        if cmd == "maxSpeed":
            self.robot.setMaxSpeed(data["value"])
        if cmd == "scanWithOutForking":
            self.robot.scanWithOutForking(False)
        if cmd == "charge":
            self.robot.charge()
        if cmd == "continue":
            self.robot.pause(False)
        if cmd == "warn":
            self.robot.warn(data["type"], data["info"])
        if cmd == "cancel":
            self.robot.cancel()
        if cmd == "idle":
            self.robot.idle()
        if cmd == "checkLoad":
            self.robot.checkLoad()
        if cmd == "qrrun":
            self.robot.qrrun()
        if cmd == "pick":
            self.robot.pick()
        if cmd == "checkpick":
            self.robot.checkpick(data["angle"])
        if cmd == "startTask":
            taskId = data["taskId"]
            taskName = data["taskName"]
            self.robot.startTask(taskId, taskName)
        if cmd == "finshTask":
            taskId = data["taskId"]
            taskName = data["taskName"]
            self.robot.finshTask(taskId, taskName)
        if cmd == "platformOn":
            self.robot.platformOn()
        if cmd == "platformOff":
            self.robot.platformOff()    
        if cmd == "relocation":
            self.poweron = False
            point = data["point"]
            mapName = data["mapName"]
            self.robot.relocation(point, mapName)
            # self.robot.textrelocation()
        if cmd == "initialization":
            point = data["point"]
            self.robot.initialization(point)
        if cmd == "switchArea":
            channel = data["channel"]
            self.robot.switchArea(channel)
        if cmd == "route":
            routes = data["routes"]
            self.handle_routes(routes)
        if cmd == "reset":
            self.robot.reset()
        if cmd == "charge":
            self.robot.charge_cmd("autoCharge")
        if cmd == "uncharge":
            self.robot.charge_cmd("endCharge")
        if cmd == "rotate":
            self.robot.rotate(data["value"])
        if cmd == "jackingRotation":
            self.robot.jackingRotation(data["value"])
        if cmd == "shelvesAdjust":
            self.robot.shelvesAdjust(data["value"])
        if cmd == "changeAvoidancceZone":
            self.robot.changeAvoidanceZone(data["value"],data["type"])
        if cmd == "shieldShelves":
            self.robot.shieldShelves(data["value"])
        if cmd == "changModel":
            self.robot.changeModel(data["value"])

    def network_fail(self):
        logging.info("network fail")
        self.robot.network_fail(True)

    def network_success(self):
        logging.info("network success")
        self.robot.network_fail(False)

    def pause(self):
        logging.info("client pause")
        self.robot.pause(True)

    def pauseTask(self):
        logging.info("client pause")
        self.robot.pauseTask(True)
    
    def normal(self):
        logging.info("client normal")
        self.robot.pauseTask(False)
        
    def continueWork(self):
        logging.info("client continue work")
        self.robot.pause(False)

    def run_pending(self):
        try:
            # 喂狗
            self.dog = True
            # 发布状态
            if (self.config.value["type"] in ["EgoCharger","EgoChargerSimulator", "EgoChargerServer"]):
                self.publish_charger()
                return
            if (self.config.value["type"] == "LifterCP1543"):
                self.publish_lifter()
                return
            else:
                self.publish_status()
        except Exception as e:
            logging.info("publish status err: " + traceback.format_exc())
            sys.exit(1)

    def publish_status(self):
        if self.stomp.connected is True:
            status = self.robot.get_status()
            # logging.info("状态"+status)
            status["poweron"] = self.poweron
            status["version"] = version
            statusJson = json.dumps(status)
            self.stomp.send("/rcs/status", body=statusJson)
            # logging.info("状态获取正常")
        else:
            logging.info("stomp连接失败")


    def publish_message(self, type, content):
        try:
            if self.stomp.connected is True:
                message = {}
                message["id"] = self.id
                message["type"] = type
                message["content"] = content
                sendJson = json.dumps(message)
                self.stomp.send("/rcs/message", body=sendJson)
                logging.info("publish message: " + sendJson)
        except Exception as e:
            logging.info("publish message err: " + traceback.format_exc())

    def connect(self):
        # connect to the endpoint
        try:
            if (not self.stomp.connected):
                headers = {"id": self.id, "secret": self.secret}
                self.stomp.connect(headers=headers, timeout=3000)
                # subscribe channel
                self.stomp.subscribe("/topic/" + self.id + "/command",
                                     callback=self.subscribe_robot_command)
                self.network_success()
        except Exception as e:
            self.stomp.disconnect()
            
            logging.info("连接出错: " + traceback.format_exc())
