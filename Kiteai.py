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
d = ADB('emulator-5556')
def name1(d):
    while True:
        try:
            sleep(3)
            b = ['bitcoin','eth','dogecoin','solana','etc','ron','IMX','mog','toshi','Floki']
            c = random.choice(b)
            print(c)
            if c == 'bitcoin':
                d.click(96,900)
                d.write('bitcoin')
                d.click(484,883)
                sleep(10)
                name2(d)
                break 
            if c == 'eth':
                d.click(96,900)
                d.write('eth')
                d.click(484,883)
                sleep(10)
                name2(d)
                break
            if c == 'dogecoin':
                d.click(96,900)
                d.write('dogecoin')
                d.click(484,883)
                sleep(10)
                name2(d)
                break
            if c == 'solana':
                d.click(96,900)
                d.write('solana')
                d.click(484,883)
                sleep(10)
                name2(d)
                break
            if c == 'etc':
                d.click(96,900)
                d.write('etc')
                d.click(484,883)
                sleep(10)
                name2(d)
                break
            if c == 'ron':
                d.click(96,900)
                d.write('ron')
                d.click(484,883)
                sleep(10)
                name2(d)
                break
            if c == 'IMX':
                d.click(96,900)
                d.write('IMX')
                d.click(484,883)
                sleep(10)
                name2(d)
                break
            if c == 'mog':
                d.click(96,900)
                d.write('mog')
                d.click(484,883)
                sleep(10)
                name2(d)
                break
            if c == 'toshi':
                d.click(96,900)
                d.write('tosh')
                d.click(484,883)
                sleep(10)
                name2(d)
                break
            if c == 'Floki':
                d.click(96,900)
                d.write('Floki')
                d.click(484,883)
                sleep(10)
                name2(d)
                break
        except:
            return 0
def name2(d):
    while True:
        try:
            sleep(3)
            anh1 = d.find('mainnet.png')
            if anh1>[(0,0)]:
                name1(d)
            else:
                name3(d)
        except:
            return 0
def name3(d):
    while True:
        try:
            sleep(3)
            anh1 = d.find('fail.png')
            if anh1>[(0,0)]:
                name1(d)
            else:
                name4(d)
        except:
            return 0
def name4(d):
    while True:
        try:
            sleep(3)
            anh1 = d.find('fail1.png')
            if anh1>[(0,0)]:
                name1(d)
            else:
                name5(d)
        except:
            return 0
def name5(d):
    while True:
        try:
            sleep(3)
            anh1 = d.find('fail2.png')
            if anh1>[(0,0)]:
                name1(d)
            else:
                name2(d)
        except:
            return 0
name1(d)