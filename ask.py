from time import sleep
import os, time, sys
import random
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
    def xoadulieu(self,package):
        os.system(f"adb -s {self.handle} shell pm clear {package}")
    def tatapp(self,package):
        os.system(f"adb -s {self.handle} shell am force-stop {package}")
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
    def find(self,img='',template_pic_name=False,threshold=0.75):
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
d = ADB('R5CT62244BR')
def name1(d):
    while True:
        try:
            sleep(2)
            print('tim cambat')
            anh1=d.find('combat.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                print('da click combat')
                name2(d)
                break 
            else:
                print('nhay toi name4')
                name4(d)
                break 
        except:
            return 0
def name2(d):
    while True:
        try:
            anh1=d.find('laco.png')
            print('tim la co i')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                print('da click la co')
                name3(d)
                break 
            else:
                d.click(800,430)
                name2(d)
                break
        except:
            return 0
def name3(d):
    while True:
        try:
            anh1=d.find('xacnhan.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                print('da click xac nhan')
                name4(d)
                break 
        except:
            return 0
def name4(d):
    while True:
        try:
            d.click(1080,1329)
            print(' da click toa do combat')
            name1(d)
        except:
            return 0
name1(d)
