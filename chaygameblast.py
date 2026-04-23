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
d4 = ADB('emulator-5562')
d5 = ADB('emulator-5564')
d6 = ADB('emulator-5566')
d7 = ADB('emulator-5568')
d8 = ADB('emulator-5570')
d9 = ADB('emulator-5572')
d10 = ADB('emulator-5574')
d11 = ADB('emulator-5576')
d12 = ADB('emulator-5578')
d13 = ADB('emulator-5580')
d14 = ADB('emulator-5582')
d15 = ADB('emulator-5584')
d16 = ADB('emulator-5586')
d17 = ADB('emulator-5588')
d18 = ADB('emulator-5590')
d19 = ADB('emulator-5592')
def name1(d4):
    while True:
        try:
                d4.key('29')
                sleep(0.15)
                d4.key('32')
                sleep(0.15)
                d5.key('29')
                sleep(0.15)
                d5.key('32')
                sleep(0.15)
                d6.key('29')
                sleep(0.15)
                d6.key('32')
                sleep(0.15)
                d7.key('29')
                sleep(0.15)
                d7.key('32')
                sleep(0.15)
                d8.key('29')
                sleep(0.15)
                d8.key('32')
                sleep(0.15)
                d9.key('29')
                sleep(0.15)
                d9.key('32')
                sleep(0.15)
                d10.key('29')
                sleep(0.15)
                d10.key('32')
                sleep(0.15)
                d11.key('29')
                sleep(0.15)
                d11.key('32')
                sleep(0.15)
                d12.key('51')
                sleep(0.15)
                d12.key('32')
                sleep(0.15)
                d13.key('29')
                sleep(0.15)
                d13.key('32')
                sleep(0.15)
                d14.key('29')
                sleep(0.15)
                d14.key('32')
                sleep(0.15)
                d15.key('29')
                sleep(0.15)
                d15.key('32')
                sleep(0.15)
                d16.key('29')
                sleep(0.15)
                d16.key('32')
                sleep(0.15)
                d17.key('29')
                sleep(0.15)
                d17.key('32')
                sleep(0.15)
                d18.key('29')
                sleep(0.15)
                d18.key('32')
                sleep(0.15)
                d19.key('29')
                sleep(0.15)
                d19.key('32')
                sleep(0.15)
                name1(d4)
                break      
        except:
            return 0
name1(d4)
