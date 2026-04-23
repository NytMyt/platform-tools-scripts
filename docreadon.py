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
d = ADB('25a5a4ec211c7ece')
d1 = ADB('25bdb98dcc1c7ece')
d2 = ADB('25dde448551c7ece')        
d3 = ADB('2624e2bd7a1c7ece')        
d4 = ADB('2748ba0cbc217ece')        
d5 = ADB('27730f887e1c7ece')        
d6 = ADB('28209c186d0d7ece')        
d7 = ADB('2850e855fd3f7ece')        
d8 = ADB('28b37b4c901c7ece')        
d9 = ADB('28b95125413f7ece')        
d10 = ADB('28c5da95013f7ece')        
d11 = ADB('291572347a3f7ece')        
d12 = ADB('292bee546c3f7ece')        
d13 = ADB('3039433336313498')        
d14 = ADB('324c483348433498')        
d15 = ADB('3843504b59363498')        
d16 = ADB('474c574d4e383498')
d17 = ADB('4a46513149443498')
d18 = ADB('513550374e423498')
d19 = ADB('5850433458353498')
def name1(d):
    while True:
        try:
            sleep(2)
            d.scroll(531,1545,586,952)
            d1.scroll(531,1545,586,952)
            d2.scroll(531,1545,586,952)
            d3.scroll(531,1545,586,952)
            d4.scroll(531,1545,586,952)
            d5.scroll(531,1545,586,952)
            d6.scroll(531,1545,586,952)
            d7.scroll(531,1545,586,952)
            d8.scroll(531,1545,586,952)
            d9.scroll(531,1545,586,952)
            d10.scroll(531,1545,586,952)
            d11.scroll(531,1545,586,952)
            d12.scroll(531,1545,586,952)
            d13.scroll(531,1545,586,952)
            d14.scroll(531,1545,586,952)
            d15.scroll(531,1545,586,952)
            d16.scroll(531,1545,586,952)
            d17.scroll(531,1545,586,952)
            d18.scroll(531,1545,586,952)
            d19.scroll(531,1545,586,952)

            sleep(2)
            d.scroll(531,1545,586,952)
            d1.scroll(531,1545,586,952)
            d2.scroll(531,1545,586,952)
            d3.scroll(531,1545,586,952)
            d4.scroll(531,1545,586,952)
            d5.scroll(531,1545,586,952)
            d6.scroll(531,1545,586,952)
            d7.scroll(531,1545,586,952)
            d8.scroll(531,1545,586,952)
            d9.scroll(531,1545,586,952)
            d10.scroll(531,1545,586,952)
            d11.scroll(531,1545,586,952)
            d12.scroll(531,1545,586,952)
            d13.scroll(531,1545,586,952)
            d14.scroll(531,1545,586,952)
            d15.scroll(531,1545,586,952)
            d16.scroll(531,1545,586,952)
            d17.scroll(531,1545,586,952)
            d18.scroll(531,1545,586,952)
            d19.scroll(531,1545,586,952)
            print('chay')
            name2(d)
            break  
        except:
            return 0
def name2(d):
    while True:
        try:
            sleep(2)
            d.scroll(586,952,531,1545)
            d1.scroll(586,952,531,1545)
            d2.scroll(586,952,531,1545)
            d3.scroll(586,952,531,1545)
            d4.scroll(586,952,531,1545)
            d5.scroll(586,952,531,1545)
            d6.scroll(586,952,531,1545)
            d7.scroll(586,952,531,1545)
            d8.scroll(586,952,531,1545)
            d9.scroll(586,952,531,1545)
            d10.scroll(586,952,531,1545)
            d11.scroll(586,952,531,1545)
            d12.scroll(586,952,531,1545)
            d13.scroll(586,952,531,1545)
            d14.scroll(586,952,531,1545)
            d15.scroll(586,952,531,1545)
            d16.scroll(586,952,531,1545)
            d17.scroll(586,952,531,1545)
            d18.scroll(586,952,531,1545)
            d19.scroll(586,952,531,1545)
            sleep(2)
            d.scroll(586,952,531,1545)
            d1.scroll(586,952,531,1545)
            d2.scroll(586,952,531,1545)
            d3.scroll(586,952,531,1545)
            d4.scroll(586,952,531,1545)
            d5.scroll(586,952,531,1545)
            d6.scroll(586,952,531,1545)
            d7.scroll(586,952,531,1545)
            d8.scroll(586,952,531,1545)
            d9.scroll(586,952,531,1545)
            d10.scroll(586,952,531,1545)
            d11.scroll(586,952,531,1545)
            d12.scroll(586,952,531,1545)
            d13.scroll(586,952,531,1545)
            d14.scroll(586,952,531,1545)
            d15.scroll(586,952,531,1545)
            d16.scroll(586,952,531,1545)
            d17.scroll(586,952,531,1545)
            d18.scroll(586,952,531,1545)
            d19.scroll(586,952,531,1545)
            name1(d)
            break  
        except:
            return 0
name1(d)