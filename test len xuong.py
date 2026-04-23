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
d = ADB('emulator-5636')
def name6(d):
    while True:
        try:
            anh1=d.find('sn6.png')
            if anh1>[(0,0)]:
                d.click(403,142)
                sleep(2)
                d.click(383,230)
                sleep(2)
                name7(d)
                break      
        except:
            return 0
def name7(d):
    while True:
        try:
            anh1=d.find('sn7.png')
            if anh1>[(0,0)]:
                d.click(190,562)
                name8(d)
                break      
        except:
            return 0
def name8(d):
    while True:
        try:
            anh1=d.find('sn8.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name9(d)
                break      
        except:
            return 0
def name9(d):
    while True:
        try:
            anh1=d.find('sn9.png')
            if anh1>[(0,0)]:
                sleep(2)
                d.key(61)
                sleep(2)
                d.key(61)
                name10(d)
                break           
        except:
            return 0
def name10(d):
    while True:
        try:
            anh1=d.find('sn10.png')
            if anh1>[(0,0)]:
                d.click(401,911)
                sleep(1)
                d.click(401,911)
                name9(d)
                break      
        except:
            return 0
name6(d)