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
        os.system(f"adb -s {self.handle} shell am foces-stop {package}")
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
d = ADB('emulator-5576')
def name1(d):
    while True:
        try:
            sleep(2)
            anh1=d.find('combat.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                print('da click')
                name2(d)
                break 
            else:
                name4(d)
                print('quay lai click defa')
                break
        except:
            return 0
def name2(d):
    while True:
        try:
            anh1=d.find('laco.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                print('da click')
                name3(d)
                break 
        except:
            return 0
def name3(d):
    while True:
        try:
            anh1=d.find('xacnhan.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                print('da click')
                name4(d)
                break 
        except:
            return 0
def name4(d):
    while True:
        try:
            anh1=d.find('defeat.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                print('ket thuc va quay lai')
                name1(d)
                break 
            else:
                name1(d)
                break
        except:
            return 0
def name41(d):
    while True:
        try:
            d.xoadulieu('gg.moonveil.astrark')
            print('tat app')
            name411(d)
            break      
        except:
            return 0
def name411(d):
    while True:
        try:
            anh1=d.find('ask.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                print('vao lai game')
                name412(d)
                break     
        except:
            return 0
def name412(d):
    while True:
        try:
            anh1=d.find('login.png')
            if anh1>[(0,0)]:
                d.click(141,512)
                sleep(1)
                d.click(494,510)
                sleep(1)
                d.click(anh1[0][0],anh1[0][1])
                sleep(3)
                d.click(570,363)
                print('cho vao game')
                name4111(d)
                break    
        except:
            return 
def name4111(d):
    while True:
        try:
            d.key(93)
            sleep(2)
            anh1=d.find('authen.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name1(d)
                break  
        except:
            return 0
name1(d)
