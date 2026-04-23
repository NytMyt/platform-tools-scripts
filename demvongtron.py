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
    def find(self,img='',template_pic_name=False,threshold=0.8):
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
d = ADB('emulator-5658')
def name1(d):
    while True:
        try:
            sleep(4)
            # color range
            lower_yellow = np.array([15,150,150])
            upper_yellow = np.array([35,255,255])
            d.screen_capture('KLTT100')
            image = cv2.imread("KLTT100.png")
            hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
            mask_yellow = cv2.inRange(hsv, lower_yellow, upper_yellow)
            #contour_yellow, _ = cv2.findContours(mask_yellow,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
            #cv2.imshow("loc mau", mask_yellow)
            if len(mask_yellow)>0 :
                print(len(mask_yellow))
                print("Yellow")
            cv2.imwrite('mask_yellow1.png',mask_yellow)
            print('1')
            mask_yellow1 = cv2.imread('mask_yellow1.png')
            print('2')
            mask_yellow1 = cv2.cvtColor(mask_yellow1, cv2.COLOR_BGR2RGB)
            print('3')
            t_img = cv2.imread('vongtron.png')
            print('4')
            t_img = cv2.cvtColor(t_img, cv2.COLOR_BGR2RGB)
            method = eval('cv2.TM_CCOEFF')
            mask_yellow1_copy = mask_yellow1.copy()
            res = cv2.matchTemplate(mask_yellow1_copy, t_img, method)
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
            cv2.rectangle(mask_yellow1, top_left, bottom_right, (255, 0, 0), 1)
            x, y = max_log
            a, b = min_log
            print(x)
            print(b)
            m, n = (bottom_right)
            print(m)
            print(n)
            h = (x+m)/2
            k = (y+n)/2
            print(h)
            print(k)
            x = int(h)
            y = int(k)
            print(x)
            print(y)
            #cv2.imshow('anh ket qua', mask_yellow1)
            #k = cv2.waitKey(0) & 0xFF
            #if k == 27:
                #cv2.destroyAllWindows()
            d.click(x,y)
            #cv2.waitKey()
            #cv2.destroyAllWindows()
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
                name8(d)
        except:
            return 0
def name3(d):
    while True:
        try:
            sleep(6)
            # color range
            lower_yellow = np.array([15,150,150])
            upper_yellow = np.array([35,255,255])
            d.screen_capture('KLTT100')
            image = cv2.imread("KLTT100.png")
            hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
            mask_yellow = cv2.inRange(hsv, lower_yellow, upper_yellow)
            #contour_yellow, _ = cv2.findContours(mask_yellow,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
            #cv2.imshow("loc mau", mask_yellow)
            if len(mask_yellow)>0 :
                print(len(mask_yellow))
                print("Yellow")
            cv2.imwrite('mask_yellow1.png',mask_yellow)
            print('1')
            mask_yellow1 = cv2.imread('mask_yellow1.png')
            print('2')
            mask_yellow1 = cv2.cvtColor(mask_yellow1, cv2.COLOR_BGR2RGB)
            print('3')
            t_img = cv2.imread('vongtron.png')
            print('4')
            t_img = cv2.cvtColor(t_img, cv2.COLOR_BGR2RGB)
            method = eval('cv2.TM_CCOEFF')
            mask_yellow1_copy = mask_yellow1.copy()
            res = cv2.matchTemplate(mask_yellow1_copy, t_img, method)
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
            cv2.rectangle(mask_yellow1, top_left, bottom_right, (255, 0, 0), 1)
            x, y = max_log
            a, b = min_log
            print(x)
            print(b)
            m, n = (bottom_right)
            print(m)
            print(n)
            h = (x+m)/2
            k = (y+n)/2
            print(h)
            print(k)
            x = int(h)
            y = int(k)
            print(x)
            print(y)
            cv2.imshow('anh ket qua', mask_yellow1)
            k = cv2.waitKey(0) & 0xFF
            if k == 27:
                cv2.destroyAllWindows()
            d.click(x,y)
            #cv2.waitKey()
            #cv2.destroyAllWindows()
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
                name5(d)
                break  
            else:
                name55(d)
                break
        except:
            return 0
def name5(d):
    while True:
        try:
            sleep(3)
            anh1=d.find('march.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name6(d)
                break  
            else:
                name51(d)
                break
        except:
            return 0
print ('51')
def name51(d):
    while True:
        try:
            sleep(2)
            d.click(32,18)
            name3(d)
            break  
        except:
            return 0
def name55(d):
    while True:
        try:
            sleep(3)
            anh1=d.find('rescue.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name6(d)
                break  
            else:
                name555(d)
        except:
            return 0
def name555(d):
    while True:
        try:
            sleep(3)
            anh1=d.find('exp.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name6(d)
                break  
        except:
            return 0
def name6(d):
    while True:
        try:
            sleep(5)
            anh1=d.find('do.png')
            if anh1>[(0,0)]:
                d.click(175,436)
                name7(d)
                break  
            else:
                name51(d)
                break
        except:
            return 0
def name7(d):
    while True:
        try:
            sleep(4)
            # color range
            lower_yellow = np.array([15,150,150])
            upper_yellow = np.array([35,255,255])
            d.screen_capture('KLTT100')
            image = cv2.imread("KLTT100.png")
            hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
            mask_yellow = cv2.inRange(hsv, lower_yellow, upper_yellow)
            #contour_yellow, _ = cv2.findContours(mask_yellow,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
            #cv2.imshow("loc mau", mask_yellow)
            if len(mask_yellow)>0 :
                print(len(mask_yellow))
                print("Yellow")
            cv2.imwrite('mask_yellow1.png',mask_yellow)
            print('1')
            mask_yellow1 = cv2.imread('mask_yellow1.png')
            print('2')
            mask_yellow1 = cv2.cvtColor(mask_yellow1, cv2.COLOR_BGR2RGB)
            print('3')
            t_img = cv2.imread('vongtron.png')
            print('4')
            t_img = cv2.cvtColor(t_img, cv2.COLOR_BGR2RGB)
            method = eval('cv2.TM_CCOEFF')
            mask_yellow1_copy = mask_yellow1.copy()
            res = cv2.matchTemplate(mask_yellow1_copy, t_img, method)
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
            cv2.rectangle(mask_yellow1, top_left, bottom_right, (255, 0, 0), 1)
            x, y = max_log
            a, b = min_log
            print(x)
            print(b)
            m, n = (bottom_right)
            print(m)
            print(n)
            h = (x+m)/2
            k = (y+n)/2
            print(h)
            print(k)
            x = int(h)
            y = int(k)
            print(x)
            print(y)
            cv2.imshow('anh ket qua', mask_yellow1)
            k = cv2.waitKey(0) & 0xFF
            if k == 27:
                cv2.destroyAllWindows()
            d.click(x,y)
            #cv2.waitKey()
            #cv2.destroyAllWindows()
            name8(d)
            break  
        except:
            return 0
def name8(d):
    while True:
        try:
            sleep(2)
            anh1=d.find('kt.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                print('ket thuc chuong trinh va bat dau lai')
                sleep(3)
                name1(d)
                break  
            else:
                name2(d)
                break
        except:
            return 0
name1(d)
