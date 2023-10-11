#!/usr/bin/python
# -*- coding:utf-8 -*-

import json
import os

CONFIG_PATH = os.path.abspath(os.path.dirname('__file__')) + "/config.json"

class Config():
    def __init__(self):
        self.config_path = os.path.join(os.path.dirname('__file__'), CONFIG_PATH)
        self._load()

    def save(self):
         with open(self.config_path, 'w') as file:
            str = json.dumps(self.value)
            file.write(str)

    def _load(self):
        try:
            with open(self.config_path, 'r+') as file:
                content = file.read()
                self.value = json.loads(content)
        except Exception as e:
            print("read config error: " + str(e))
            self.value = {}


if __name__ == "__main__":
    config = Config()
    print(config.value)
    # config.value = {
    #     "haha":"kjdf"
    # }
    # config.save()