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
d = ADB('emulator-5554')
d1 = ADB('emulator-5556')
d2 = ADB('emulator-5558')
d3 = ADB('emulator-5560')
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
d20 = ADB('R52X30D904V')
def name1(d):
    while True:
        try:
            anh1=d.find('vitrigame.png')
            if anh1>[(0,0)]:
                d.click(887,83)
                d1.click(887,83)
                d2.click(887,83)
                d3.click(887,83)
                d4.click(887,83)
                d5.click(887,83)
                d6.click(887,83)
                d7.click(887,83)
                d8.click(887,83)
                d9.click(887,83)
                d10.click(887,83)
                d11.click(887,83)
                d12.click(887,83)
                d13.click(887,83)
                d14.click(887,83)
                d15.click(887,83)
                d16.click(887,83)
                d17.click(887,83)
                d18.click(887,83)
                d19.click(887,83)
                d20.click(2130,266)
                name1(d)
                break      
        except:
            return 0
name1(d)
