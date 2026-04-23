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
from tkinter import simpledialog      # ĐÃ CÓ DÒNG NÀY Ở ĐẦU FILE CHƯA? (BẮT BUỘC!)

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
# =================================  ============
# PHIÊN BẢN THẦN THÁNH: ĐIỀU CHỈNH THỜI GIAN TRỰC TIẾP TRÊN GUI
# =============================================

import subprocess
import time
from datetime import datetime, timedelta

# Biến thời gian ĐỘNG - có thể thay đổi bất kỳ lúc nào
RUN_DURATION = 2 * 3600    # 2 tiếng (sẽ được cập nhật từ GUI)
REST_DURATION = 30         # 30 giây

# Trạng thái
bot_running = {}
in_rest_mode = {}
cycle_end_time = {}
device_frames = {}

# Biến GUI điều chỉnh thời gian
run_hours_var = None
run_mins_var = None
rest_secs_var = None
current_control_window = None

def disconnect_adb_all():
    if messagebox.askyesno("Ngắt ADB", "Bạn có chắc muốn NGẮT TOÀN BỘ kết nối ADB không?\n\nTất cả thiết bị sẽ bị mất kết nối!"):
        os.system("adb kill-server")
        messagebox.showinfo("Thành công", "ADB đã bị ngắt!\nĐang làm sạch giao diện...")
        
        global current_control_window, device_frames
        if current_control_window and tk.Tk()._exists(current_control_window):
            current_control_window.destroy()
        
        device_frames.clear()
        bot_running.clear()
        in_rest_mode.clear()
        cycle_end_time.clear()
        current_control_window = None

def reconnect_adb_all():
    if messagebox.askyesno("Khởi động lại ADB", "Bật lại ADB và quét lại toàn bộ thiết bị?"):
        os.system("adb start-server")
        messagebox.shownp("Đang khởi động...", "ADB đang khởi động lại...\nVui lòng đợi 8-10 giây.", type="ok")
        time.sleep(9)
        # Đóng cửa sổ cũ (nếu còn)
        global current_control_window
        if current_control_window and tk.Tk()._exists(current_control_window):
            current_control_window.destroy()
        # Mở lại giao diện điều khiển
        select_adb_devices()

def get_adb_devices():
    try:
        result = subprocess.check_output("adb devices", shell=True).decode()
        devices = [line.split('\t')[0].strip() for line in result.strip().split('\n')[1:] if '\tdevice' in line]
        return [d for d in devices if d]
    except:
        return []

def update_global_duration():
    """Cập nhật lại thời gian toàn cục khi người dùng nhấn ÁP DỤNG"""
    global RUN_DURATION, REST_DURATION
    try:
        hrs = int(run_hours_var.get())
        mins = int(run_mins_var.get())
        secs = int(rest_secs_var.get())
        if hrs < 0 or mins < 0 or secs < 0 or mins > 59 or secs > 3600:
            raise ValueError
        RUN_DURATION = hrs * 3600 + mins * 60
        REST_DURATION = secs
        
        messagebox.showinfo("Thành công", 
                            f"Đã cập nhật!\n"
                            f"Farm: {hrs}h{mins:02d}m\n"
                            f"Nghỉ: {secs}s\n"
                            f"Áp dụng ngay cho tất cả thiết bị!")
    except:
        messagebox.showerror("Lỗi", "Vui lòng nhập số hợp lệ!\nGiờ: 0-23, Phút: 0-59, Nghỉ: 1-3600")
def reset_all_config():
    if messagebox.askyesno("Reset toàn bộ", 
                           "Bạn có chắc muốn RESET TOÀN BỘ cấu hình về mặc định không?\n\n"
                           "Tất cả ảnh và tọa độ sẽ trở về như ban đầu!"):
        
        global name11_images, name1_clicks, name1_image
        global name2_images, name3_images, name12_image, name12_extra
        
        # Reset về giá trị mặc định (copy nguyên từ code gốc)
        name11_images = ['khoday.png', 'khoday1.png']
        name1_clicks = [(29,854), (263,183), (357,85), (300,123), (276,334), (270,470), (235,118), (276,334), (270,470), (276,334), (270,470), (29,854)]
        name1_image = 'baotien.png'
        name2_images = ['luombaotien.png', 'luombaotien1.png', 'luombaotien2.png', 'luombaotien3.png']
        name3_images = ['xacnhanbaotien.png', 'nhattieptheo.png']
        name12_image = 'bantatca.png'
        name12_extra = (26, 300)
        
        messagebox.showinfo("Thành công!", "Đã RESET toàn bộ cấu hình về mặc định!\nBạn có thể chỉnh lại nếu cần.")
auto_reset_enabled = False          # Trạng thái bật/tắt tự động reset
auto_reset_thread = None            # Luồng chạy ngầm

def toggle_auto_reset():
    global auto_reset_enabled, auto_reset_thread
    
    if auto_reset_enabled:
        # TẮT tự động reset
        auto_reset_enabled = False
        auto_reset_btn.config(text="BẬT TỰ ĐỘNG RESET", bg="#9b59b6")
        messagebox.showinfo("Tự động Reset", "Đã TẮT chế độ tự động reset cấu hình!")
    else:
        # BẬT tự động reset
        hrs = simpledialog.askinteger("Thời gian Reset", "Nhập số GIỜ giữa 2 lần reset tự động:\n(Ví dụ: 4 = cứ 4 tiếng reset 1 lần)", minvalue=1, maxvalue=24)
        if hrs is None:
            return
        auto_reset_enabled = True
        auto_reset_btn.config(text=f"TỰ ĐỘNG RESET ({hrs}h)", bg="#8e44ad", fg="yellow")
        
        def auto_reset_loop():
            seconds = hrs * 3600
            while auto_reset_enabled:
                time.sleep(seconds)
                if not auto_reset_enabled:
                    break
                # Thực hiện reset (giống như nhấn nút Reset)
                root = tk.Tk()
                root.withdraw()  # Ẩn cửa sổ hỏi
                reset_all_config()  # Gọi hàm reset
                root.destroy()
                print(f"[{datetime.now().strftime('%H:%M:%S')}] ĐÃ TỰ ĐỘNG RESET CẤU HÌNH!")

        auto_reset_thread = threading.Thread(target=auto_reset_loop, daemon=True)
        auto_reset_thread.start()
        messagebox.showinfo("Tự động Reset", f"Đã BẬT!\nCứ {hrs} giờ sẽ tự động reset cấu hình 1 lần.")

def run_bot_cycle(device):
    d = ADB(device)
    while bot_running.get(device, False):
        # === GIAI ĐOẠN FARM ===
        print(f"[{device}] Bắt đầu farm {RUN_DURATION//3600}h{(RUN_DURATION%3600)//60:02d}m...")
        cycle_end_time[device] = datetime.now() + timedelta(seconds=RUN_DURATION)
        in_rest_mode[device] = False
        
        try:
            name11(d)
        except:
            pass

        if not bot_running.get(device, False):
            break

        # === GIAI ĐOẠN NGHỈ ===
        print(f"[{device}] Nghỉ {REST_DURATION}s...")
        cycle_end_time[device] = datetime.now() + timedelta(seconds=REST_DURATION)
        in_rest_mode[device] = True

        for _ in range(REST_DURATION):
            if not bot_running.get(device, False):
                return
            time.sleep(1)

def update_countdown(device):
    frame = device_frames[device]
    timer_lbl = frame.children['timer_lbl']
    status_lbl = frame.children['status_lbl']

    while device in bot_running:
        if not bot_running.get(device, False):
            timer_lbl.config(text="Đã tắt", fg="#e74c3c")
            status_lbl.config(text="Dừng")
            break

        if device not in cycle_end_time:
            time.sleep(0.5)
            continue

        remaining = (cycle_end_time[device] - datetime.now()).total_seconds()
        
        if remaining > 0:
            if in_rest_mode.get(device, False):
                timer_lbl.config(text=f"Nghỉ: {int(remaining)}s", fg="#f39c12")
                status_lbl.config(text="Nghỉ ngơi", fg="#f39c12")
            else:
                hrs = int(remaining // 3600)
                mins = int((remaining % 3600) // 60)
                secs = int(remaining % 60)
                timer_lbl.config(text=f"Còn: {hrs}h{mins:02d}m{secs:02d}s", fg="#2ecc71")
                status_lbl.config(text="Đang farm", fg="#2ecc71")
        else:
            timer_lbl.config(text="Chuẩn bị bật...", fg="#3498db")

        time.sleep(0.5)

def toggle_device(device):
    frame = device_frames[device]
    btn = frame.children['toggle_btn']

    if bot_running.get(device, False):
        bot_running[device] = False
        btn.config(text="BẬT", bg="#27ae60")
    else:
        bot_running[device] = True
        in_rest_mode[device] = False
        btn.config(text="TẮT", bg="#c0392b")
        
        threading.Thread(target=run_bot_cycle, args=(device,), daemon=True).start()
        threading.Thread(target=update_countdown, args=(device,), daemon=True).start()

def start_all(): [toggle_device(d) for d in device_frames if not bot_running.get(d, False)]
def stop_all():  [toggle_device(d) for d in device_frames if bot_running.get(d, False)]

def select_adb_devices():
    global device_frames, run_hours_var, run_mins_var, rest_secs_var

    devices_list = get_adb_devices()
    if not devices_list:
        messagebox.showerror("Lỗi", "Không tìm thấy thiết bị ADB nào!")
        return

    win = tk.Toplevel()
    win.title("TRUNG TÂM ĐIỀU KHIỂN BOT FARM - ĐIỀU CHỈNH THỜI GIAN")
    win.geometry("900x800")
    win.configure(bg="#2c3e50")
    win.grab_set()

    # === TIÊU ĐỀ + ĐIỀU CHỈNH THỜI GIAN ===
    header_frame = tk.Frame(win, bg="#34495e", relief="raised", bd=3)
    header_frame.pack(fill="x", padx=20, pady=15)

    tk.Label(header_frame, text="ĐIỀU CHỈNH CHU KỲ FARM", font=("Arial", 16, "bold"), 
             fg="#f1c40f", bg="#34495e").pack(pady=10)

    time_frame = tk.Frame(header_frame, bg="#34495e")
    time_frame.pack(pady=10)

    tk.Label(time_frame, text="Thời gian farm:", font=("Arial", 12), fg="white", bg="#34495e").grid(row=0, column=0, padx=10)
    run_hours_var = tk.StringVar(value=str(RUN_DURATION // 3600))
    run_mins_var = tk.StringVar(value=str((RUN_DURATION % 3600) // 60))
    tk.Entry(time_frame, textvariable=run_hours_var, width=4, font=("Arial", 12), justify="center").grid(row=0, column=1)
    tk.Label(time_frame, text="giờ", fg="white", bg="#34495e").grid(row=0, column=2)
    tk.Entry(time_frame, textvariable=run_mins_var, width=4, font=("Arial", 12), justify="center").grid(row=0, column=3)
    tk.Label(time_frame, text="phút", fg="white", bg="#34495e").grid(row=0, column=4, padx=10)

    tk.Label(time_frame, text="Thời gian nghỉ:", font=("Arial", 12), fg="white", bg="#34495e").grid(row=1, column=0, padx=10, pady=10)
    rest_secs_var = tk.StringVar(value=str(REST_DURATION))
    tk.Entry(time_frame, textvariable=rest_secs_var, width=8, font=("Arial", 12), justify="center").grid(row=1, column=1, columnspan=2)
    tk.Label(time_frame, text="giây", fg="white", bg="#34495e").grid(row=1, column=3, padx=10)
    tk.Button(time_frame, text="ÁP DỤNG NGAY", command=update_global_duration,
              bg="#e67e22", fg="white", font=("Arial", 12, "bold"), width=15, height=2).grid(row=2, column=0, columnspan=5, pady=15)

    # Nút toàn cục
    btn_frame = tk.Frame(win, bg="#2c3e50")
    btn_frame.pack(pady=12)
    # NÚT RESET MỚI – MÀU CAM ĐẬM, NỔI BẬT
    # NÚT TỰ ĐỘNG RESET MỚI – MÀU TÍM SIÊU CHẤT
    global auto_reset_btn
    auto_reset_btn = tk.Button(btn_frame, text="BẬT TỰ ĐỘNG RESET", command=toggle_auto_reset,
                               bg="#9b59b6", fg="white", font=("Arial", 10, "bold"), width=18, height=2,
                               relief="raised", bd=3)
    auto_reset_btn.pack(side=tk.LEFT, padx=8)
    tk.Button(btn_frame, text="RESET TẤT CẢ", command=reset_all_config,
              bg="#e67e22", fg="white", font=("Arial", 11, "bold"), width=13, height=2,
              relief="raised", bd=4).pack(side=tk.LEFT, padx=10)
    #tk.Button(btn_frame, text="BẬT TẤT CẢ", command=start_all, bg="#27ae60", fg="white", font=("Arial", 12, "bold"), width=15, height=2).pack(side=tk.LEFT, padx=15)
    #tk.Button(btn_frame, text="TẮT TẤT CẢ", command=stop_all, bg="#c0392b", fg="white", font=("Arial", 12, "bold"), width=15, height=2).pack(side=tk.LEFT, padx=15)
    tk.Button(btn_frame, text="NGẮT ADB", command=disconnect_adb_all,
              bg="#e74c3c", fg="white", font=("Arial", 12, "bold"), width=14, height=2).pack(side=tk.LEFT, padx=10)
    tk.Button(btn_frame, text="KẾT NỐI LẠI", command=reconnect_adb_all,
              bg="#3498db", fg="white", font=("Arial", 12, "bold"), width=14, height=2).pack(side=tk.LEFT, padx=10)
    # Danh sách thiết bị
    canvas = tk.Canvas(win, bg="#2c3e50", highlightthickness=0)
    scrollbar = tk.Scrollbar(win, orient="vertical", command=canvas.yview)
    scroll_frame = tk.Frame(canvas, bg="#2c3e50")
    scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)

    for device in devices_list:
        frame = tk.Frame(scroll_frame, bg="#34495e", relief="raised", bd=3, padx=15, pady=10)
        frame.pack(fill="x", padx=25, pady=8)

        tk.Label(frame, text=f" {device}", font=("Consolas", 12, "bold"), fg="#ecf0f1", bg="#34495e").pack(side=tk.LEFT)

        timer_lbl = tk.Label(frame, text="Chưa chạy", font=("Arial", 13, "bold"), fg="#95a5a6", bg="#34495e", width=23)
        timer_lbl.pack(side=tk.RIGHT, padx=10)

        status_lbl = tk.Label(frame, text="Dừng", font=("Arial", 11, "bold"), fg="#e74c3c", bg="#34495e")
        status_lbl.pack(side=tk.RIGHT, padx=20)

        toggle_btn = tk.Button(frame, text="BẬT", bg="#27ae60", fg="white", font=("Arial", 11, "bold"), width=10, height=2,
                               command=lambda d=device: toggle_device(d))
        toggle_btn.pack(side=tk.RIGHT, padx=10)

        frame.children['toggle_btn'] = toggle_btn
        frame.children['timer_lbl'] = timer_lbl
        frame.children['status_lbl'] = status_lbl
        device_frames[device] = frame

        bot_running[device] = False
        in_rest_mode[device] = False

    canvas.pack(side=tk.LEFT, fill="both", expand=True, padx=20, pady=10)
    scrollbar.pack(side=tk.RIGHT, fill="y", padx=(0,20))

    tk.Label(win, text="Tool Pro Farmer • Điều chỉnh thời gian tức thì • Chạy 200+ acc vẫn mượt!", 
             fg="#7f8c8d", bg="#2c3e50", font=("Arial", 9)).pack(pady=10)

    tk.Button(win, text="Đóng", command=win.destroy, bg="#95a5a6", fg="white", width=15).pack(pady=5)

# Tự động mở
threading.Thread(target=select_adb_devices, daemon=True).start()

# =============================================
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