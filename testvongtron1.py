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
    def find(self,img='',template_pic_name=False,threshold=0.7):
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
d = ADB('emulator-5642')
def name1(d):
    while True:
        try:
            sleep(4)
            d.screen_capture('KLTT0')
            s_img = cv2.imread('KLTT0.png')
            s_img = cv2.cvtColor(s_img, cv2.COLOR_BGR2RGB)
            t_img = cv2.imread('KLT.png')
            t_img1 = cv2.imread('btt.png')
            t_img2 = cv2.imread('ont.png')
            t_img = cv2.cvtColor(t_img, cv2.COLOR_BGR2RGB)
            method = eval('cv2.TM_CCOEFF')
            s_img_copy = s_img.copy()
            res = cv2.matchTemplate(s_img_copy, t_img, method)
            res1 = cv2.matchTemplate(s_img_copy, t_img1, method)
            res2 = cv2.matchTemplate(s_img_copy, t_img2, method)
            min_val, max_val, min_log, max_log = cv2.minMaxLoc(res)
            min_val1, max_val1, min_log1, max_log1 = cv2.minMaxLoc(res1)
            min_val2, max_val2, min_log2, max_log2 = cv2.minMaxLoc(res2)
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
            if method in [cv2.TM_SQDIFF_NORMED, cv2.TM_SQDIFF]:
                top_left1 = min_log1
            else:
                top_left1 = max_log1
            heigh1, width1, channel = t_img1.shape
            bottom_right1 = (top_left1[0]+width1, top_left1[1]+heigh1)
            cv2.rectangle(s_img, top_left1, bottom_right1, (255, 0, 0), 1)
            if method in [cv2.TM_SQDIFF_NORMED, cv2.TM_SQDIFF]:
                top_left2 = min_log2
            else:
                top_left2 = max_log2
            heigh2, width2, channel = t_img2.shape
            bottom_right2 = (top_left2[0]+width2, top_left2[1]+heigh2)
            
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

            x1, y1 = max_log1
            a1, b1 = min_log1
            print(x1)
            print(b1)
            m1, n1 = (bottom_right1)
            print(m)
            print(n)
            h1 = (x1+m1)/2
            k1 = (y1+n1)/2
            print(h1)
            print(k1)
            x1 = int(h1)
            y1 = int(k1)
            print(x1)
            print(y1)
            
            x2, y2 = max_log2
            a2, b2 = min_log2
            print(x2)
            print(b2)
            m2, n2 = (bottom_right2)
            print(m)
            print(n)
            h2 = (x2+m2)/2
            k2 = (y2+n2)/2
            print(h1)
            print(k1)
            x2 = int(h2)
            y2 = int(k2)
            print(x2)
            print(y2)
            d.click(x,y)
            sleep(2)
            anh1 = d.find('go.png')
            sleep(2)
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
            else:
                d.click(814,468)
                sleep(5)
                d.click(62,123) 
                sleep(3)   
                d.click(x1,y1)
                sleep(2)
                if anh1>[(0,0)]:
                    d.click(anh1[0][0],anh1[0][1])
                else:
                    d.click(814,468)
                    sleep(5)
                    d.click(62,123) 
                    sleep(3)
                    d.click(x2,y2)
                    sleep(2)
                    if anh1>[(0,0)]:
                        d.click(anh1[0][0],anh1[0][1])
            cv2.imshow('anh ket qua', s_img)
            k = cv2.waitKey(0) & 0xFF
            if k == 27:
                cv2.destroyAllWindows()
            #d.click(x,y)
            name2(d)
            break  
        except:
            return 0
def name2(d):
    while True:
        try:
            sleep(5)
            d.click(482,228)
            print('name2')
            name3(d)
            break  
        except:
            return 0
def name3(d):
    while True:
        try:
            sleep(3)
            anh1=d.find('danh.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name5(d)
                break  
            else:
                name51(d)
        except:
            return 0
def name51(d):
    while True:
        try:
            sleep(3)
            anh1=d.find('exp.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name6(d)
                break  
            else:
                name511(d)
        except:
            return 0
def name511(d):
    while True:
        try:
            sleep(3)
            anh1=d.find('rescue.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name6(d)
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
                print('6')
                name6(d)
                break  
            else:
                name6(d)
                break
        except:
            return 0
print('name6')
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
                print('61')
                name61(d)
                break
        except:
            return 0
print('name61')
def name61(d):
    while True:
        try:
            sleep(3)
            d.click(48,22)
            name2(d)
            break  
        except:
            return 0
def name7(d):
    while True:
        try:
            sleep(4)
            d.screen_capture('KLTT0')
            s_img = cv2.imread('KLTT0.png')
            s_img = cv2.cvtColor(s_img, cv2.COLOR_BGR2RGB)
            t_img = cv2.imread('KLT.png')
            t_img1 = cv2.imread('btt.png')
            t_img2 = cv2.imread('ont.png')
            t_img = cv2.cvtColor(t_img, cv2.COLOR_BGR2RGB)
            method = eval('cv2.TM_CCOEFF')
            s_img_copy = s_img.copy()
            res = cv2.matchTemplate(s_img_copy, t_img, method)
            res1 = cv2.matchTemplate(s_img_copy, t_img1, method)
            res2 = cv2.matchTemplate(s_img_copy, t_img2, method)
            min_val, max_val, min_log, max_log = cv2.minMaxLoc(res)
            min_val1, max_val1, min_log1, max_log1 = cv2.minMaxLoc(res1)
            min_val2, max_val2, min_log2, max_log2 = cv2.minMaxLoc(res2)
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
            if method in [cv2.TM_SQDIFF_NORMED, cv2.TM_SQDIFF]:
                top_left1 = min_log1
            else:
                top_left1 = max_log1
            heigh1, width1, channel = t_img1.shape
            bottom_right1 = (top_left1[0]+width1, top_left1[1]+heigh1)
            cv2.rectangle(s_img, top_left1, bottom_right1, (255, 0, 0), 1)
            if method in [cv2.TM_SQDIFF_NORMED, cv2.TM_SQDIFF]:
                top_left2 = min_log2
            else:
                top_left2 = max_log2
            heigh2, width2, channel = t_img2.shape
            bottom_right2 = (top_left2[0]+width2, top_left2[1]+heigh2)
            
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

            x1, y1 = max_log1
            a1, b1 = min_log1
            print(x1)
            print(b1)
            m1, n1 = (bottom_right1)
            print(m)
            print(n)
            h1 = (x1+m1)/2
            k1 = (y1+n1)/2
            print(h1)
            print(k1)
            x1 = int(h1)
            y1 = int(k1)
            print(x1)
            print(y1)
            
            x2, y2 = max_log2
            a2, b2 = min_log2
            print(x2)
            print(b2)
            m2, n2 = (bottom_right2)
            print(m)
            print(n)
            h2 = (x2+m2)/2
            k2 = (y2+n2)/2
            print(h1)
            print(k1)
            x2 = int(h2)
            y2 = int(k2)
            print(x2)
            print(y2)
            d.click(x,y)
            sleep(2)
            anh1 = d.find('go.png')
            sleep(2)
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
            else:
                d.click(x1,y1)
                if anh1>[(0,0)]:
                    d.click(anh1[0][0],anh1[0][1])
                else:
                    d.click(x2,y2)
                    if anh1>[(0,0)]:
                        d.click(anh1[0][0],anh1[0][1])
            cv2.imshow('anh ket qua', s_img)
            k = cv2.waitKey(0) & 0xFF
            if k == 27:
                cv2.destroyAllWindows()
            #d.click(x,y)
            name8(d)
            break
        except:
            return 0
def name8(d):
    while True:
        try:
            sleep(3)
            anh1=d.find('kt.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                print('ket thuc chuong trinh va bat dau lai')
                sleep(3)
                name1(d)
                break  
            else:
                name2(d)
        except:
            return 0
name1(d)