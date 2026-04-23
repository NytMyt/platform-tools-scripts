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
def name19(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr10.png')
            sleep(3)
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                sleep(2)
                d.click(179,52)
                sleep(2)
                d.write('https://immortalrising2.com/?referral=X2VjH_2kH8')
                d.key('66')
                sleep(2)
                name20(d)
                break      
        except:
            return 0
def name20(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr11.png')
            sleep(3)
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                sleep(3)
                name21(d)
                break      
        except:
            return 0
def name21(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr12.png')
            sleep(3)
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                sleep(3)
                name22(d)
                break      
        except:
            return 0
def name22(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr13.png')
            sleep(3)
            if anh1>[(0,0)]:
                d.click(556,267)
                sleep(3)
                name23(d)
                break      
        except:
            return 0
def name23(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr14.png')
            sleep(3)
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                sleep(3)
                name24(d)
                break      
        except:
            return 0
def name24(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr15.png')
            sleep(3)
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                sleep(3)
                name25(d)
                break      
        except:
            return 0
def name25(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr16.png')
            sleep(2)
            if anh1>[(0,0)]:
                d.key('93')
                sleep(1)
                d.key('93')
                sleep(1)
                d.key('93')
                sleep(1)
                name26(d)
                break      
        except:
            return 0
def name26(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr17.png')
            sleep(2)
            if anh1>[(0,0)]:
                d.click(887,222)
                name27(d)
                break      
        except:
            return 0
def name27(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr18.png')
            sleep(2)
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name28(d)
                break      
        except:
            return 0
def name28(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr19.png')
            sleep(2)
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name29(d)
                break      
        except:
            return 0
def name29(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr16.png')
            sleep(2)
            if anh1>[(0,0)]:
                d.key('93')
                sleep(1)
                name30(d)
                break      
        except:
            return 0
def name30(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr20.png')
            sleep(2)
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name31(d)
                break      
        except:
            return 0
def name31(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr21.png')
            sleep(2)
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name32(d)
                break      
        except:
            return 0
def name32(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr16.png')
            sleep(2)
            if anh1>[(0,0)]:
                d.key('93')
                sleep(1)
                name33(d)
                break      
        except:
            return 0
def name33(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr22.png')
            sleep(2)
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name34(d)
                break      
        except:
            return 0
def name34(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr23.png')
            sleep(2)
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name35(d)
                break      
        except:
            return 0
def name35(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr24.png')
            sleep(2)
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name36(d)
                break      
        except:
            return 0
def name36(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr16.png')
            sleep(2)
            if anh1>[(0,0)]:
                d.key('93')
                sleep(1)
                d.key('93')
                sleep(1)
                d.key('93')
                sleep(1)
                name37(d)
                break      
        except:
            return 0
def name37(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr17.png')
            sleep(2)
            if anh1>[(0,0)]:
                d.click(887,222)
                name38(d)
                break      
        except:
            return 0
def name38(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr25.png')
            sleep(2)
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                break      
        except:
            return 0
name19(d)