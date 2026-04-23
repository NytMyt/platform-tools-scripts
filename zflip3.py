from time import sleep
import pyautogui as pag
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
d = ADB('emulator-5554')
def name1(d):
    while True:
        try:
            d.click(263,183)
            d.click(357,85)
            d.click(300,123)
            sleep(2)
            d.click(276,334)
            d.click(270,470)
            sleep(2)
            d.click(235,118)
            sleep(2)
            d.click(276,334)
            d.click(270,470)
            sleep(2)
            d.click(276,334)
            d.click(270,470)
            d.click(29,854)
            b = ['anh1','anh2','anh4']
            c = random.choice(b)
            print(c)
            if c == 'anh1':
                anh1=d.find('baotien.png')
                if anh1>[(0,0)]:    
                    d.click(anh1[0][0],anh1[0][1])
                    print('da click vi tri luon bao tien')
                    sleep(5)
                    name2(d)
                    break
            if c == 'anh2':
                anh2=d.find('daulau.png')
                if anh2>[(0,0)]:    
                    d.click(anh2[0][0],anh2[0][1])
                    print('da click vi tri dau lau')
                    name4(d)
                    break
            if c == 'anh4':
                anh1=d.find('vongtrontrang.png')
                if anh1>[(0,0)]:    
                    d.click(anh1[0][0],anh1[0][1])
                    print('da click vi tri tron trang')
                    name7(d)
                    break
        except:
            return 0
def name2(d):
    while True:
        try:
            print('dang chay luom bao tien')
            anh1=d.find('luombaotien.png')
            if anh1>[(0,0)]:    
                d.click(anh1[0][0],anh1[0][1])
                print('da click luom bao')
                name3(d)
                break
            else:
                name1(d)
        except:
            return 0
def name3(d):
    while True:
        try:
            print('dang chay xac nhan luom bao tien')
            anh1=d.find('xacnhanbaotien.png')
            if anh1>[(0,0)]:    
                d.click(anh1[0][0],anh1[0][1])
                print('da click xac nhan luom bao')
                name1(d)
                break
        except:
            return 0
def name4(d):
    while True:
        try:
            print('dang chay xac Help')
            anh1=d.find('Help.png')
            if anh1>[(0,0)]:    
                d.click(anh1[0][0],anh1[0][1])
                print('da click xac nhan luom bao')
                name5(d)
                break
        except:
            return 0
def name5(d):
    while True:
        try:
            print('dang chay xac nhan chien dau')
            anh1=d.find('xacnhanchiendau.png')
            if anh1>[(0,0)]:    
                d.click(anh1[0][0],anh1[0][1])
                print('da click xac nhan chien dau')
                name6(d)
                break
        except:
            return 0
def name6(d):
    while True:
        try:
            print('dang chay xac nhan ket thuc')
            anh1=d.find('xacnhanketthuc.png')
            if anh1>[(0,0)]:    
                d.click(anh1[0][0],anh1[0][1])
                print('da click xac nhan ket thuc')
                name1(d)
                break
        except:
            return 0
def name7(d):
    while True:
        try:
            print('dang chay xac nhan khoang thach')
            h = ['anh10','anh20','anh30','anh40','anh50','anh60']
            j = random.choice(h)
            print(j)
            sleep(3)
            if j == 'anh10': 
                anh10=d.find('khoangthachtrang.png')
                if anh10>[(0,0)]: 
                    d.click(anh10[0][0],anh10[0][1])
                    d.click(anh10[0][0],anh10[0][1])
                    d.click(anh10[0][0],anh10[0][1])
                    d.click(anh10[0][0],anh10[0][1])
                    d.click(anh10[0][0],anh10[0][1])
                    d.click(anh10[0][0],anh10[0][1])
                    d.click(anh10[0][0],anh10[0][1])
                    d.click(anh10[0][0],anh10[0][1])
                    d.click(anh10[0][0],anh10[0][1])
                    d.click(anh10[0][0],anh10[0][1])
                    d.click(anh10[0][0],anh10[0][1])
                    print('da click khoang thach trang')
                    name7(d)
                    break
                else:
                    d.click(263,183)
                    sleep(2)
                    d.click(270,470)
                    name1(d)
            if j == 'anh20': 
                anh20=d.find('khoangthachvang.png')
                if anh20>[(0,0)]: 
                    d.click(anh20[0][0],anh20[0][1])
                    d.click(anh20[0][0],anh20[0][1])
                    d.click(anh20[0][0],anh20[0][1])
                    d.click(anh20[0][0],anh20[0][1])
                    d.click(anh20[0][0],anh20[0][1])
                    d.click(anh20[0][0],anh20[0][1])
                    d.click(anh20[0][0],anh20[0][1])
                    d.click(anh20[0][0],anh20[0][1])
                    d.click(anh20[0][0],anh20[0][1])
                    d.click(anh20[0][0],anh20[0][1])
                    print('da click khoang thach vang')
                    name7(d)
                    break
                else:
                    d.click(263,183)
                    sleep(2)
                    d.click(270,470)
                    name1(d)
            if j == 'anh30': 
                anh30=d.find('khoangthachden.png')
                if anh30>[(0,0)]: 
                    d.click(anh30[0][0],anh30[0][1])
                    d.click(anh30[0][0],anh30[0][1])
                    d.click(anh30[0][0],anh30[0][1])
                    d.click(anh30[0][0],anh30[0][1])
                    d.click(anh30[0][0],anh30[0][1])
                    d.click(anh30[0][0],anh30[0][1])
                    d.click(anh30[0][0],anh30[0][1])
                    d.click(anh30[0][0],anh30[0][1])
                    d.click(anh30[0][0],anh30[0][1])
                    d.click(anh30[0][0],anh30[0][1])
                    d.click(anh30[0][0],anh30[0][1])
                    print('da click khoang thach den')
                    name7(d)
                    break
                else:
                    d.click(263,183)
                    sleep(2)
                    d.click(270,470)
                    name1(d)
            if j == 'anh40': 
                anh40=d.find('khoangthachxam.png')
                if anh40>[(0,0)]: 
                    d.click(anh40[0][0],anh40[0][1])
                    d.click(anh40[0][0],anh40[0][1])
                    d.click(anh40[0][0],anh40[0][1])
                    d.click(anh40[0][0],anh40[0][1])
                    d.click(anh40[0][0],anh40[0][1])
                    d.click(anh40[0][0],anh40[0][1])
                    d.click(anh40[0][0],anh40[0][1])
                    d.click(anh40[0][0],anh40[0][1])
                    d.click(anh40[0][0],anh40[0][1])
                    d.click(anh40[0][0],anh40[0][1])
                    print('da click khoang thach xam')
                    name7(d)
                    break
                else:
                    d.click(263,183)
                    sleep(2)
                    d.click(270,470)
                    name1(d)
            if j == 'anh50': 
                anh50=d.find('khoangthachvangden.png')
                if anh50>[(0,0)]: 
                    d.click(anh50[0][0],anh50[0][1])
                    d.click(anh50[0][0],anh50[0][1])
                    d.click(anh50[0][0],anh50[0][1])
                    d.click(anh50[0][0],anh50[0][1])
                    d.click(anh50[0][0],anh50[0][1])
                    d.click(anh50[0][0],anh50[0][1])
                    d.click(anh50[0][0],anh50[0][1])
                    d.click(anh50[0][0],anh50[0][1])
                    d.click(anh50[0][0],anh50[0][1])
                    d.click(anh50[0][0],anh50[0][1])
                    print('da click khoang thach vang den')
                    name7(d)
                    break
                else:
                    d.click(263,183)
                    sleep(2)
                    d.click(270,470)
                    name1(d)
                if j == 'anh60': 
                    anh60=d.find('khoangthachden1.png')
                    if anh60>[(0,0)]:
                        d.click(anh60[0][0],anh60[0][1])
                        d.click(anh60[0][0],anh60[0][1])
                        d.click(anh60[0][0],anh60[0][1])
                        d.click(anh60[0][0],anh60[0][1])
                        d.click(anh60[0][0],anh60[0][1])
                        d.click(anh60[0][0],anh60[0][1])
                        d.click(anh60[0][0],anh60[0][1])
                        d.click(anh60[0][0],anh60[0][1])
                        d.click(anh60[0][0],anh60[0][1])
                        d.click(anh60[0][0],anh60[0][1])
                        print('da click khoang den 1')
                        name7(d)
                        break
                else:
                    d.click(263,183)
                    sleep(2)
                    d.click(270,470)
                    name1(d)
        except:
            return 0
name1(d)