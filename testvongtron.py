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
d.screen_capture('KLTT1000')
image = cv2.imread("KLTT1000.png")
gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
ret, thresh = cv2.threshold(gray, 230,255,cv2.THRESH_BINARY)
lower = np.array([0, 0, 140])
upper = np.array([256, 60, 256])
cv2.imshow("B", thresh)
cv2.imwrite('thresh.png',thresh)
image1 = cv2.imread("thresh.png")
hsv = cv2.cvtColor(image1, cv2.COLOR_BGR2HSV)
mask_yellow = cv2.inRange(hsv, lower, upper)
AREA = mask_yellow.shape[0]*mask_yellow.shape[1]/10800
contours, _ = cv2.findContours(mask_yellow,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
cv2.drawContours(mask_yellow, contours,-1, (0,255,0),2)# vẽ lại ảnh contour vào ảnh gốc
cv2.imshow("C", mask_yellow)
#contours, _ = cv2.findContours(thresh,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)

#AREA = image.shape[0]*image.shape[1]/10800
#dem = 0
#for cnt in contours[:-1]:
#    if cv2.contourArea(cnt) >= AREA:
#        dem+=1
#        cv2.drawContours(image, [cnt], -1, (0,255,0), 2, cv2.LINE_AA)
 #       cv2.drawContours(image, contours,-1, (0,255,0),2)# vẽ lại ảnh contour vào ảnh gốc 
#print(dem)
#cv2.imshow("A", image)
#cv2.imshow("c", thresh)
cv2.waitKey()
cv2.destroyAllWindows()