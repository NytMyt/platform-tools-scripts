from time import sleep
import threading
import random
import time
import numpy as np
import cv2
import tkinter as tk
from tkinter import messagebox
from datetime import datetime
import subprocess
from adbutils import adb  # pip install adbutils

# =============================================
# CẤU HÌNH
# =============================================
FARM_DURATION = 24 * 3600       # 24 giờ
CACHE_SCREEN_SEC = 5.0          # Cache lâu để giảm chụp màn hình nặng

bot_running = {}
start_times = {}
device_frames = {}
device_log_texts = {}

name11_images = ['khoday.png', 'khoday1.png']
name1_clicks = [(29,854),(263,183),(357,85),(300,123),(276,334),(270,470),(235,118),(276,334),(270,470),(29,854)]
name1_images = ['baotien.png','baotien1.png','baotien2.png','baotien4.png']
name2_images = ['luombaotien.png','luombaotien1.png','luombaotien2.png','luombaotien3.png']
name3_images = ['xacnhanbaotien.png','nhattieptheo.png']
name12_image = 'bantatca.png'
name12_extra = (26, 300)

# =============================================
# CLASS ADB - TỐI ƯU KHÔNG LAG
# =============================================
class ADB:
    def __init__(self, serial):
        self.device = adb.device(serial)
        self.last_screen_time = 0
        self.last_screen_gray = None
        self.last_screen_path = f"{serial}.png"
        self.temp_path = "/sdcard/screen.png"

    def capture(self):
        try:
            self.device.shell(f"screencap -p > {self.temp_path}")
            self.device.sync.pull(self.temp_path, self.last_screen_path)
            self.device.shell(f"rm {self.temp_path}")
        except:
            return

        img = cv2.imread(self.last_screen_path)
        if img is not None:
            self.last_screen_gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        self.last_screen_time = time.time()

    def get_screen_gray(self):
        if time.time() - self.last_screen_time > CACHE_SCREEN_SEC:
            self.capture()
        return self.last_screen_gray

    def find(self, img_path, thresh=0.77):
        screen_gray = self.get_screen_gray()
        if screen_gray is None:
            return None

        template = cv2.imread(img_path, cv2.IMREAD_GRAYSCALE)
        if template is None:
            return None

        res = cv2.matchTemplate(screen_gray, template, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(res)

        if max_val >= thresh:
            w, h = template.shape[::-1]
            x = max_loc[0] + w//2 + random.randint(-5,5)
            y = max_loc[1] + h//2 + random.randint(-5,5)
            return (x, y)
        return None

    def click(self, x, y):
        self.device.click(x, y)  # Nhanh, không spawn process

# =============================================
# LOG & UTILS - LOG ÍT HƠN
# =============================================
def log(dev, msg):
    ts = datetime.now().strftime("%H:%M:%S")
    text = f"[{ts}] {msg}\n"
    print(f"[{dev}] {msg}")
    if dev in device_log_texts:
        txt = device_log_texts[dev]
        txt.after(0, lambda: txt.configure(state='normal'))
        txt.after(0, lambda: txt.insert('end', text))
        txt.after(0, lambda: txt.see('end'))
        txt.after(0, lambda: txt.configure(state='disabled'))

def get_devices():
    try:
        return [dev.serial for dev in adb.device_list()]
    except:
        out = subprocess.check_output("adb devices", shell=True).decode()
        return [l.split('\t')[0] for l in out.strip().split('\n')[1:] if '\tdevice' in l]

# =============================================
# BOT LOGIC - CLICK MƯỢT, DELAY THẤP
# =============================================
def farm_cycle(d):
    dev = d.device.serial
    while bot_running.get(dev, False):
        start_times[dev] = time.time()
        log(dev, "Bắt đầu farm 24h")

        cycle_start = time.time()
        while time.time() - cycle_start < FARM_DURATION and bot_running.get(dev, False):
            # Kho đầy / Chiến đấu
            pos = d.find('khoday.png') or d.find('khoday1.png')
            if pos:
                d.click(*pos)
                sleep(random.uniform(0.5, 0.9))
                pos_sale = d.find('bantatca.png')
                if pos_sale:
                    d.click(*pos_sale); sleep(0.6)
                    d.click(*pos_sale); sleep(1.2)
                    d.click(*name12_extra); d.click(*name12_extra)
                    log(dev, "Bán tất cả")
                    sleep(0.8)
                continue

            # Nhận bảo
            for x, y in name1_clicks:
                d.click(x, y)
                sleep(0.25)  # Click liên tục mượt

            pos = None
            for img in name1_images:
                pos = d.find(img)
                if pos:
                    d.click(*pos)
                    log(dev, f"Click vật phẩm tại {pos}")
                    sleep(0.6)
                    break

            if pos:
                pos = None
                for img in name2_images:
                    pos = d.find(img)
                    if pos:
                        d.click(*pos)
                        log(dev, f"Click lượm bảo tại {pos}")
                        sleep(0.6)
                        break

                if pos:
                    pos_next = d.find('nhattieptheo.png')
                    if pos_next:
                        d.click(*pos_next); d.click(*pos_next)
                        log(dev, "Nhất tiếp theo")
                        sleep(0.8)
                        continue
                    pos_confirm = d.find('xacnhanbaotien.png')
                    if pos_confirm:
                        d.click(*pos_confirm); d.click(*pos_confirm)
                        log(dev, "Xác nhận")
                        sleep(0.8)
                        break

            sleep(random.uniform(1.5, 2.5))  # Delay vòng lặp an toàn

        log(dev, "Cycle 24h xong → tiếp tục")

# Countdown update chậm
def countdown(dev):
    while bot_running.get(dev, False):
        if dev in start_times:
            elapsed = time.time() - start_times[dev]
            h = int(elapsed // 3600)
            m = int((elapsed % 3600) // 60)
            s = int(elapsed % 60)
            device_frames[dev].children['timer'].after(0, lambda: device_frames[dev].children['timer'].config(
                text=f"Farm: {h}h {m:02d}m {s:02d}s", fg="#2ecc71"
            ))
        sleep(4)  # Update mỗi 4 giây → giảm lag GUI

def toggle(dev):
    if bot_running.get(dev, False):
        bot_running[dev] = False
        device_frames[dev].children['btn'].config(text="BẬT", bg="#27ae60")
        log(dev, "TẮT BOT")
    else:
        bot_running[dev] = True
        device_frames[dev].children['btn'].config(text="TẮT", bg="#c0392b")
        log(dev, "BẬT BOT - Chạy mượt")
        threading.Thread(target=farm_cycle, args=(ADB(dev),), daemon=True).start()
        threading.Thread(target=countdown, args=(dev,), daemon=True).start()

# GUI
def show_devices():
    devs = get_devices()
    if not devs:
        messagebox.showerror("Lỗi", "Không tìm thấy thiết bị!")
        return

    win = tk.Toplevel()
    win.title("BOT FARM 24H - Mượt")
    win.geometry("1000x700")
    win.configure(bg="#2c3e50")

    canvas = tk.Canvas(win, bg="#2c3e50")
    sb = tk.Scrollbar(win, orient="vertical", command=canvas.yview)
    frame = tk.Frame(canvas, bg="#2c3e50")
    frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0,0), window=frame, anchor="nw")
    canvas.configure(yscrollcommand=sb.set)

    for dev in devs:
        box = tk.Frame(frame, bg="#34495e", bd=3, relief="raised", padx=12, pady=10)
        box.pack(fill="x", padx=20, pady=8)

        tk.Label(box, text=dev, font=("Consolas",13,"bold"), fg="#ecf0f1", bg="#34495e").pack(side="left", padx=10)
        btn = tk.Button(box, text="BẬT", bg="#27ae60", fg="white", width=10,
                        command=lambda d=dev: toggle(d))
        btn.pack(side="left", padx=10)
        timer = tk.Label(box, text="Chưa chạy", font=("Arial",12), fg="#95a5a6", bg="#34495e", width=22)
        timer.pack(side="left", padx=10)

        log_frame = tk.Frame(box, bg="#1e1e1e")
        log_frame.pack(fill="x", pady=5)
        txt = tk.Text(log_frame, height=5, bg="#1e1e1e", fg="#00ff00", font=("Consolas",9))
        txt.pack(side="left", fill="both", expand=True)
        sc = tk.Scrollbar(log_frame, command=txt.yview)
        sc.pack(side="right", fill="y")
        txt.config(yscrollcommand=sc.set, state='disabled')

        device_frames[dev] = box
        device_log_texts[dev] = txt
        box.children['btn'] = btn
        box.children['timer'] = timer
        log(dev, "Sẵn sàng - Chạy mượt")

    canvas.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")

if __name__ == "__main__":
    root = tk.Tk()
    root.title("BOT FARM 24H - Mượt")
    root.geometry("320x180")
    root.configure(bg="#2c3e50")
    tk.Label(root, text="BOT FARM 24H", font=("Arial",16,"bold"), fg="white", bg="#2c3e50").pack(pady=20)
    tk.Button(root, text="Mở danh sách thiết bị", command=show_devices, bg="#3498db", fg="white", width=25, height=2).pack(pady=10)
    threading.Thread(target=show_devices, daemon=True).start()
    root.mainloop()