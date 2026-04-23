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
            anh1=d.find('1.png')
            if anh1>[(0,0)]:
                d.click(443,139)
                name2(d)
                break      
        except:
            return 0
def name2(d):
    while True:
        try:
            anh1=d.find('2.png')
            if anh1>[(0,0)]:
                d.click(224,509)
                name3(d)
                break      
        except:
            return 0
def name3(d):
    while True:
        try:
            anh1=d.find('3.png')
            if anh1>[(0,0)]:
                d.click(432,80)
                name4(d)
                break      
        except:
            return 0
def name4(d):
    while True:
        try:
            anh1=d.find('4.png')
            if anh1>[(0,0)]:
                d.click(117,675)
                name5(d)
                break      
        except:
            return 0
def name5(d):
    while True:
        try:
            anh1=d.find('5.png')
            if anh1>[(0,0)]:
                d.click(497,79)
                name6(d)
                break      
        except:
            return 0
def name6(d):
    while True:
        try:
            anh1=d.find('6.png')
            if anh1>[(0,0)]:
                d.click(495,82)
                name7(d)
                break      
        except:
            return 0
def name7(d):
    while True:
        try:
            anh1=d.find('7.png')
            if anh1>[(0,0)]:
                d.click(390,934)
                name8(d)
                break      
        except:
            return 0
def name8(d):
    while True:
        try:
            anh1=d.find('8.png')
            if anh1>[(0,0)]:
                d.click(390,934)
                name9(d)
                break      
        except:
            return 0
def name9(d):
    while True:
        try:
            anh1=d.find('9.png')
            if anh1>[(0,0)]:
                d.click(322,488)
                name10(d)
                break      
        except:
            return 0
def name10(d):
    while True:
        try:
            anh1=d.find('10.png')
            if anh1>[(0,0)]:
                d.click(440,84)
                name11(d)
                break      
        except:
            return 0

def name11(d):
    while True:
        try:
            anh1=d.find('11.png')
            if anh1>[(0,0)]:
                d.click(239,170)
                name12(d)
                break      
        except:
            return 0
def name12(d):
    while True:
        try:
            anh1=d.find('12.png')
            if anh1>[(0,0)]:
                d.click(522,142)
                name13(d)
                break      
        except:
            return 0
def name13(d):
    while True:
        try:
            anh1=d.find('13.png')
            if anh1>[(0,0)]:
                d.click(22,407)
                name14(d)
                break      
        except:
            return 0
def name14(d):
    while True:
        try:
            anh1=d.find('14.png')
            if anh1>[(0,0)]:
                d.click(471,451)
                name15(d)
                break      
        except:
            return 0
def name15(d):
    while True:
        try:
            anh1=d.find('15.png')
            if anh1>[(0,0)]:
                d.click(437,74)
                name16(d)
                break      
        except:
            return 0
def name16(d):
    while True:
        try:
            anh1=d.find('16.png')
            if anh1>[(0,0)]:
                d.click(135,677)
                name17(d)
                break      
        except:
            return 0
def name17(d):
    while True:
        try:
            anh1=d.find('17.png')
            if anh1>[(0,0)]:
                d.click(499,74)
                name18(d)
                break      
        except:
            return 0
def name18(d):
    while True:
        try:
            anh1=d.find('18.png')
            if anh1>[(0,0)]:
                d.click(486,80)
                name19(d)
                break      
        except:
            return 0
def name19(d):
    while True:
        try:
            anh1=d.find('19.png')
            if anh1>[(0,0)]:
                d.click(323,854)
                name20(d)
                break      
        except:
            return 0
def name20(d):
    while True:
        try:
            anh1=d.find('20.png')
            if anh1>[(0,0)]:
                d.click(440,84)
                name21(d)
                break      
        except:
            return 0
def name21(d):
    while True:
        try:
            anh1=d.find('21.png')
            if anh1>[(0,0)]:
                d.click(136,160)
                name22(d)
                break      
        except:
            return 0
def name22(d):
    while True:
        try:
            d.click(497,82)
            d.click(491,84)
            sleep(3)
            anh1=d.find('22.png')
            if anh1>[(0,0)]:
                name23(d)
                break      
        except:
            return 0
def name23(d):
    while True:
        try:
            anh1=d.find('23.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name24(d)
                break      
        except:
            return 0
def name24(d):
    while True:
        try:
            anh1=d.find('24.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name25(d)
                break      
        except:
            return 0
def name25(d):
    while True:
        try:
            anh1=d.find('25.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name26(d)
                break      
        except:
            return 0
def name26(d):
    while True:
        try:
            anh1=d.find('26.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name27(d)
                break      
        except:
            return 0
def name27(d):
    while True:
        try:
            anh1=d.find('27.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name28(d)
                break      
        except:
            return 0
def name28(d):
    while True:
        try:
            anh1=d.find('28.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name29(d)
                break      
        except:
            return 0
def name29(d):
    while True:
        try:
            anh1=d.find('29.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name30(d)
                break      
        except:
            return 0
def name30(d):
    while True:
        try:
            anh1=d.find('30.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name31(d)
                break      
        except:
            return 0
def name31(d):
    while True:
        try:
            anh1=d.find('31.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name32(d)
                break      
        except:
            return 0
def name32(d):
    while True:
        try:
            d.key(93)
            sleep(3)
            anh1=d.find('32.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name33(d)
                break      
        except:
            return 0
def name33(d):
    while True:
        try:
            anh1=d.find('33.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name34(d)
                break      
        except:
            return 0
def name34(d):
    while True:
        try:
            anh1=d.find('34.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name35(d)
                break      
        except:
            return 0
def name35(d):
    while True:
        try:
            anh1=d.find('35.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name36(d)
                break      
        except:
            return 0
def name36(d):
    while True:
        try:
            anh1=d.find('36.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name37(d)
                break      
        except:
            return 0
def name37(d):
    while True:
        try:
            anh1=d.find('37.png')
            if anh1>[(0,0)]:
                d.click(335,856)
                name38(d)
                break      
        except:
            return 0
def name38(d):
    while True:
        try:
            anh1=d.find('46.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                sleep(2)
                d.click(273,153)
                name39(d)
                break      
        except:
            return 0
def name39(d):
    while True:
        try:
            anh1=d.find('39.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name40(d)
                break      
        except:
            return 0
def name40(d):
    while True:
        try:
            anh1=d.find('40.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name41(d)
            else:
                name48(d)
                break      
        except:
            return 0
def name41(d):
    while True:
        try:
            anh1=d.find('41.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name42(d)
                break      
        except:
            return 0
def name42(d):
    while True:
        try:
            anh1=d.find('42.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name43(d)
                break      
        except:
            return 0
def name43(d):
    while True:
        try:
            anh1=d.find('43.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name44(d)
                break      
        except:
            return 0
def name44(d):
    while True:
        try:
            anh1=d.find('44.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name45(d)
                break      
        except:
            return 0
def name45(d):
    while True:
        try:
            anh1=d.find('45.png')
            if anh1>[(0,0)]:
                d.click(328,856)
                name46(d)
                break      
        except:
            return 0
def name46(d):
    while True:
        try:
            anh1=d.find('46.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                sleep(2)
                d.click(273,153)
                name47(d)
                break      
        except:
            return 0
def name47(d):
    while True:
        try:
            anh1=d.find('39.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name40(d)
                break      
        except:
            return 0
def name48(d):
    while True:
        try:
            anh1=d.find('48.png')
            if anh1>[(0,0)]:
                d.key(92)
                name49(d)
                break      
        except:
            return 0
def name49(d):
    while True:
        try:
            anh1=d.find('49.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name50(d)
                break      
        except:
            return 0
def name50(d):
    while True:
        try:
            anh1=d.find('50.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name51(d)
                break      
        except:
            return 0
def name51(d):
    while True:
        try:
            anh1=d.find('51.png')
            if anh1>[(0,0)]:
                d.click(179,209)
                name52(d)
                break      
        except:
            return 0
def name51(d):
    while True:
        try:
            anh1=d.find('51.png')
            if anh1>[(0,0)]:
                d.click(179,209)
                name52(d)
                break      
        except:
            return 0
def name52(d):
    while True:
        try:
            d.write('Taolanyt')
            anh1=d.find('52.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name53(d)
                break      
        except:
            return 0

