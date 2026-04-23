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
d = ADB('emulator-5642')
def name1(d):
    while True:
        try:
            d.xoadulieu('com.kiwibrowser.browser')
            name2(d)
            break      
        except:
            return 0
def name2(d):
    while True:
        try:
            anh1=d.find('kiwi.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name3(d)
                break      
        except:
            return 0
def name3(d):
    while True:
        try:
            anh1=d.find('kiwi1.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name4(d)
                break      
        except:
            return 0
def name4(d):
    while True:
        try:
            anh1=d.find('kiwi2.png')
            if anh1>[(0,0)]:
                sleep(5)
                d.click(114,52)
                sleep(2)
                d.write('gmail.com')
                d.key('66')
                name5(d)
                break      
        except:
            return 0
def name5(d):
    while True:
        try:
            anh1=d.find('kiwi3.png')
            anh2=d.find('kiwi4.png')
            if anh1>[(0,0)]:
                d.key('3')
                sleep(2)
                name55(d)
                break      
        except:
            return 0
def name55(d):
    while True:
        try:
            anh1=d.find('f1.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                sleep(2)
                d.click(40,81)
                d.click(40,81)
                name56(d)
                break      
        except:
            return 0
def name56(d):
    while True:
        try:
            sleep(5)
            anh1=d.find('cut.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                sleep(5)
                d.click(59,100)
                sleep(3)
                d.key('122')
                sleep(2)
                d.key('67')
                sleep(1)
                d.key('3')
                name57(d)
                break
            else:
                sleep(2)
                d.click(40,81)
                d.click(40,81)
                name56(d)      
        except:
            return 0
def name57(d):
    while True:
        try:
            anh1=d.find('kiwi.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name577(d)
                break      
        except:
            return 0
def name577(d):
    while True:
        try:
            sleep(2)
            anh1=d.find('google.png')
            if anh1>[(0,0)]:
                sleep(2)
                d.click(534,274)
                d.write('taolanyt')
                name58(d)
                break      
        except:
            return 0            
def name58(d):
    while True:
        try:
            d.click(534,274)
            d.click(534,274)
            sleep(1)
            anh1=d.find('paste.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name59(d)
                break      
        except:
            return 0
def name59(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('next.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name6(d)
                break      
        except:
            return 0
def name6(d):
    while True:
        try:
            anh1=d.find('kiwi5.png')
            anh2=d.find('kiwi4.png')
            if anh1>[(0,0)]:
                d.write('thach111a')
                d.click(anh2[0][0],anh2[0][1])
                sleep(4)
                name7(d)
                break      
        except:
            return 0
def name7(d):
    while True:
        try:
            d.scroll(901,420,913,161)
            sleep(3)
            anh1=d.find('kiwi6.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name8(d)
                break      
        except:
            return 0
def name8(d):
    while True:
        try:
            sleep(20)
            anh1=d.find('kiwi7.png')
            if anh1>[(0,0)]:
                d.key('3')
                name9(d)
                break 
            else:
                d.click(929,50) 
                d.click(929,50) 
                sleep(5)
                name9(d)
        except:
            return 0
def name9(d):
    while True:
        try:
            d.xoadulieu('com.badbeans.immortalrising2')
            sleep(2)
            anh1=d.find('imr1.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                sleep(10)
                name10(d)
                break      
        except:
            return 0
def name10(d):
    while True:
        try:
            sleep(20)
            anh1=d.find('imr2.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                sleep(3)
                name100(d)
                break  
            else:
                name99(d)
                break    
        except:
            return 0
def name100(d):
    while True:
        try:
            sleep(5)
            anh1=d.find('imr222.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                sleep(2)
                name11(d)
                break  
            else:
                name99(d)   
        except:
            return 0
def name99(d):
    while True:
        try:
            anh1=d.find('loi2.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name9(d)
                break 
            else:
                d.xoadulieu('com.badbeans.immortalrising2')
                name9(d)
        except:
            return 0
def name11(d):
    while True:
        try:
            sleep(5)
            anh1=d.find('imr3.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                sleep(3)
                name12(d)
                break 
            else:
                name9(d)     
        except:
            return 0
def name12(d):
    while True:
        try:
            sleep(5)
            anh1=d.find('imr4.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                sleep(5)
                name13(d)
                break    
            else:
                name9(d)  
        except:
            return 0
def name13(d):
    while True:
        try:
            anh1=d.find('imr5.png')
            sleep(3)
            if anh1>[(0,0)]:
                d.click(617,232)
                sleep(3)
                name14(d)
                break      
        except:
            return 0
def name14(d):
    while True:
        try:
            sleep(3)
            anh1=d.find('imr6.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                sleep(5)
                name15(d)
                break
            else:
                 sleep(3) 
                 d.click(802,430)
                 name15(d)  
        except:
            return 0
def name15(d):
    while True:
        try:
            sleep(3)
            anh1=d.find('imr7.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                sleep(5)
                name16(d)
                break  
            else:
                sleep(3) 
                d.click(591,482)
                name16(d)  
        except:
            return 0
def name16(d):
    while True:
        try:
            sleep(10)
            anh1=d.find('imr8.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                sleep(5)
                name17(d)
                break 
            else:
                d.key('3')
                sleep(2)
                name1(d)     
        except:
            return 0
def name17(d):
    while True:
        try:
            sleep(3)
            d.key('3')
            name18(d)
            break      
        except:
            return 0
def name18(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr9.png')
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                sleep(3)
                name19(d)
                break      
        except:
            return 0
def name19(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr10.png')
            sleep(3)
            if anh1>[(0,0)]:
                d.click(843,50)
                sleep(3)
                d.click(137,48)
                sleep(2)
                d.write('https://immortalrising2.com/?referral=P3exR1vLDV')
                d.key('66')
                sleep(6)
                name20(d)
                break      
        except:
            return 0
def name20(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr11.png')
            sleep(6)
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                sleep(3)
                name21(d)
                break
            else:
                sleep(1)  
                d.click(932,48) 
                sleep(1) 
                d.click(932,48)
                name20(d)      
        except:
            return 0
def name21(d):
    while True:
        try:
            sleep(5)
            anh1=d.find('imr12.png')
            sleep(3)
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                sleep(3)
                name22(d)
                break    
            else :
                name19(d)  
        except:
            return 0
def name22(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr13.png')
            sleep(3)
            if anh1>[(0,0)]:
                d.click(556,267)
                sleep(3)
                name23(d)
                break      
        except:
            return 0
def name23(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr14.png')
            sleep(3)
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                sleep(3)
                name24(d)
                break 
            else:
                d.click(663,456)  
                name24(d)   
        except:
            return 0
def name24(d):
    while True:
        try:
            sleep(5)
            anh1=d.find('imr15.png')
            sleep(3)
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                sleep(3)
                name25(d)
                break  
            else:
                d.key('4') 
                sleep(2)
                d.click(768,452)
                name24(d)       
        except:
            return 0
def name25(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr16.png')
            sleep(2)
            if anh1>[(0,0)]:
                d.key('93')
                sleep(1)
                d.key('93')
                sleep(1)
                name26(d)
                break      
        except:
            return 0
def name26(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr17.png')
            anh2=d.find('imr170.png')
            sleep(2)
            if anh1>[(0,0)]:
                d.click(891,524)
                name27(d)
                break      
        except:
            return 0
def name27(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr18.png')
            sleep(2)
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name28(d)
                break      
        except:
            return 0
def name28(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr19.png')
            sleep(2)
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name29(d)
                break      
        except:
            return 0
def name29(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr190.png')
            sleep(2)
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                sleep(1)
                name30(d)
                break      
        except:
            return 0
def name30(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr191.png')
            sleep(3)
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name31(d)
                break      
        except:
            return 0
def name31(d):
    while True:
        try:
            sleep(5)
            d.click(177,521)
            sleep(5)
            anh1=d.find('imr192.png')
            if anh1>[(0,0)]:
                d.click(620,457)
                name32(d)
                break 
            else:
                name31(d)     
        except:
            return 0
def name32(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr193.png')
            sleep(2)
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                sleep(1)
                name33(d)
                break      
        except:
            return 0
def name33(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr194.png')
            sleep(2)
            if anh1>[(0,0)]:
                d.click(anh1[0][0],anh1[0][1])
                name34(d)
                break      
        except:
            return 0
def name34(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr16.png')
            sleep(2)
            if anh1>[(0,0)]:
                d.key('93')
                sleep(1)
                d.key('93')
                sleep(1)
                name35(d)
                break      
        except:
            return 0
def name35(d):
    while True:
        try:
            sleep(1)
            anh1=d.find('imr17.png')
            anh2=d.find('imr170.png')
            sleep(2)
            if anh1>[(0,0)]:
                d.click(891,524)
                sleep(5)
                name1(d)
                break      
        except:
            return 0
name1(d)

