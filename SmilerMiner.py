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
d = ADB('emulator-5556')
def name11(d):
    while True:
        try:
            print('Đang chờ "kiem tra kho tien"...')
            
            # Tìm TẤT CẢ 4 biến hình cùng lúc (nhanh hơn)
            anh1 = d.find('khoday - copy.png')
            anh2 = d.find('khoday1 - copy.png')
            # ✅ KIỂM TRA ĐÚNG: Nếu BẤT KỲ anh nào KHÔNG RỖNG
            if anh1 or anh2:
                # Ưu tiên anh1, nếu không có thì anh2...
                anh_chon = anh1 or anh2 
                
                # TÍNH TÂM để click CHÍNH XÁC
                x, y = anh_chon[0]
                # Giả sử template size 50x50 → điều chỉnh theo ảnh bạn
                center_x = x + 25  
                center_y = y + 25  
                
                d.click(anh_chon[0][0],anh_chon[0][1])
                print(f'✅ Đã click "Kho chứa" tại ({center_x}, {center_y})')
                time.sleep(random.uniform(1, 2))  # Random delay
                name12(d)
                break
            else:
                print('kho không đầy → Quay lại name1')
                name1(d)
                break  # Tránh loop vô tận
        
        except Exception as e:
            print(f'Lỗi name2: {e}')
            return 0
def name1(d):
    while True:
        try:
            print('quay lai tim vi tri luom bao')
            sleep(2)
            d.click(29,854)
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
            anh1=d.find('baotien - Copy.png')
            if anh1>[(0,0)]:      
                d.click(anh1[0][0],anh1[0][1])
                print('da click vi tri luon bao tien')
                sleep(1)
                name2(d)
                break
        except Exception as e:
            print(f'Lỗi name1: {e}')
            return 0
def name2(d):
    while True:
        try:
            print('Đang chờ "Luôn bao tiền"...')
            
            # Tìm TẤT CẢ 4 biến hình cùng lúc (nhanh hơn)
            anh1 = d.find('luombaotien - Copy.png')
            anh2 = d.find('luombaotien1 - Copy.png')
            anh3 = d.find('luombaotien2 - Copy.png')
            anh4 = d.find('luombaotien3 - Copy.png')
            
            # ✅ KIỂM TRA ĐÚNG: Nếu BẤT KỲ anh nào KHÔNG RỖNG
            if anh1 or anh2 or anh3 or anh4:
                # Ưu tiên anh1, nếu không có thì anh2...
                anh_chon = anh1 or anh2 or anh3 or anh4
                
                # TÍNH TÂM để click CHÍNH XÁC
                x, y = anh_chon[0]
                # Giả sử template size 50x50 → điều chỉnh theo ảnh bạn
                center_x = x + 25  
                center_y = y + 25  
                
                d.click(center_x, center_y)
                print(f'✅ Đã click "Luôn bao" tại ({center_x}, {center_y})')
                time.sleep(random.uniform(1, 2))  # Random delay
                name3(d)
                break
            else:
                print('Không thấy nút → Quay lại name1')
                name11(d)
                break  # Tránh loop vô tận
        except Exception as e:
            print(f'Lỗi name2: {e}')
            return 0
def name3(d):
    while True:
        try:
            print('Đang chờ "Xác nhận"...')
            anh1 = d.find('xacnhanbaotien - Copy.png')
            
            # ✅ KIỂM TRA ĐÚNG
            if anh1:  # Tương đương anh1 != []
                x, y = anh1[0]
                center_x = x + 25  # Điều chỉnh theo size ảnh
                center_y = y + 25
                
                d.click(center_x, center_y)
                print(f'✅ Đã click "Xác nhận" tại ({center_x}, {center_y})')
                time.sleep(random.uniform(1, 2))
                name11(d)  # Quay lại farm
                break
        
        except Exception as e:
            print(f'Lỗi name3: {e}')
            return 0
def name12(d):
    while True:
        try:
            print('Đang chờ "kiem tra ban tất cả"...')
            
            # Tìm TẤT CẢ 4 biến hình cùng lúc (nhanh hơn)
            anh1 = d.find('bantatca - Copy.png')
            # ✅ KIỂM TRA ĐÚNG: Nếu BẤT KỲ anh nào KHÔNG RỖNG
            if anh1:
                # Ưu tiên anh1, nếu không có thì anh2...
                anh_chon = anh1
                # TÍNH TÂM để click CHÍNH XÁC
                x, y = anh_chon[0]
                # Giả sử template size 50x50 → điều chỉnh theo ảnh bạn
                center_x = x + 25  
                center_y = y + 25  
            
                d.click(anh_chon[0][0],anh_chon[0][1])
                sleep(2)
                d.click(26,300)
                print(f'✅ Đã click "Kho chứa" tại ({center_x}, {center_y})')
                time.sleep(random.uniform(1, 2))  # Random delay
                name11(d)
                break
            else:
                print('kho không đầy → Quay lại name1')
                name1(d)
                break  # Tránh loop vô tận
        
        except Exception as e:
            print(f'Lỗi name2: {e}')
            return 0
# CHẠY: Gọi name1(d) ở ngoài
name11(d)