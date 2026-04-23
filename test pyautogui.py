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
d = ADB('emulator-5554')
def name40(d):
    while True:
        try:
            anh1=d.find('40.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name41(d)
            else:
                name48(d)
                break      
        except:
            return 0
def name41(d):
    while True:
        try:
            anh1=d.find('41.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name42(d)
                break      
        except:
            return 0
def name42(d):
    while True:
        try:
            anh1=d.find('42.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name43(d)
                break      
        except:
            return 0
def name43(d):
    while True:
        try:
            anh1=d.find('43.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name44(d)
                break      
        except:
            return 0
def name44(d):
    while True:
        try:
            anh1=d.find('44.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name45(d)
                break      
        except:
            return 0
def name45(d):
    while True:
        try:
            anh1=d.find('45.png')
            if anh1>[(0,0)]:
                d.click(328,856)
                name46(d)
                break      
        except:
            return 0
def name46(d):
    while True:
        try:
            anh1=d.find('46.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                sleep(2)
                d.click(273,153)
                name47(d)
                break      
        except:
            return 0
def name47(d):
    while True:
        try:
            anh1=d.find('39.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name40(d)
                break      
        except:
            return 0
def name48(d):
    while True:
        try:
            anh1=d.find('48.png')
            if anh1>[(0,0)]:
                d.key(92)
                break      
        except:
            return 0
name40(d)
