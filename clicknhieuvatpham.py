import os
import cv2
import numpy as np
import time
import random
from threading import Thread
from queue import Queue

class ADB:
    def __init__(self, handle):
        self.handle = handle

    def screen_capture(self, name):
        os.system(f'adb -s {self.handle} exec-out screencap -p > {name}.png')

    def click(self, x, y):
        os.system(f'adb -s {self.handle} shell input tap {int(x)} {int(y)}')

    def find_moi(self, template_pic_name, threshold=0.85):
        self.screen_capture(self.handle)
        screen_path = f"{self.handle}.png"
        screen = cv2.imread(screen_path)
        tpl = cv2.imread(template_pic_name, 0)

        if screen is None or tpl is None:
            return []

        gray = cv2.cvtColor(screen, cv2.COLOR_BGR2GRAY)
        res = cv2.matchTemplate(gray, tpl, cv2.TM_CCOEFF_NORMED)
        loc = np.where(res >= threshold)
        h, w = tpl.shape
        centers = []
        for pt in zip(*loc[::-1]):
            center_x = pt[0] + w // 2
            center_y = pt[1] + h // 2
            centers.append((center_x, center_y))
        return centers


# === HÀM FARM CHÍNH (ĐÃ SỬA LỖI THREAD) ===
def farm_vatpham(d, templates, threshold=0.85):
    print("Bắt đầu farm NHIỀU vật phẩm...")

    running = True
    queue = Queue(maxsize=3)

    # Hàm thread chụp màn hình
    def screencap_thread(queue):  # ← Nhận queue
        while running:
            d.screen_capture(d.handle)
            screen = cv2.imread(f"{d.handle}.png")
            if screen is not None:
                if not queue.full():
                    queue.put(screen)
            time.sleep(0.2)  # 5 FPS

    # TẠO THREAD VÀ TRUYỀN queue VÀO
    Thread(target=screencap_thread, args=(queue,), daemon=True).start()
    #                                 ^^^^^^^^^^^^^^^^ ← ĐÃ SỬA

    try:
        while running:
            if not queue.empty():
                screen = queue.get()

                clicked = False
                for tpl_path, name in templates.items():
                    points = d.find_moi(tpl_path, threshold)
                    if points:
                        print(f"Tìm thấy {len(points)} '{name}'")
                        for x, y in points:
                            d.click(x, y)
                            print(f"   Click ({x}, {y})")
                            time.sleep(random.uniform(0.05, 0.12))
                        clicked = True
                if not clicked:
                    print("Chờ vật phẩm...")
            else:
                time.sleep(0.1)

    except KeyboardInterrupt:
        running = False
        print("Dừng bot")


# === CHẠY BOT ===
if __name__ == "__main__":
    d = ADB('emulator-5554')  # Thay bằng serial thật của bạn

    templates = {
        'luonbaotien.png': 'Luôn bao'
    }
    farm_vatpham(d, templates, threshold=0.65)