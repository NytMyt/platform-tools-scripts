from time import sleep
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
d = ADB('emulator-5654')
def name1(d):
    while True:
        try:
            sleep(3)
            anh1=d.find('daulaukl.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name2(d)
                break 
            else:
                name11(d) 
        except:
            return 0
def name11(d):
    while True:
        try:
            sleep(3)
            anh1=d.find('ongnhomkl.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name2(d)
                break 
            else:
                name111(d) 
        except:
            return 0
def name111(d):
    while True:
        try:
            sleep(3)
            anh1=d.find('battaykl.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name2(d)
                break 
        except:
            return 0
def name2(d):
    while True:
        try:
            sleep(2)
            anh1=d.find('go.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name3(d)
                break 
            else:
                sleep(2) 
                d.click(728,466)
                sleep(2)
                name1(d)
        except:
            return 0
def name3(d):
    while True:
        try:
            sleep(8)
            d.click(478,232)
            anh1=d.find('build.png')
            if anh1>[(0,0)]:
                name411(d)
                break 
            else:
                name4(d)
                break
        except:
            return 0
def name4(d):
    while True:
        try:
            sleep(3)
            anh1=d.find('danh.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name41(d)
                break 
            else:
                name5(d)
                break 
        except:
            return 0
def name41(d):
    while True:
        try:
            sleep(3)
            anh1=d.find('march.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name411(d)
                break
            else:
                d.click(948,71)
                name411(d)
                break
        except:
            return 0
def name5(d):
    while True:
        try:
            sleep(3)
            anh1=d.find('exp.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name411(d)
                break  
            else:
                name6(d)
                break
        except:
            return 0
def name6(d):
    while True:
        try:
            sleep(3)
            anh1=d.find('rescue.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name411(d)
                break 
            else :
                name411(d) 
        except:
            return 0
def name411(d):
    while True:
        try:
            sleep(3)
            anh1=d.find('do.png')
            if anh1>[(0,0)]:
                d.click(175,436)
                name1(d)
                break
            else:
                sleep(2)
                d.click(36,22)
                sleep(2) 
                name411(d) 
        except:
            return 0
name1(d)