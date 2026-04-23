from time import sleep
import threading
import pyautogui as pag
import os, time, sys
import random
try:
    import numpy as np
    import cv2
except:
    os.system("pip install opencv-python numpy")
import numpy as np
import cv2

# === GUI ĐƠN GIẢN ===
import tkinter as tk
from tkinter import ttk, messagebox

class ADB:
    def scroll(self,x1,y1,x2,y2):
        os.system(f"adb -s {self.handle} shell input swipe {x1} {y1} {x2} {y2}")
    def xoadulieu(self,package):
        os.system(f"adb -s {self.handle} shell pm clear {package}")
    def tatapp(self,package):
        os.system(f"adb -s {self.handle} shell am force-stop {package}")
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

# =============================================
# GUI CHỌN THIẾT BỊ ADB
# =============================================
# =============================================
# GUI CHỌN + BẬT/TẮT TRÊN CÙNG MỘT CỬA SỔ (SIÊU GỌN)
# =============================================
bot_running = {}      # {device: True/False}
bot_threads = {}      # {device: thread}
stop_events = {}      # {device: Event()}

def run_bot_forever(device):
    d = ADB(device)
    stop_event = stop_events[device]
    print(f"Bot đã KHỞI ĐỘNG trên: {device}")
    while not stop_event.is_set():
        if bot_running.get(device, False):
            try:
                name11(d)  # Hàm bot chính của bạn
            except Exception as e:
                print(f"[LỖI {device}] {e}")
                time.sleep(5)
        else:
            time.sleep(1)
    print(f"Bot đã DỪNG: {device}")

def toggle_bot(device, btn, status_label):
    if bot_running[device]:
        # Đang chạy → TẮT
        bot_running[device] = False
        btn.config(text="BẬT", bg="#00ff00", fg="black")
        status_label.config(text="TẮT", fg="#ff4444")
        print(f"ĐÃ TẮT BOT: {device}")
    else:
        # Đang tắt → BẬT
        bot_running[device] = True
        btn.config(text="TẮT", bg="#ff4444", fg="white")
        status_label.config(text="CHẠY", fg="#00ff00")
        print(f"ĐÃ BẬT BOT: {device}")
        
        # Chỉ khởi động thread 1 lần duy nhất
        if device not in bot_threads:
            stop_events[device] = threading.Event()
            thread = threading.Thread(target=run_bot_forever, args=(device,), daemon=True)
            bot_threads[device] = thread
            thread.start()
import subprocess

def get_adb_devices():
    try:
        result = subprocess.check_output("adb devices", shell=True).decode("utf-8", errors="ignore")
        devices = []
        for line in result.strip().split('\n')[1:]:
            if '\tdevice' in line:
                dev_id = line.split('\t')[0].strip()
                if dev_id and not dev_id.startswith("List"):  # tránh dòng "List of devices"
                    devices.append(dev_id)
        return devices
    except Exception as e:
        print(f"Lỗi ADB: {e}")
        return []

# === SAU ĐÓ MỚI ĐẾN PHẦN GUI CHỌN THIẾT BỊ ===
def select_adb_devices():
    devices_list = get_adb_devices()   # Bây giờ hàm này đã tồn tại!
    # ... phần còn lại giữ nguyên
def refresh_devices():
    for widget in device_frame.winfo_children():
        widget.destroy()
    
    devices = get_adb_devices()
    
    if not devices:
        tk.Label(device_frame, text="Không tìm thấy thiết bị ADB!\nCắm điện thoại + bật USB Debugging", 
                 fg="red", bg="#1e1e1e", font=("Arial", 12)).pack(pady=50)
        return

    # Sắp xếp thiết bị để dễ nhìn
    devices.sort()

    for i, dev in enumerate(devices):
        # Tạo frame cho từng thiết bị
        frame = tk.Frame(device_frame, bg="#2c3e50", relief="flat", pady=6, padx=10)
        frame.pack(fill="x", pady=2, padx=8)

        # STT
        tk.Label(frame, text=f"{i+1:2d}.", font=("Consolas", 11, "bold"), 
                 fg="#8888ff", bg="#2c3e50", width=4).pack(side="left")

        # Tên thiết bị
        tk.Label(frame, text=dev, font=("Arial", 10, "bold"), 
                 fg="#ffff00", bg="#2c3e50", anchor="w", width=32).pack(side="left", padx=5)

        # Trạng thái
        status = tk.Label(frame, text="TẮT", font=("Arial", 10, "bold"), 
                          fg="#ff4444", bg="#2c3e50", width=6)
        status.pack(side="left", padx=10)

        # Nút BẬT/TẮT
        btn = tk.Button(frame, text="BẬT", bg="#00ff00", fg="black", 
                        width=8, height=1, font=("Arial", 10, "bold"),
                        command=lambda d=dev, b=btn, s=status: toggle_bot(d, b, s))
        btn.pack(side="right", padx=5)

        # Khởi tạo trạng thái ban đầu
        bot_running[dev] = False
        if dev not in stop_events:
            stop_events[dev] = threading.Event()

    # Cập nhật số lượng thiết bị
    count_label.config(text=f"Đã phát hiện: {len(devices)} thiết bị")

# =============================================
# TẠO GIAO DIỆN CHÍNH
# =============================================
def open_main_gui():
    global device_frame, count_label
    win = tk.Tk()
    win.title("BOT FARM PRO - HỖ TRỢ 100 THIẾT BỊ")
    win.geometry("720x900")
    win.configure(bg="#1e1e1e")

    # Tiêu đề
    tk.Label(win, text="BOT FARM MULTI-DEVICE", font=("Arial", 18, "bold"), 
             fg="#00ff00", bg="#1e1e1e").pack(pady=10)

    # Số lượng thiết bị
    count_label = tk.Label(win, text="Đang quét thiết bị...", font=("Arial", 12), 
                           fg="#8888ff", bg="#1e1e1e")
    count_label.pack(pady=5)

    # Nút làm mới
    btn_frame = tk.Frame(win, bg="#1e1e1e")
    btn_frame.pack(pady=10)
    tk.Button(btn_frame, text="LÀM MỚI DANH SÁCH", command=refresh_devices,
              bg="#ff9800", fg="white", font=("Arial", 12, "bold"), width=20, height=2).pack(side="left", padx=10)
    tk.Button(btn_frame, text="THOÁT", command=win.destroy,
              bg="#f44336", fg="white", font=("Arial", 12, "bold"), width=10, height=2).pack(side="left", padx=10)

    # Khu vực danh sách thiết bị (có thanh cuộn)
    canvas = tk.Canvas(win, bg="#1e1e1e", highlightthickness=0)
    scrollbar = tk.Scrollbar(win, orient="vertical", command=canvas.yview, bg="#333")
    canvas.configure(yscrollcommand=scrollbar.set)

    scrollbar.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True, padx=10, pady=10)

    device_frame = tk.Frame(canvas, bg="#1e1e1e")
    canvas.create_window((0, 0), window=device_frame, anchor="nw")

    device_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

    # Tự động làm mới lần đầu
    win.after(1000, refresh_devices)

# Tự động mở giao diện khi chạy
threading.Thread(target=open_main_gui, daemon=True).start()
# CÁC HÀM BOT CHÍNH (giữ nguyên hoàn toàn)
# =============================================

def name11(d):
    while True: 
        try:
            print('Đang chờ "kiem tra kho tien"...')
            anh1 = d.find('khoday.png')
            anh2 = d.find('khoday1.png')
            if anh1 or anh2:
                anh_chon = anh1 or anh2 
                x, y = anh_chon[0]
                center_x = x + 25  
                center_y = y + 25  
                d.click(anh_chon[0][0],anh_chon[0][1])
                print(f'Đã click "Kho chứa" tại ({center_x}, {center_y})')
                time.sleep(random.uniform(1, 2))
                name12(d)
                break
            else:
                print('kho không đầy → Quay lại name1')
                name1(d)
                break  
        except Exception as e:
            print(f'Lỗi name11: {e}')
            return 0

def name12(d):
    while True:
        try:
            print('Đang chờ "kiem tra ban tất cả"...')
            anh1 = d.find('bantatca.png')
            if anh1:
                anh_chon = anh1
                x, y = anh_chon[0]
                center_x = x + 25  
                center_y = y + 25  
                d.click(anh_chon[0][0],anh_chon[0][1])
                sleep(2)
                d.click(26,300)
                print(f'Đã click "Kho chứa" tại ({center_x}, {center_y})')
                time.sleep(random.uniform(1, 2))
                name11(d)
                break
            else:
                print('kho không đầy → Quay lại name1')
                name1(d)
                break  
        except Exception as e:
            print(f'Lỗi name12: {e}')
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
            anh1=d.find('baotien.png')
            if anh1>[(0,0)]:      
                d.click(anh1[0][0],anh1[0][1])
                print('da click vi tri luon bao tien')
                sleep(1)
                name2(d)
                break
        except Exception as e:
            print(f'Lỗi name1: {e}')
            break
def name2(d):
    while True:
        try:
            print('Đang chờ "Luôn bao tiền"...')
            anh1 = d.find('luombaotien.png')
            anh2 = d.find('luombaotien1.png')
            anh3 = d.find('luombaotien2.png')
            anh4 = d.find('luombaotien3.png')
            if anh1 or anh2 or anh3 or anh4:
                anh_chon = anh1 or anh2 or anh3 or anh4
                x, y = anh_chon[0]
                center_x = x + 25  
                center_y = y + 25  
                d.click(center_x, center_y)
                print(f'Đã click "Luôn bao" tại ({center_x}, {center_y})')
                time.sleep(random.uniform(1, 2))
                name3(d)
                break
            else:
                print('Không thấy nút → Quay lại name11')
                name11(d)
                break
        except Exception as e:
            print(f'Lỗi name2: {e}')
            time.sleep(2)
            break  # NGĂN ĐỆ QUY TRONG MỌI TRƯỜNG HỢP
def name3(d):
    while True:
        try:
            print('Đang chờ "Xác nhận"...')
            anh1 = d.find('xacnhanbaotien.png')
            anh2 = d.find('nhattieptheo.png')
            anh_chon = anh2 or anh1
            if anh_chon == anh2:
                x, y = anh_chon[0]
                center_x = x + 25
                center_y = y + 25
                d.click(center_x, center_y)
                print(f'Đã click "Xác nhận di tiep " tại ({center_x}, {center_y})')
                time.sleep(random.uniform(1, 2))
                name2(d)
                break
            if anh_chon == anh1:
                x, y = anh_chon[0]
                center_x = x + 25
                center_y = y + 25
                d.click(center_x, center_y)
                print(f'Đã click "Xác nhận quay ve " tại ({center_x}, {center_y})')
                time.sleep(random.uniform(1, 2))
                name11(d)
                break
        except Exception as e:
            print(f'Lỗi name3: {e}')
            break

# =============================================
# GUI CHỈNH SỬA (giữ nguyên hoàn toàn)
# =============================================

name11_images = ['khoday.png', 'khoday1.png']
name1_clicks = [(29,854), (263,183), (357,85), (300,123), (276,334), (270,470), (235,118), (276,334), (270,470), (276,334), (270,470), (29,854)]
name1_image = 'baotien.png'
name2_images = ['luombaotien.png', 'luombaotien1.png', 'luombaotien2.png', 'luombaotien3.png']
name3_images = ['xacnhanbaotien.png', 'nhattieptheo.png']
name12_image = 'bantatca.png'
name12_extra = (26, 300)

def edit_name11():
    win = tk.Toplevel()
    win.title("Chỉnh name11")
    win.geometry("350x200")
    tk.Label(win, text="Ảnh 1:").pack(); e1 = tk.Entry(win); e1.insert(0, "khoday.png"); e1.pack()
    tk.Label(win, text="Ảnh 2:").pack(); e2     = tk.Entry(win); e2.insert(0, "khoday1.png"); e2.pack()
    def save():
        global name11_images
        name11_images = [e1.get().strip(), e2.get().strip()]
        messagebox.showinfo("OK", "Đã cập nhật name11!")
        win.destroy()
    tk.Button(win, text="CẬP NHẬT", command=save, bg="green", fg="white").pack(pady=10)

def edit_name1():
    win = tk.Toplevel()
    win.title("Chỉnh name1 - Click & Ảnh")
    win.geometry("400x500")
    clicks = name1_clicks
    entries = []
    for i, (x, y) in enumerate(clicks):
        frame = tk.Frame(win)
        frame.pack()
        e1 = tk.Entry(frame, width=6); e1.insert(0, x); e1.pack(side='left')
        e2 = tk.Entry(frame, width=6); e2.insert(0, y); e2.pack(side='left')
        tk.Label(frame, text=f"Click {i+1}").pack(side='left')
        entries.append((e1, e2))
    tk.Label(win, text="Ảnh tìm:").pack()
    img_entry = tk.Entry(win); img_entry.insert(0, name1_image); img_entry.pack()
    def save():
        global name1_clicks, name1_image
        name1_clicks = [(int(e1.get()), int(e2.get())) for e1, e2 in entries]
        name1_image = img_entry.get().strip()
        messagebox.showinfo("OK", "Đã cập nhật name1!")
        win.destroy()
    tk.Button(win, text="CẬP NHẬT", command=save, bg="green", fg="white").pack(pady=10)

def edit_name2():
    win = tk.Toplevel()
    win.title("Chỉnh name2 - Luôn bao")
    win.geometry("350x250")
    imgs = name2_images
    entries = []
    for img in imgs:
        e = tk.Entry(win); e.insert(0, img); e.pack(); entries.append(e)
    def save():
        global name2_images
        name2_images = [e.get().strip() for e in entries if e.get().strip()]
        messagebox.showinfo("OK", "Đã cập nhật name2!")
        win.destroy()
    tk.Button(win, text="CẬP NHẬT", command=save, bg="green", fg="white").pack(pady=10)

def edit_name3():
    win = tk.Toplevel()
    win.title("Chỉnh name3 - Xác nhận")
    win.geometry("300x150")
    imgs = name3_images
    entries = []
    for img in imgs:
        e = tk.Entry(win); e.insert(0, img); e.pack(); entries.append(e)
    def save():
        global name3_images
        name3_images = [e.get().strip() for e in entries if e.get().strip()] #e.get().strip()
        messagebox.showinfo("OK", "Đã cập nhật name3!")
        win.destroy()
    tk.Button(win, text="CẬP NHẬT", command=save, bg="green", fg="white").pack(pady=10)

def edit_name12():
    win = tk.Toplevel()
    win.title("Chỉnh name12 - Bán tất cả")
    win.geometry("350x200")
    tk.Label(win, text="Ảnh bán:").pack(); e_img = tk.Entry(win); e_img.insert(0, name12_image); e_img.pack()
    tk.Label(win, text="Click thêm (x,y):").pack()
    frame = tk.Frame(win); frame.pack()
    e_x = tk.Entry(frame, width=6); e_x.insert(0, name12_extra[0]); e_x.pack(side='left')
    e_y = tk.Entry(frame, width=6); e_y.insert(0, name12_extra[1]); e_y.pack(side='left')
    def save():
        global name12_image, name12_extra
        name12_image = e_img.get().strip()
        name12_extra = (int(e_x.get()), int(e_y.get()))
        messagebox.showinfo("OK", "Đã cập nhật name12!")
        win.destroy()
    tk.Button(win, text="CẬP NHẬT", command=save, bg="green", fg="white").pack(pady=10)

# =============================================
# GIAO DIỆN CHÍNH
# =============================================
if __name__ == "__main__":
    root = tk.Tk()
    root.title("BOT FARM - NHẤN NÚT ĐỂ CHỈNH")
    root.geometry("300x300")
    root.configure(bg="#2c3e50")

    tk.Label(root, text="BOT FARM TÀI KHOẢN", font=("Arial", 12, "bold"), fg="white", bg="#2c3e50").pack(pady=10)

    tk.Button(root, text="Chỉnh name1", command=edit_name1, width=25, height=2).pack(pady=4)
    tk.Button(root, text="Chỉnh name2", command=edit_name2, width=25, height=2).pack(pady=4)
    tk.Button(root, text="Chỉnh name3", command=edit_name3, width=25, height=2).pack(pady=4)
    tk.Button(root, text="Chỉnh name11", command=edit_name11, width=25, height=2).pack(pady=4)
    tk.Button(root, text="Chỉnh name12", command=edit_name12, width=25, height=2).pack(pady=4)

    root.mainloop()