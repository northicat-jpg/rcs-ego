#!/usr/bin/python
# -*- coding:utf-8 -*-

import logging
from logging.handlers import TimedRotatingFileHandler
import json,datetime,io
import time,sys
import traceback
from client import RCSClient
from config import Config

def beijing(sec, what):
    beijing_time = datetime.datetime.now() + datetime.timedelta(hours=8)
    return beijing_time.timetuple()

if __name__ == '__main__':
    logging.Formatter.converter = beijing
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    logging_fmt = '%(asctime)s - %(levelname)s: %(message)s'
    formatter = logging.Formatter(logging_fmt)
    # 创建TimedRotatingFileHandler对象
    logging_file_handler = TimedRotatingFileHandler(filename="RCSClient.log", encoding="utf-8", when="D", interval=1,backupCount=10)
    logging_file_handler.setFormatter(formatter)
    logging.basicConfig(format=logging_fmt, level=logging.INFO)
    logging = logging.getLogger()
    logging.addHandler(logging_file_handler)
    logging.info("================== Start working=========================")
    # 读取配置文件，显示配置信息，以供进行检查校验
    config = Config()
    logging.info("================== Robot to RCS =========================")
    logging.info("RCS Server: " + config.value["rcs"])
    logging.info("Robot Name: " + config.value["name"])
    logging.info("Robot Type: " + config.value["type"])
    logging.info("Robot ID: " + config.value["id"])    
    logging.info("Robot Secret: " + config.value["secret"])
    # logging.info("Robot MinHeight: " + str(config.value["min_height"]))
    # 启动客户端程序
    rcs_client = RCSClient(config.value["rcs"], config.value["id"], config.value["secret"])
    count = 5
    while True:
        # 5s check connect status
        try:
            # logging.info(count)
            if count == 5:
                # logging.info("start reconnect")
                rcs_client.connect()
                count = 0
            count = count + 1
            # 
            rcs_client.run_pending()
            time.sleep(0.6)
        except Exception as e:
            time.sleep(1)
            logging.info("Connect Error Robot Pause: " + str(e))
            rcs_client.network_fail()
