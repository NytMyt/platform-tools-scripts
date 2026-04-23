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

# === GUI ===
import tkinter as tk
from tkinter import ttk, messagebox
from tkinter import simpledialog, filedialog
from datetime import datetime, timedelta
import subprocess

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
# BIẾN TOÀN CỤC
# =============================================
RUN_DURATION = 2 * 3600
REST_DURATION = 30

bot_running = {}
in_rest_mode = {}
cycle_end_time = {}
device_frames = {}
device_log_texts = {}
# THÊM: Lưu đường dẫn file .py đang chạy trên từng thiết bị
device_python_file = {}   # {device_id: "C:/bot/acc1.py"}
device_python_thread = {} # {device_id: thread_object}

run_hours_var = run_mins_var = rest_secs_var = None
current_control_window = None
auto_reset_btn = None

# =============================================
# HÀM LOG CHO TỪNG THIẾT BỊ
# =============================================
def log_device(device, message):
    timestamp = datetime.now().strftime("%H:%M:%S")
    text = f"[{timestamp}] {message}\n"
    print(f"[{device}] {message}")
    if device in device_log_texts:
        txt = device_log_texts[device]
        txt.configure(state='normal')
        txt.insert('end', text)
        txt.see('end')
        txt.configure(state='disabled')

# =============================================
# === MỚI: CHẠY VÀ TẮT FILE .PY TRÊN TỪNG THIẾT BỊ ===
# =============================================
def run_python_file_on_device(device):
    if device in device_python_thread and device_python_thread[device].is_alive():
        log_device(device, "Đã có file .py đang chạy!")
        return
    
    file_path = filedialog.askopenfilename(
        title=f"Chọn file .py cho {device}",
        filetypes=[("Python files", "*.py"), ("All files", "*.*")]
    )
    if not file_path:
        return

    device_python_file[device] = file_path
    file_name = os.path.basename(file_path)

    def runner():
        log_device(device, f"Đang chạy: {file_name}")
        # Copy file vào điện thoại (nếu cần) hoặc chạy trực tiếp nếu đã có Termux, UserLAnd, v.v.
        # Cách phổ biến nhất: dùng Termux + python
        cmd = f'adb -s {device} shell "python /sdcard/{file_name}"'
        # Nếu bạn chưa copy file vào máy → tự động push
        push_cmd = f'adb -s {device} push "{file_path}" /sdcard/{file_name}'
        os.system(push_cmd)
        time.sleep(1)
        process = subprocess.Popen(cmd, shell=True)
        device_python_thread[device] = process
        process.wait()
        if device in device_python_thread:
            del device_python_thread[device]
        log_device(device, f"Đã dừng: {file_name}")

    thread = threading.Thread(target=runner, daemon=True)
    thread.start()
    device_python_thread[device] = thread
    log_device(device, f"Bắt đầu chạy file: {file_name}")

def stop_python_file_on_device(device):
    if device not in device_python_thread:
        log_device(device, "Không có file .py nào đang chạy")
        return
    
    # Cách dừng: kill process python trên thiết bị
    os.system(f'adb -s {device} shell "pkill python"')
    os.system(f'adb -s {device} shell "pkill python3"')
    log_device(device, "ĐÃ TẮT file .py trên thiết bị")
    
    if device in device_python_thread:
        del device_python_thread[device]
    if device in device_python_file:
        del device_python_file[device]

# =============================================
# ADB + GUI TOÀN CỤC
# =============================================
def disconnect_adb_all():
    if messagebox.askyesno("Ngắt ADB", "Ngắt toàn bộ kết nối ADB?"):
        os.system("adb kill-server")
        messagebox.showinfo("Thành công", "ADB đã ngắt!")
        global current_control_window
        if current_control_window and tk.Tk.winfo_exists(current_control_window):
            current_control_window.destroy()
        device_frames.clear(); bot_running.clear(); in_rest_mode.clear(); cycle_end_time.clear(); device_log_texts.clear()
        device_python_file.clear(); device_python_thread.clear()
        current_control_window = None

def reconnect_adb_all():
    if messagebox.askyesno("Khởi động lại ADB", "Bật lại ADB và quét thiết bị?"):
        os.system("adb start-server")
        messagebox.showinfo("Đang khởi động...", "Đang khởi động ADB... chờ 9s")
        time.sleep(9)
        if current_control_window and tk.Tk.winfo_exists(current_control_window):
            current_control_window.destroy()
        select_adb_devices()

def get_adb_devices():
    try:
        result = subprocess.check_output("adb devices", shell=True).decode()
        lines = [l.split('\t')[0].strip() for l in result.strip().split('\n')[1:] if '\tdevice' in l]
        return [d for d in lines if d]
    except:
        return []

def update_global_duration():
    global RUN_DURATION, REST_DURATION
    try:
        hrs = int(run_hours_var.get())
        mins = int(run_mins_var.get())
        secs = int(rest_secs_var.get())
        if hrs < 0 or mins < 0 or secs < 0 or mins > 59 or secs > 3600:
            raise ValueError
        RUN_DURATION = hrs*3600 + mins*60
        REST_DURATION = secs
        messagebox.showinfo("OK", f"Đã cập nhật!\nFarm: {hrs}h{mins:02d}m\nNghỉ: {secs}s")
    except:
        messagebox.showerror("Lỗi", "Nhập số hợp lệ!")

def reset_all_config():
    if messagebox.askyesno("Reset", "Reset toàn bộ cấu hình về mặc định?"):
        global name11_images, name1_clicks, name1_image, name2_images, name3_images, name12_image, name12_extra
        name11_images = ['khoday.png', 'khoday1.png']
        name1_clicks = [(29,854),(263,183),(357,85),(300,123),(276,334),(270,470),(235,118),(276,334),(270,470),(276,334),(270,470),(29,854)]
        name1_image = ['baotien.png','baotien1.png','baotien2.png','baotien4.png']
        name2_images = ['luombaotien.png','luombaotien1.png','luombaotien2.png','luombaotien3.png','luombaotien4.png']
        name3_images = ['xacnhanbaotien.png','nhattieptheo.png']
        name12_image = 'bantatca.png'
        name12_extra = (26, 300)
        messagebox.showinfo("OK", "Reset thành công!")

auto_reset_enabled = False
auto_reset_thread = None

def toggle_auto_reset():
    global auto_reset_enabled, auto_reset_thread, auto_reset_btn
    if auto_reset_enabled:
        auto_reset_enabled = False
        auto_reset_btn.config(text="BẬT TỰ ĐỘNG RESET", bg="#9b59b6", fg="white")
    else:
        hrs = simpledialog.askinteger("Auto Reset", "Cứ bao nhiêu giờ reset 1 lần?", minvalue=1, maxvalue=24)
        if not hrs: return
        auto_reset_enabled = True
        auto_reset_btn.config(text=f"AUTO RESET ({hrs}h)", bg="#8e44ad", fg="yellow")
        def loop():
            while auto_reset_enabled:
                time.sleep(hrs*3600)
                if not auto_reset_enabled: break
                reset_all_config()
                for d in device_frames: log_device(d, "TỰ ĐỘNG RESET CẤU HÌNH")
        auto_reset_thread = threading.Thread(target=loop, daemon=True)
        auto_reset_thread.start()

# =============================================
# BOT CYCLE
# =============================================
def run_bot_cycle(device):
    d = ADB(device)
    while bot_running.get(device, False):
        log_device(device, f"Bắt đầu farm {RUN_DURATION//3600}h{(RUN_DURATION%3600)//60:02d}m")
        cycle_end_time[device] = datetime.now() + timedelta(seconds=RUN_DURATION)
        in_rest_mode[device] = False
        try:
            name11(d)
        except Exception as e:
            log_device(device, f"Lỗi farm: {e}")

        if not bot_running.get(device, False): break

        log_device(device, f"Nghỉ {REST_DURATION}s")
        cycle_end_time[device] = datetime.now() + timedelta(seconds=REST_DURATION)
        in_rest_mode[device] = True
        for i in range(REST_DURATION):
            if not bot_running.get(device, False): return
            if i%10==0 or i<10:
                log_device(device, f"Đang nghỉ... còn {REST_DURATION-i}s")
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
            time.sleep(0.5); continue
        rem = (cycle_end_time[device] - datetime.now()).total_seconds()
        if rem > 0:
            if in_rest_mode.get(device, False):
                timer_lbl.config(text=f"Nghỉ: {int(rem)}s", fg="#f39c12")
                status_lbl.config(text="Nghỉ ngơi", fg="#f39c12")
            else:
                h,m,s = int(rem//3600), int((rem%3600)//60), int(rem%60)
                timer_lbl.config(text=f"Còn: {h}h{m:02d}m{s:02d}s", fg="#2ecc71")
                status_lbl.config(text="Đang farm", fg="#2ecc71")
        time.sleep(0.5)

def toggle_device(device):
    if bot_running.get(device, False):
        bot_running[device] = False
        device_frames[device].children['toggle_btn'].config(text="BẬT", bg="#27ae60")
        log_device(device, "ĐÃ TẮT BOT")
    else:
        bot_running[device] = True
        in_rest_mode[device] = False
        device_frames[device].children['toggle_btn'].config(text="TẮT", bg="#c0392b")
        log_device(device, "ĐÃ BẬT BOT")
        threading.Thread(target=run_bot_cycle, args=(device,), daemon=True).start()
        threading.Thread(target=update_countdown, args=(device,), daemon=True).start()

# =============================================
# GIAO DIỆN ĐIỀU KHIỂN + LOG RIÊNG TỪNG MÁY
# =============================================
def select_adb_devices():
    global run_hours_var, run_mins_var, rest_secs_var, current_control_window
    devs = get_adb_devices()
    if not devs:
        messagebox.showerror("Lỗi", "Không tìm thấy thiết bị ADB!")
        return
    win = tk.Toplevel()
    current_control_window = win
    win.title("BOT FARM PRO - LOG RIÊNG TỪNG MÁY")
    win.geometry("1200x900")
    win.configure(bg="#2c3e50")

    # Header thời gian
    header = tk.Frame(win, bg="#34495e", relief="raised", bd=3)
    header.pack(fill="x", padx=20, pady=15)
    tk.Label(header, text="ĐIỀU CHỈNH THỜI GIAN", font=("Arial",16,"bold"), fg="#f1c40f", bg="#34495e").pack(pady=10)
    tf = tk.Frame(header, bg="#34495e")
    tf.pack(pady=10)
    tk.Label(tf, text="Farm:", fg="white", bg="#34495e").grid(row=0,column=0)
    run_hours_var = tk.StringVar(value=str(RUN_DURATION//3600))
    run_mins_var = tk.StringVar(value=str((RUN_DURATION%3600)//60))
    tk.Entry(tf, textvariable=run_hours_var, width=4).grid(row=0,column=1)
    tk.Label(tf, text="giờ", fg="white", bg="#34495e").grid(row=0,column=2)
    tk.Entry(tf, textvariable=run_mins_var, width=4).grid(row=0,column=3)
    tk.Label(tf, text="phút", fg="white", bg="#34495e").grid(row=0,column=4,padx=20)
    tk.Label(tf, text="Nghỉ:", fg="white", bg="#34495e").grid(row=1,column=0,pady=5)
    rest_secs_var = tk.StringVar(value=str(REST_DURATION))
    tk.Entry(tf, textvariable=rest_secs_var, width=8).grid(row=1,column=1,columnspan=2)
    tk.Label(tf, text="giây", fg="white", bg="#34495e").grid(row=1,column=3)
    tk.Button(tf, text="ÁP DỤNG NGAY", command=update_global_duration, bg="#e67e22", fg="white", font=("Arial",12,"bold")).grid(row=2,column=0,columnspan=5,pady=10)

    # Nút toàn cục
    btns = tk.Frame(win, bg="#2c3e50")
    btns.pack(pady=8)
    global auto_reset_btn
    auto_reset_btn = tk.Button(btns, text="BẬT TỰ ĐỘNG RESET", command=toggle_auto_reset, bg="#9b59b6", fg="white", width=22)
    auto_reset_btn.pack(side=tk.LEFT, padx=8)
    tk.Button(btns, text="RESET CẤU HÌNH", command=reset_all_config, bg="#e67e22", fg="white").pack(side=tk.LEFT, padx=8)
    tk.Button(btns, text="NGẮT ADB", command=disconnect_adb_all, bg="#e74c3c", fg="white").pack(side=tk.LEFT, padx=8)
    tk.Button(btns, text="KẾT NỐI LẠI", command=reconnect_adb_all, bg="#3498db", fg="white").pack(side=tk.LEFT, padx=8)

    # Danh sách thiết bị + log
    canvas = tk.Canvas(win, bg="#2c3e50", highlightthickness=0)
    sb = tk.Scrollbar(win, orient="vertical", command=canvas.yview)
    scroll = tk.Frame(canvas, bg="#2c3e50")
    scroll.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0,0), window=scroll, anchor="nw")
    canvas.configure(yscrollcommand=sb.set)

    for dev in devs:
        mf = tk.Frame(scroll, bg="#34495e", relief="raised", bd=4, padx=15, pady=12)
        mf.pack(fill="x", padx=25, pady=10)

        tk.Label(mf, text=f" {dev}", font=("Consolas",14,"bold"), fg="#ecf0f1", bg="#34495e").grid(row=0,column=0,columnspan=3,sticky="w")
        toggle_btn = tk.Button(mf, text="BẬT", bg="#27ae60", fg="white", width=10, height=2,
                               command=lambda d=dev: toggle_device(d))
        toggle_btn.grid(row=0, column=3, padx=10)
        timer_lbl = tk.Label(mf, text="Chưa chạy", font=("Arial",13,"bold"), fg="#95a5a6", bg="#34495e", width=24)
        timer_lbl.grid(row=0, column=4, padx=10)
        status_lbl = tk.Label(mf, text="Dừng", font=("Arial",11,"bold"), fg="#e74c3c", bg="#34495e")
        status_lbl.grid(row=0, column=5, padx=10)

        # THÊM 2 NÚT MỚI Ở ĐÂY
        run_py_btn = tk.Button(mf, text="BẬT FILE .PY", bg="#9b59b6", fg="white", width=12, height=2,
                               command=lambda d=dev: run_python_file_on_device(d))
        run_py_btn.grid(row=0, column=6, padx=5)

        stop_py_btn = tk.Button(mf, text="TẮT FILE .PY", bg="#e74c3c", fg="white", width=12, height=2,
                                command=lambda d=dev: stop_python_file_on_device(d))
        stop_py_btn.grid(row=0, column=7, padx=5)

        logf = tk.Frame(mf, bg="#1e1e1e")
        logf.grid(row=1, column=0, columnspan=8, sticky="nsew", pady=8)
        mf.grid_rowconfigure(1, weight=1)
        mf.grid_columnconfigure(0, weight=1)

        txt = tk.Text(logf, height=9, bg="#1e1e1e", fg="#00ff00", font=("Consolas",9))
        txt.pack(side=tk.LEFT, fill="both", expand=True)
        sbt = tk.Scrollbar(logf, command=txt.yview)
        sbt.pack(side=tk.RIGHT, fill="y")
        txt.config(yscrollcommand=sbt.set, state='disabled')

        device_frames[dev] = mf
        device_log_texts[dev] = txt
        mf.children['toggle_btn'] = toggle_btn
        mf.children['timer_lbl'] = timer_lbl
        mf.children['status_lbl'] = status_lbl
        bot_running[dev] = False
        log_device(dev, "Sẵn sàng - Nhấn BẬT để chạy")

    canvas.pack(side=tk.LEFT, fill="both", expand=True, padx=20, pady=10)
    sb.pack(side=tk.RIGHT, fill="y")
    tk.Label(win, text="Bot Farm Pro - Log realtime từng thiết bị", fg="#7f8c8d", bg="#2c3e50").pack(pady=10)

# Tự động mở
threading.Thread(target=select_adb_devices, daemon=True).start()

# =============================================
# CÁC HÀM BOT CHÍNH (có log)
# =============================================
def name11(d):
    dev = d.handle
    while True:
        try:
            log_device(dev, 'Đang tìm "Kho đầy và tìm chiến đấu"')
            a1 = d.find('khoday.png')
            a2 = d.find('khoday1.png')
            a3 = d.find('chiendau.png')
            if a1 or a2 or a3:
                pos = (a1 or a2 or a3)[0]
                d.click(pos[0], pos[1])
                log_device(dev, f'Click Kho đầy ({pos[0]+25},{pos[1]+25})')
                sleep(random.uniform(1,2))
                name12(d)
                break
            else:
                log_device(dev, 'Kho chưa đầy và không tìm thấy nút chiến đấu → Đi nhận bảo')
                name1(d)
                break
        except Exception as e:
            log_device(dev, f'Lỗi name11: {e}')
            break

def name12(d):
    dev = d.handle
    while True:
        try:
            log_device(dev, 'Đang tìm "Bán tất cả"')
            a = d.find('bantatca.png')
            if a:
                pos = a[0]
                d.click(pos[0], pos[1])
                sleep(1)
                d.click(pos[0], pos[1])
                sleep(5)
                d.click(29,303)
                d.click(29,303)
                log_device(dev, 'Đã bán tất cả')
                sleep(random.uniform(1,2))
                name111(d)
                break
            else:
                name1(d)
                break
        except Exception as e:
            log_device(dev, f'Lỗi name12: {e}')
            break
def name111(d):
    dev = d.handle
    while True:
        try:
            log_device(dev, 'Đang tìm "thoat ban tat ca"')
            a = d.find('thoatbantatca.png')
            if a>[(0,0)]:
                #pos = a[0]
                log_device(dev, 'Đa thoat tat ca')
                sleep(random.uniform(1,2))
                name11(d)
                break
            else:
                name12(d)
                break
        except Exception as e:
            log_device(dev, f'Lỗi name111: {e}')
            break
def name1(d):
    dev = d.handle
    while True:
        try:
            log_device(dev, 'Di chuyển đến chỗ nhận bảo...')
            for x,y in name1_clicks:
                d.click(x,y)
                sleep(0.4)
            for img in name1_image:    
                a = d.find(img)
                if a:
                    pos = a[0]
                    d.click(pos[0], pos[1])
                    log_device(dev, f'Click Luôm bảo tại ({pos[0]+25},{pos[1]+25})')
                    sleep(random.uniform(1,2))
                    name2(d)
                    break
            #if a and a != [(0,0)]:
              #  d.click(a[0][0], a[0][1])
              #  log_device(dev, 'Click nhận bảo')
               # sleep(1)
               # name2(d)
               # break
        except Exception as e:
            log_device(dev, f'Lỗi name1: {e}')
            break

def name2(d):
    dev = d.handle
    while True:
        try:
            log_device(dev, 'Tìm nút "Luôm bảo tiền"')
            for img in name2_images:
                a = d.find(img)
                if a:
                    pos = a[0]
                    d.click(pos[0], pos[1])
                    log_device(dev, f'Click Luôm bảo tại ({pos[0]+25},{pos[1]+25})')
                    sleep(random.uniform(1,2))
                    name3(d)
                    return
            name11(d)
            return
        except Exception as e:
            log_device(dev, f'Lỗi name2: {e}')
            break

def name3(d):
    dev = d.handle
    while True:
        try:
            log_device(dev, 'Đang chờ xác nhận')
            a1 = d.find('xacnhanbaotien.png')
            a2 = d.find('nhattieptheo.png')
            if a2:
                pos = a2[0]
                d.click(pos[0], pos[1])
                d.click(pos[0], pos[1])
                log_device(dev, 'Click "Nhất tiếp theo"')
                sleep(random.uniform(1,2))
                name2(d)
                break
            if a1:
                pos = a1[0]
                d.click(pos[0], pos[1])
                d.click(pos[0], pos[1])
                log_device(dev, 'Hoàn thành → Quay lại kho')
                sleep(random.uniform(1,2))
                name11(d)
                break
        except Exception as e:
            log_device(dev, f'Lỗi name3: {e}')
            break

# =============================================
# CẤU HÌNH ẢNH + HÀM CHỈNH SỬA (QUAN TRỌNG!)
# =============================================
name11_images = ['khoday.png', 'khoday1.png']
name1_clicks = [(29,854),(263,183),(357,85),(300,123),(276,334),(270,470),(235,118),(276,334),(270,470),(276,334),(270,470),(29,854)]
name1_image = ['baotien.png','baotien1.png']
name2_images = ['luombaotien.png','luombaotien1.png','luombaotien2.png','luombaotien3.png']
name3_images = ['xacnhanbaotien.png','nhattieptheo.png']
name12_image = 'bantatca.png'
name12_extra = (26, 300)

def edit_name11():
    win = tk.Toplevel(); win.title("Chỉnh Kho đầy")
    tk.Label(win, text="Ảnh 1:").pack(); e1=tk.Entry(win); e1.insert(0,name11_images[0]); e1.pack()
    tk.Label(win, text="Ảnh 2:").pack(); e2=tk.Entry(win); e2.insert(0,name11_images[1]); e2.pack()
    def save():
        global name11_images
        name11_images = [e1.get().strip(), e2.get().strip()]
        messagebox.showinfo("OK","Đã lưu name11")
        win.destroy()
    tk.Button(win, text="LƯU", command=save, bg="green", fg="white").pack(pady=10)

def edit_name1():
    win = tk.Toplevel(); win.title("Chỉnh name1 - Click & Ảnh")
    entries = []
    for i,(x,y) in enumerate(name1_clicks):
        f = tk.Frame(win); f.pack()
        e1 = tk.Entry(f,width=6); e1.insert(0,x); e1.pack(side='left')
        e2 = tk.Entry(f,width=6); e2.insert(0,y); e2.pack(side='left')
        tk.Label(f,text=f"Click {i+1}").pack(side='left')
        entries.append((e1,e2))
    tk.Label(win,text="Ảnh tìm:").pack()
    img_e = tk.Entry(win); img_e.insert(0,name1_image); img_e.pack()
    def save():
        global name1_clicks, name1_image
        name1_clicks = [(int(e1.get()),int(e2.get())) for e1,e2 in entries]
        name1_image = img_e.get().strip()
        messagebox.showinfo("OK","Đã lưu name1")
        win.destroy()
    tk.Button(win,text="LƯU",command=save,bg="green",fg="white").pack(pady=10)

def edit_name2():
    win = tk.Toplevel(); win.title("Chỉnh Luôm bảo")
    es = []
    for img in name2_images:
        e = tk.Entry(win); e.insert(0,img); e.pack(); es.append(e)
    def save():
        global name2_images
        name2_images = [e.get().strip() for e in es if e.get().strip()]
        messagebox.showinfo("OK","Đã lưu name2")
        win.destroy()
    tk.Button(win,text="LƯU",command=save,bg="green",fg="white").pack(pady=10)

def edit_name3():
    win = tk.Toplevel(); win.title("Chỉnh Xác nhận")
    es = []
    for img in name3_images:
        e = tk.Entry(win); e.insert(0,img); e.pack(); es.append(e)
    def save():
        global name3_images
        name3_images = [e.get().strip() for e in es if e.get().strip()]
        messagebox.showinfo("OK","Đã lưu name3")
        win.destroy()
    tk.Button(win,text="LƯU",command=save,bg="green",fg="white").pack(pady=10)

def edit_name12():
    win = tk.Toplevel(); win.title("Chỉnh Bán tất cả")
    tk.Label(win,text="Ảnh bán:").pack(); e_img=tk.Entry(win); e_img.insert(0,name12_image); e_img.pack()
    tk.Label(win,text="Click thêm (x,y):").pack()
    f=tk.Frame(win); f.pack()
    ex=tk.Entry(f,width=6); ex.insert(0,name12_extra[0]); ex.pack(side='left')
    ey=tk.Entry(f,width=6); ey.insert(0,name12_extra[1]); ey.pack(side='left')
    def save():
        global name12_image, name12_extra
        name12_image = e_img.get().strip()
        name12_extra = (int(ex.get()), int(ey.get()))
        messagebox.showinfo("OK","Đã lưu name12")
        win.destroy()
    tk.Button(win,text="LƯU",command=save,bg="green",fg="white").pack(pady=10)

# =============================================
# GIAO DIỆN CHÍNH
# =============================================
if __name__ == "__main__":
    root = tk.Tk()
    root.title("BOT FARM PRO")
    root.geometry("340x360")
    root.configure(bg="#2c3e50")
    tk.Label(root, text="BOT FARM TÀI KHOẢN", font=("Arial",14,"bold"), fg="white", bg="#2c3e50").pack(pady=20)
    tk.Button(root, text="Chỉnh Kho đầy (name11)", command=edit_name11, width=30, height=2).pack(pady=5)
    tk.Button(root, text="Chỉnh Di chuyển + Bảo (name1)", command=edit_name1, width=30, height=2).pack(pady=5)
    tk.Button(root, text="Chỉnh Luôm bảo (name2)", command=edit_name2, width=30, height=2).pack(pady=5)
    tk.Button(root, text="Chỉnh Xác nhận (name3)", command=edit_name3, width=30, height=2).pack(pady=5)
    tk.Button(root, text="Chỉnh Bán tất cả (name12)", command=edit_name12, width=30, height=2).pack(pady=5)
    root.mainloop()