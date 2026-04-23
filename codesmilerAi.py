from time import sleep
import threading
import os
import time
import subprocess
import random
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
from datetime import datetime, timedelta
import cv2
import numpy as np

# === ADB Wrapper ===
class ADB:
    def __init__(self, handle):
        self.handle = handle

    def cmd(self, cmd):
        os.system(f"adb -s {self.handle} {cmd}")

    def click(self, x, y):
        self.cmd(f"shell input tap {x} {y}")

    def screenshot(self, name=None):
        if not name:
            name = f"{self.handle}.png"
        os.system(f"adb -s {self.handle} exec-out screencap -p > {name}")
        return name

    def find(self, template_path, threshold=None):
        if threshold is None:
            threshold = GLOBAL_THRESHOLD

        screen_path = self.screenshot()
        screen = cv2.imread(screen_path)
        templ = cv2.imread(template_path)
        if screen is None or templ is None:
            return []
        res = cv2.matchTemplate(screen, templ, cv2.TM_CCOEFF_NORMED)
        loc = np.where(res >= threshold)
        points = list(zip(*loc[::-1]))  # list of (x,y)
        return points


# =============================================
# CẤU HÌNH BOT - TỌA ĐỘ & HÌNH ẢNH
# =============================================
name11_images = ['khoday.png', 'khoday1.png']
name1_clicks = [
    (29,854), (263,183), (357,85), (300,123), (276,334), (270,470),
    (235,118), (276,334), (270,470), (276,334), (270,470), (29,854)
]
name1_images = ['baotien.png', 'baotien1.png', 'baotien2.png', 'baotien4.png']
name2_images = [
    'luombaotien.png', 'luombaotien1.png', 'luombaotien2.png',
    'luombaotien3.png', 'luombaotien4.png'
]
name3_images = ['xacnhanbaotien.png', 'nhattieptheo.png']
name12_image = 'bantatca.png'
name12_extra = (26, 300)


# =============================================
# BIẾN TOÀN CỤC
# =============================================
RUN_DURATION = 2 * 3600         # giây
REST_DURATION = 30              # giây
GLOBAL_THRESHOLD = 0.75         # threshold mặc định cho template matching

bot_running = {}
in_rest_mode = {}
cycle_end_time = {}
device_frames = {}
device_log_texts = {}
device_python_file = {}
device_python_thread = {}

run_hours_var = run_mins_var = rest_secs_var = None
current_control_window = None
auto_reset_enabled = False
auto_reset_btn = None


# =============================================
# HÀM HỖ TRỢ
# =============================================
def log_device(dev, msg):
    ts = datetime.now().strftime("%H:%M:%S")
    text = f"[{ts}] {msg}\n"
    print(f"[{dev}] {msg}")
    if dev in device_log_texts:
        txt = device_log_texts[dev]
        txt.configure(state='normal')
        txt.insert('end', text)
        txt.see('end')
        txt.configure(state='disabled')


def get_adb_devices():
    try:
        out = subprocess.check_output("adb devices", shell=True).decode('utf-8', errors='ignore')
        lines = out.strip().splitlines()[1:]
        return [l.split('\t')[0].strip() for l in lines if '\tdevice' in l]
    except:
        return []


def wait_and_find(d, image_paths, timeout=35, interval=1.4, threshold=None, log_prefix="Tìm"):
    """
    Chờ và tìm một trong các template trong image_paths
    Trả về: (point, matched_image_path) nếu tìm thấy, hoặc (None, None) nếu timeout
    """
    if not isinstance(image_paths, list):
        image_paths = [image_paths]

    start_time = time.time()
    attempts = 0

    while time.time() - start_time < timeout:
        attempts += 1
        for img_path in image_paths:
            points = d.find(img_path, threshold=threshold)
            if points:
                log_device(d.handle, f"{log_prefix} thành công: {os.path.basename(img_path)} (thử {attempts})")
                return points[0], img_path  # trả về điểm đầu tiên + tên ảnh khớp

        # Không tìm thấy → chờ và thử lại
        log_device(d.handle, f"Chưa thấy {log_prefix}... thử lại ({attempts})")
        sleep(interval + random.uniform(-0.35, 0.65))

    log_device(d.handle, f"TIMEOUT ({timeout}s) - Không tìm thấy {log_prefix}")
    return None, None


# =============================================
# QUẢN LÝ FILE PYTHON TRÊN THIẾT BỊ
# =============================================
def run_python_file(device):
    if device in device_python_thread and device_python_thread[device].poll() is None:
        log_device(device, "Đã có file .py đang chạy!")
        return
    path = filedialog.askopenfilename(
        title=f"Chọn file .py cho {device}",
        filetypes=[("Python files", "*.py"), ("All files", "*.*")]
    )
    if not path:
        return
    fname = os.path.basename(path)
    device_python_file[device] = path

    def runner():
        log_device(device, f"Đang chạy: {fname}")
        os.system(f'adb -s {device} push "{path}" /sdcard/{fname}')
        time.sleep(1)
        cmd = f'adb -s {device} shell "python /sdcard/{fname}"'
        proc = subprocess.Popen(cmd, shell=True)
        device_python_thread[device] = proc
        proc.wait()
        log_device(device, f"Đã dừng: {fname}")
        device_python_thread.pop(device, None)

    t = threading.Thread(target=runner, daemon=True)
    t.start()


def stop_python_file(device):
    if device not in device_python_thread or device_python_thread[device].poll() is not None:
        log_device(device, "Không có file .py nào đang chạy")
        return
    os.system(f'adb -s {device} shell "pkill -f python"')
    time.sleep(0.8)
    log_device(device, "ĐÃ TẮT file .py trên thiết bị")
    if device in device_python_thread:
        device_python_thread[device].terminate()
        device_python_thread.pop(device, None)
    device_python_file.pop(device, None)


# =============================================
# QUẢN LÝ THỜI GIAN & CONFIG
# =============================================
def update_global_duration():
    global RUN_DURATION, REST_DURATION
    try:
        h = int(run_hours_var.get())
        m = int(run_mins_var.get())
        s = int(rest_secs_var.get())
        RUN_DURATION = h * 3600 + m * 60
        REST_DURATION = s
        messagebox.showinfo("Đã cập nhật", f"Farm: {h}h {m:02d}m\nNghỉ: {s}s")
    except:
        messagebox.showerror("Lỗi", "Vui lòng nhập số hợp lệ!")


def reset_all_config():
    if not messagebox.askyesno("Reset cấu hình", "Bạn có chắc muốn reset về mặc định?"):
        return
    global name11_images, name1_clicks, name1_images, name2_images, name3_images, name12_image, name12_extra
    name11_images = ['khoday.png', 'khoday1.png']
    name1_clicks = [
        (29,854), (263,183), (357,85), (300,123), (276,334), (270,470),
        (235,118), (276,334), (270,470), (276,334), (270,470), (29,854)
    ]
    name1_images = ['baotien.png', 'baotien1.png', 'baotien2.png', 'baotien4.png']
    name2_images = ['luombaotien.png','luombaotien1.png','luombaotien2.png','luombaotien3.png','luombaotien4.png']
    name3_images = ['xacnhanbaotien.png', 'nhattieptheo.png']
    name12_image = 'bantatca.png'
    name12_extra = (26, 300)
    messagebox.showinfo("Thành công", "Đã reset cấu hình về mặc định")


def update_threshold(value, value_label):
    global GLOBAL_THRESHOLD
    try:
        GLOBAL_THRESHOLD = float(value)
        value_label.config(text=f"{GLOBAL_THRESHOLD:.3f}")
    except:
        pass


def reset_threshold(scale_widget, value_label):
    global GLOBAL_THRESHOLD
    GLOBAL_THRESHOLD = 0.75
    scale_widget.set(0.75)
    value_label.config(text="0.750")


# =============================================
# BOT CYCLE
# =============================================
def farm_cycle(device):
    d = ADB(device)

    while bot_running.get(device, False):
        log_device(device, f"Bắt đầu farm {RUN_DURATION//3600}h {(RUN_DURATION%3600)//60:02d}m | Threshold: {GLOBAL_THRESHOLD:.3f}")
        cycle_end_time[device] = datetime.now() + timedelta(seconds=RUN_DURATION)
        in_rest_mode[device] = False

        while bot_running.get(device, False):
            # 1. Kiểm tra kho đầy hoặc nút chiến đấu
            pos, matched = wait_and_find(
                d, name11_images, timeout=25, interval=1.5,
                log_prefix="Kho đầy (khoday)"
            )
            if pos:
                # Click với offset nhỏ ngẫu nhiên
                d.click(pos[0] + random.randint(4, 16), pos[1] + random.randint(4, 16))
                sleep(random.uniform(1.1, 2.0))

                # Bán tất cả
                sell_pos, _ = wait_and_find(
                    d, name12_image, timeout=20, interval=1.3,
                    log_prefix="Nút Bán tất cả"
                )
                if sell_pos:
                    x, y = sell_pos
                    d.click(x + random.randint(-10, 10), y + random.randint(-10, 10))
                    sleep(random.uniform(0.8, 1.5))
                    d.click(x + random.randint(-10, 10), y + random.randint(-10, 10))
                    sleep(3.0)
                    d.click(*name12_extra)
                    sleep(1.3)
                else:
                    log_device(device, "Không thấy nút Bán tất cả → bỏ qua bước bán")
                continue

            # 2. Di chuyển nhận bảo
            for x, y in name1_clicks:
                d.click(x, y)
                sleep(random.uniform(0.32, 0.48))

            # 3. Nhận bảo
            pos, matched = wait_and_find(
                d, name1_images, timeout=40, interval=1.4,
                log_prefix="Nút Nhận bảo"
            )
            if pos:
                d.click(pos[0] + random.randint(8, 22), pos[1] + random.randint(8, 22))
                log_device(device, f"Nhận bảo → {os.path.basename(matched)}")
                sleep(random.uniform(1.2, 2.2))
            else:
                continue

            # 4. Luôm bảo tiền
            pos, matched = wait_and_find(
                d, name2_images, timeout=30, interval=1.3,
                log_prefix="Nút Luôm"
            )
            if pos:
                d.click(pos[0] + random.randint(6, 18), pos[1] + random.randint(6, 18))
                log_device(device, f"Luôm → {os.path.basename(matched)}")
                sleep(random.uniform(1.0, 1.9))
            else:
                continue

            # 5. Xác nhận / Nhận tiếp theo
            pos, matched = wait_and_find(
                d, name3_images, timeout=25, interval=1.2,
                log_prefix="Xác nhận / Tiếp theo"
            )
            if pos:
                d.click(pos[0] + random.randint(0, 14), pos[1] + random.randint(0, 14))
                sleep(0.6)
                d.click(pos[0] + random.randint(0, 14), pos[1] + random.randint(0, 14))
                log_device(device, f"Xác nhận → {os.path.basename(matched)}")
                sleep(random.uniform(1.4, 2.5))

        if not bot_running.get(device, False):
            break

        # Nghỉ ngơi
        log_device(device, f"Nghỉ {REST_DURATION}s")
        cycle_end_time[device] = datetime.now() + timedelta(seconds=REST_DURATION)
        in_rest_mode[device] = True
        for _ in range(REST_DURATION):
            if not bot_running.get(device, False):
                return
            sleep(1)


def update_timer(device):
    while bot_running.get(device, False):
        if device not in cycle_end_time:
            sleep(0.5)
            continue
        rem = (cycle_end_time[device] - datetime.now()).total_seconds()
        if rem <= 0:
            sleep(0.5)
            continue

        frame = device_frames[device]
        timer_lbl = frame.children['timer_lbl']
        status_lbl = frame.children['status_lbl']

        if in_rest_mode.get(device, False):
            timer_lbl.config(text=f"Nghỉ: {int(rem)}s", fg="#f39c12")
            status_lbl.config(text="Nghỉ", fg="#f39c12")
        else:
            h = int(rem // 3600)
            m = int((rem % 3600) // 60)
            s = int(rem % 60)
            timer_lbl.config(text=f"Còn: {h}h{m:02d}m{s:02d}s", fg="#2ecc71")
            status_lbl.config(text="Farm", fg="#2ecc71")
        sleep(0.4)


def toggle_bot(device):
    if bot_running.get(device, False):
        bot_running[device] = False
        device_frames[device].children['toggle_btn'].config(text="BẬT", bg="#27ae60")
        log_device(device, "BOT → TẮT")
    else:
        bot_running[device] = True
        device_frames[device].children['toggle_btn'].config(text="TẮT", bg="#c0392b")
        log_device(device, f"BOT → BẬT | Threshold: {GLOBAL_THRESHOLD:.3f}")
        threading.Thread(target=farm_cycle, args=(device,), daemon=True).start()
        threading.Thread(target=update_timer, args=(device,), daemon=True).start()


# =============================================
# GIAO DIỆN CHÍNH
# =============================================
def create_control_window():
    global current_control_window, run_hours_var, run_mins_var, rest_secs_var, auto_reset_btn

    devs = get_adb_devices()
    if not devs:
        messagebox.showerror("Lỗi", "Không tìm thấy thiết bị ADB nào!")
        return

    win = tk.Toplevel()
    current_control_window = win
    win.title("BOT FARM - Điều khiển")
    win.geometry("1100x850")
    win.configure(bg="#2c3e50")

    # Header
    header = tk.Frame(win, bg="#34495e")
    header.pack(fill="x", padx=20, pady=10)

    tk.Label(header, text="THỜI GIAN & CẤU HÌNH", font=("Arial",15,"bold"), fg="#f1c40f", bg="#34495e").pack(pady=5)

    # Thời gian farm & nghỉ
    tf = tk.Frame(header, bg="#34495e")
    tf.pack(pady=8)

    tk.Label(tf, text="Farm:", fg="white", bg="#34495e").grid(row=0, column=0, padx=5)
    run_hours_var = tk.StringVar(value=str(RUN_DURATION // 3600))
    run_mins_var = tk.StringVar(value=str((RUN_DURATION % 3600) // 60))
    tk.Entry(tf, textvariable=run_hours_var, width=4).grid(row=0, column=1)
    tk.Label(tf, text="giờ", fg="white", bg="#34495e").grid(row=0, column=2)
    tk.Entry(tf, textvariable=run_mins_var, width=4).grid(row=0, column=3)
    tk.Label(tf, text="phút", fg="white", bg="#34495e").grid(row=0, column=4, padx=15)

    tk.Label(tf, text="Nghỉ:", fg="white", bg="#34495e").grid(row=1, column=0, pady=8)
    rest_secs_var = tk.StringVar(value=str(REST_DURATION))
    tk.Entry(tf, textvariable=rest_secs_var, width=6).grid(row=1, column=1)
    tk.Label(tf, text="giây", fg="white", bg="#34495e").grid(row=1, column=2)

    tk.Button(tf, text="ÁP DỤNG", command=update_global_duration, bg="#e67e22", fg="white").grid(row=1, column=3, columnspan=3, pady=8)

    # Threshold
    threshold_frame = tk.Frame(header, bg="#34495e")
    threshold_frame.pack(pady=12)

    tk.Label(threshold_frame, text="Threshold (độ nhạy):", fg="white", bg="#34495e", font=("Arial", 11)).grid(row=0, column=0, padx=10, sticky="w")

    threshold_value_label = tk.Label(threshold_frame, text=f"{GLOBAL_THRESHOLD:.3f}", fg="#f1c40f", bg="#34495e", font=("Consolas", 12, "bold"), width=6)
    threshold_value_label.grid(row=0, column=1, padx=5)

    threshold_scale = tk.Scale(threshold_frame, from_=0.50, to=0.98, resolution=0.005,
                               orient="horizontal", length=240, bg="#34495e", fg="white",
                               troughcolor="#555", highlightthickness=0,
                               command=lambda val: update_threshold(val, threshold_value_label))
    threshold_scale.set(GLOBAL_THRESHOLD)
    threshold_scale.grid(row=0, column=2, padx=10, pady=5)

    tk.Button(threshold_frame, text="Reset 0.75", command=lambda: reset_threshold(threshold_scale, threshold_value_label),
              bg="#7f8c8d", fg="white", width=10).grid(row=0, column=3, padx=10)

    # Nút toàn cục
    btnf = tk.Frame(win, bg="#2c3e50")
    btnf.pack(pady=10)

    auto_reset_btn = tk.Button(btnf, text="AUTO RESET OFF", command=toggle_auto_reset, bg="#9b59b6", fg="white", width=18)
    auto_reset_btn.pack(side="left", padx=6)
    tk.Button(btnf, text="RESET CẤU HÌNH", command=reset_all_config, bg="#e67e22", fg="white").pack(side="left", padx=6)
    tk.Button(btnf, text="NGẮT ADB", command=lambda: (os.system("adb kill-server"), win.destroy()), bg="#e74c3c", fg="white").pack(side="left", padx=6)
    tk.Button(btnf, text="KẾT NỐI LẠI", command=lambda: (os.system("adb start-server"), time.sleep(6), win.destroy(), create_control_window()), bg="#3498db", fg="white").pack(side="left", padx=6)

    # Danh sách thiết bị
    canvas = tk.Canvas(win, bg="#2c3e50")
    sb = tk.Scrollbar(win, orient="vertical", command=canvas.yview)
    frame = tk.Frame(canvas, bg="#2c3e50")
    frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0,0), window=frame, anchor="nw")
    canvas.configure(yscrollcommand=sb.set)

    for dev in devs:
        mf = tk.Frame(frame, bg="#34495e", bd=2, relief="ridge")
        mf.pack(fill="x", padx=20, pady=8)

        tk.Label(mf, text=dev, font=("Consolas",13,"bold"), fg="#ecf0f1", bg="#34495e").grid(row=0, column=0, padx=10, pady=5, sticky="w")

        btn = tk.Button(mf, text="BẬT", bg="#27ae60", fg="white", width=10,
                        command=lambda d=dev: toggle_bot(d))
        btn.grid(row=0, column=1, padx=8)

        timer_lbl = tk.Label(mf, text="Chưa chạy", font=("Arial",12), fg="#95a5a6", bg="#34495e", width=22)
        timer_lbl.grid(row=0, column=2, padx=8)

        status_lbl = tk.Label(mf, text="Dừng", font=("Arial",11), fg="#e74c3c", bg="#34495e")
        status_lbl.grid(row=0, column=3, padx=8)

        tk.Button(mf, text="RUN .PY", bg="#9b59b6", fg="white", width=10,
                  command=lambda d=dev: run_python_file(d)).grid(row=0, column=4, padx=5)

        tk.Button(mf, text="STOP .PY", bg="#e74c3c", fg="white", width=10,
                  command=lambda d=dev: stop_python_file(d)).grid(row=0, column=5, padx=5)

        logf = tk.Frame(mf, bg="#111")
        logf.grid(row=1, column=0, columnspan=6, sticky="nsew", pady=6)

        txt = tk.Text(logf, height=8, bg="#111", fg="#0f0", font=("Consolas",9), state='disabled')
        txt.pack(side="left", fill="both", expand=True)
        tk.Scrollbar(logf, command=txt.yview).pack(side="right", fill="y")
        txt.config(yscrollcommand=txt.yview)

        device_frames[dev] = mf
        device_log_texts[dev] = txt
        mf.children['toggle_btn'] = btn
        mf.children['timer_lbl'] = timer_lbl
        mf.children['status_lbl'] = status_lbl
        bot_running[dev] = False
        log_device(dev, "Sẵn sàng - Nhấn BẬT để bắt đầu")

    canvas.pack(side="left", fill="both", expand=True, padx=10, pady=10)
    sb.pack(side="right", fill="y")


def toggle_auto_reset():
    global auto_reset_enabled
    if auto_reset_enabled:
        auto_reset_enabled = False
        auto_reset_btn.config(text="AUTO RESET OFF", bg="#9b59b6")
    else:
        h = simpledialog.askinteger("Auto Reset", "Reset sau bao nhiêu giờ 1 lần?", minvalue=1, maxvalue=48)
        if not h:
            return
        auto_reset_enabled = True
        auto_reset_btn.config(text=f"AUTO RESET ({h}h)", bg="#8e44ad", fg="yellow")

        def loop():
            while auto_reset_enabled:
                time.sleep(h * 3600)
                if not auto_reset_enabled:
                    break
                reset_all_config()
                for d in list(device_frames.keys()):
                    log_device(d, "TỰ ĐỘNG RESET CẤU HÌNH")

        threading.Thread(target=loop, daemon=True).start()


# =============================================
# CHẠY CHƯƠNG TRÌNH
# =============================================
if __name__ == "__main__":
    root = tk.Tk()
    root.title("BOT FARM PRO")
    root.geometry("340x240")
    root.configure(bg="#2c3e50")

    tk.Label(root, text="BOT FARM TÀI KHOẢN", font=("Arial",15,"bold"), fg="white", bg="#2c3e50").pack(pady=20)

    tk.Button(root, text="MỞ BẢNG ĐIỀU KHIỂN", command=create_control_window,
              bg="#3498db", fg="white", font=("Arial",12), width=25, height=2).pack(pady=10)

    root.mainloop()