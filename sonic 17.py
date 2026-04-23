from time import sleep
import pyautogui as pag
import os, time, sys
try: 
    import numpy as np
    import cv2
except: 
    os.system("pip install cv2")
    os.system("pip install numpy")
    os.system("pip install opencv-python")
import numpy as np
import cv2

class ADB:
    def scroll(self,x1,y1,x2,y2):
        os.system(f"adb -s {self.handle} shell input swipe {x1} {y1} {x2} {y2}")
    def write(self,value):
        os.system(f"adb -s {self.handle} shell input text {value}")
    def key(self,x):
        os.system(f"adb -s {self.handle} shell input keyevent {x}")
    def __init__(self,handle):
        self.handle = handle
    def screen_capture(self,name):
        os.system(f"adb -s {self.handle} exec-out screencap -p > {name}.png ")
    def click(self,x,y):
        os.system(f"adb -s {self.handle} shell input tap {x} {y}")
    def find(self,img='',template_pic_name=False,threshold=0.99):
        if template_pic_name == False:
            self.screen_capture(self.handle)
            template_pic_name = self.handle+'.png'
        else:
            self.screen_capture(template_pic_name)
        img = cv2.imread(img)
        img2 = cv2.imread(template_pic_name)
        result = cv2.matchTemplate(img,img2,cv2.TM_CCOEFF_NORMED)
        loc = np.where(result >= threshold)
        test_data = list(zip(*loc[::-1]))
        return test_data
d = ADB('emulator-5670')
def name1(d):
    while True:
        try:
            anh1=d.find('sn1.png')
            if anh1>[(0,0)]:
                d.click(172,376)
                d.key(51)
                sleep(4)
                d.key(47)
                sleep(4)
                d.key(29)
                sleep(4)
                d.key(32)
                sleep(4)
                name4(d)
                break      
        except:
            return 0
def name4(d):
    while True:
        try:
            anh1=d.find('sn4.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                d.click(499,79)
                sleep(2)
                d.click(487,75)
                sleep(4)
                d.click(200,423)
                sleep(10)
                d.click(258,207)
                sleep(4)
                d.click(268,443)
                sleep(4)
                d.click(268,443)
                sleep(4)
                d.click(198,423)
                sleep(10)
                name1(d)
                break   
            else:
                name2(d)     
        except:
            return 0
def name2(d):
    while True:
        try:
            anh1=d.find('sn2.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                sleep(2)
                d.click(231,160)
                sleep(2)
                d.click(499,79)
                sleep(2)
                d.click(487,75)
                sleep(5)
                anh2=d.find('sn22.png')
                if anh2>[(0,0)]:
                    name5(d)
                else:
                    name3(d)
                break      
        except:
            return 0
def name3(d):
    while True:
        try:
                d.click(437,77)
                sleep(2)
                d.click(255,678)
                sleep(2)
                name1(d)
                break      
        except:
            return 0
def name5(d):
    while True:
        try:
                d.click(226,833)
                sleep(2)
                d.click(302,831)
                sleep(2)
                d.click(385,828)
                sleep(2)
                break      
        except:
            return 0

name1(d)
d = ADB('emulator-5672')
def name1(d):
    while True:
        try:
            anh1=d.find('sn1.png')
            if anh1>[(0,0)]:
                d.click(172,376)
                d.key(51)
                sleep(4)
                d.key(47)
                sleep(4)
                d.key(29)
                sleep(4)
                d.key(32)
                sleep(4)
                name4(d)
                break      
        except:
            return 0
def name4(d):
    while True:
        try:
            anh1=d.find('sn4.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                d.click(499,79)
                sleep(2)
                d.click(487,75)
                sleep(4)
                d.click(200,423)
                sleep(10)
                d.click(258,207)
                sleep(4)
                d.click(268,443)
                sleep(4)
                d.click(268,443)
                sleep(4)
                d.click(198,423)
                sleep(10)
                name1(d)
                break   
            else:
                name2(d)     
        except:
            return 0
def name2(d):
    while True:
        try:
            anh1=d.find('sn2.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                sleep(2)
                d.click(231,160)
                sleep(2)
                d.click(499,79)
                sleep(2)
                d.click(487,75)
                sleep(5)
                anh2=d.find('sn22.png')
                if anh2>[(0,0)]:
                    name5(d)
                else:
                    name3(d)
                break      
        except:
            return 0
def name3(d):
    while True:
        try:
                d.click(437,77)
                sleep(2)
                d.click(255,678)
                sleep(2)
                name1(d)
                break      
        except:
            return 0
def name5(d):
    while True:
        try:
                d.click(226,833)
                sleep(2)
                d.click(302,831)
                sleep(2)
                d.click(385,828)
                sleep(2)
                break      
        except:
            return 0

name1(d)
