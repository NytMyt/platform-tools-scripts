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
d = ADB('emulator-5554')
def name1(d):
    while True:
        try:
            sleep(3)
            d.screen_capture('somis')
            s_img = cv2.imread('somis.png')
            s_img = cv2.cvtColor(s_img, cv2.COLOR_BGR2RGB)
            t_img = cv2.imread('somis0.png')
            t_img = cv2.cvtColor(t_img, cv2.COLOR_BGR2RGB)
            method = eval('cv2.TM_CCOEFF')
            s_img_copy = s_img.copy()
            res = cv2.matchTemplate(s_img_copy, t_img, method)
            min_val, max_val, min_log, max_log = cv2.minMaxLoc(res)
            print(min_log)
            print(max_log)
            print(min_val)
            print(max_val)
            if method in [cv2.TM_SQDIFF_NORMED, cv2.TM_SQDIFF]:
                top_left = min_log
            else:
                top_left = max_log
            heigh, width, channel = t_img.shape
            bottom_right = (top_left[0]+width, top_left[1]+heigh)
            cv2.rectangle(s_img, top_left, bottom_right, (255, 0, 0), 1)
            x, y = max_log
            a, b = min_log
            print(x)
            print(b)
            
            
            #cv2.imshow('anh ket qua', s_img)
            #k = cv2.waitKey(0) & 0xFF
            #if k == 27:
                #cv2.destroyAllWindows()
            d.click(x,y)
            name2(d)
            break  
        except:
            return 0
def name2(d):
    while True:
        try:
            sleep(2)
            d.click(271,912)
            sleep(2)
            anh1=d.find('somis1.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                sleep(1)
                d.click(271,912)
                name1(d)
                break 
            else:
                name1(d) 
        except:
            return 0
name1(d)