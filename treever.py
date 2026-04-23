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
    def find(self,img='',template_pic_name=False,threshold=0.85):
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
            print("ok")
            d.click(837,426)
            sleep(0.5)
            print("1")
            d.click(837,426)
            sleep(0.5)
            print("2")
            d.click(837,426)
            sleep(0.5)
            print("3")
            d.click(837,426)
            sleep(0.5)
            print("4")
            d.click(837,426)
            sleep(0.5)
            print("5")
            d.click(712,440)
            sleep(0.5)
            print("tang mau ")
            d.click(712,440)
            sleep(0.5)
            print("tang mau 1 ")
            d.click(712,440)
            sleep(0.5)
            print("tang mau 2 ")
            sleep(0.5)
            print("tang mau 3")
        except:
            return 0
name1(d)