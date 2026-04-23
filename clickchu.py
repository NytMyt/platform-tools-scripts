import cv2
import pytesseract
from adbutils import adb
from PIL import Image
import numpy as np
import time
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

# === CÀI ĐẶT ===
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'  # Windows
# Bỏ dòng trên nếu dùng macOS/Linux

TARGET_TEXT = "HELP"  # Chữ bạn muốn click (phân biệt hoa/thường)
CLICK_DELAY = 0.1     # Delay giữa các lần tìm (giây)
CONFIDENCE_THRESHOLD = 60  # % độ tin cậy OCR

# Kết nối thiết bị
d = ADB('emulator-5554')
def find_text_and_click(target_text, confidence=60):
    # 1. Chụp màn hình
    img = d.screen_capture('nyttyt.png')  # PIL Image
    img_cv = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)

    # 2. Dùng pytesseract để lấy dữ liệu OCR
    data = pytesseract.image_to_data(img_cv, output_type=pytesseract.Output.DICT)
    
    n_boxes = len(data['text'])
    for i in range(n_boxes):
        text = data['text'][i].strip()
        conf = int(data['conf'][i])

        # Kiểm tra độ tin cậy và text
        if conf > confidence and target_text.lower() in text.lower():
            # Lấy tọa độ hộp chữ
            x = data['left'][i]
            y = data['top'][i]
            w = data['width'][i]
            h = data['height'][i]

            # Tính tâm
            center_x = x + w // 2
            center_y = y + h // 2

            # Chuyển sang tọa độ thực tế (nếu màn hình bị scale)
            # adbutils tự scale đúng, nhưng an toàn thì dùng:
            screen_width, screen_height = img.size
            click_x = center_x
            click_y = center_y

            print(f"Phát hiện '{text}' tại ({click_x}, {click_y}) - Độ tin: {conf}%")
            
            # 3. Click bằng ADB
            d.click(click_x, click_y)
            return True, (click_x, click_y)

    return False, None

# === VÒNG LẶP CHÍNH ===
print(f"Đang tìm và click vào chữ: '{TARGET_TEXT}'")
while True:
    found, pos = find_text_and_click(TARGET_TEXT, CONFIDENCE_THRESHOLD)
    if found:
        print(f"Clicked tại {pos}")
    else:
        print(".", end="", flush=True)  # Đang tìm...
    
    time.sleep(CLICK_DELAY)