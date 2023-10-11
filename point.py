
#!/usr/bin/python
# -*- coding:utf-8 -*-

class Point(object):
    def __init__(self, name, x, y, theta):
        self.name = name
        self.x = x
        self.y = y
        self.theta = theta

    def get_x(self):
        return self.x
    
    def get_y(self):
        return self.y
    
    def get_name(self):
        return self.name

    def get_theta(self):
        return self.theta

    