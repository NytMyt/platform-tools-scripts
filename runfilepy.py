# ================================
# CHẠY .PY và .EXE TRÊN PC - ĐIỀU KHIỂN 100+ ĐIỆN THOẠI
# Dành riêng cho bạn - chạy ngon 100%
# ================================

import tkinter as tk
from tkinter import filedialog, messagebox
import os
import threading
import subprocess
import time
from datetime import datetime

running = {}        # {device: subprocess.Popen}
log_texts = {}
btn_py = {}
btn_exe = {}
btn_stop = {}

def get_adb_devices():
    try:
        result = subprocess.check_output("adb devices", shell=True).decode()
        lines = [l.split('\t')[0] for l in result.split('\n')[1:] if '\tdevice' in l]
        return [d.strip() for d in lines if d.strip()]
    except:
        return []

def log(device, msg):
    ts = datetime.now().strftime("%H:%M:%S")
    text = f"[{ts}] {msg}\n"
    print(f"[{device}] {msg}")
    if device in log_texts:
        txt = log_texts[device]
        txt.configure(state='normal')
        txt.insert('end', text)
        txt.see('end')
        txt.configure(state='disabled')

# ================================
# CHẠY FILE .PY TRÊN PC
# ================================
def run_py(device):
    if device in running and running[device].poll() is None:
        messagebox.showwarning("Đang chạy", f"[{device}]\nĐã có tiến trình đang chạy!")
        return

    file_path = filedialog.askopenfilename(
        title=f"Chọn file .PY cho {device}",
        filetypes=[("Python Files", "*.py")]
    )
    if not file_path: return

    def task():
        log(device, f"CHẠY .PY: {os.path.basename(file_path)}")
        cmd = ['python', file_path, '--device', device]   # hoặc chỉ [file_path, device] nếu script nhận thẳng
        proc = subprocess.Popen(
            cmd,
            creationflags=subprocess.CREATE_NEW_CONSOLE   # Mở cửa sổ CMD riêng
        )
        running[device] = proc
        update_buttons(device, running=True, type="py")
        proc.wait()
        log(device, ".PY đã dừng.")
        update_buttons(device, running=False)

    threading.Thread(target=task, daemon=True).start()

# ================================
# CHẠY FILE .EXE TRÊN PC
# ================================
def run_exe(device):
    if device in running and running[device].poll() is None:
        messagebox.showwarning("Đang chạy", f"[{device}]\nĐã có tiến trình đang chạy!")
        return

    file_path = filedialog.askopenfilename(
        title=f"Chọn file .EXE cho {device}",
        filetypes=[("EXE Files", "*.exe"), ("All Files", "*.*")]
    )
    if not file_path: return

    def task():
        log(device, f"CHẠY .EXE: {os.path.basename(file_path)}")
        # Truyền device qua biến môi trường (rất phổ biến với tool .exe)
        env = os.environ.copy()
        env["ADB_DEVICE"] = device
        env["DEVICE_ID"] = device

        proc = subprocess.Popen(
            [file_path],                     # Chạy thẳng file .exe
            env=env,
            creationflags=subprocess.CREATE_NEW_CONSOLE
        )
        running[device] = proc
        update_buttons(device, running=True, type="exe")
        proc.wait()
        log(device, ".EXE đã dừng.")
        update_buttons(device, running=False)

    threading.Thread(target=task, daemon=True).start()

# ================================
# DỪNG TIẾN TRÌNH
# ================================
def stop_process(device):
    if device not in running or running[device].poll() is not None:
        log(device, "Không có tiến trình nào đang chạy")
        return
    running[device].kill()
    log(device, "ĐÃ DỪNG thành công!")
    update_buttons(device, running=False)
    del running[device]

# ================================
# CẬP NHẬT NÚT
# ================================
def update_buttons(device, running=False, type=None):
    if running:
        btn_py[device].config(state='disabled')
        btn_exe[device].config(state='disabled')
        btn_stop[device].config(state='normal', bg="#e74c3c", text="DỪNG NGAY")
    else:
        btn_py[device].config(state='normal', bg="#9b59b6")
        btn_exe[device].config(state='normal', bg="#e67e22")
        btn_stop[device].config(state='disabled', bg="#7f8c8d", text="TẮT")

# ================================
# GIAO DIỆN SIÊU MƯỢT 100+ MÁY
# ================================
root = tk.Tk()
root.title("CHẠY .PY & .EXE TRÊN PC - HỖ TRỢ 100+ ĐIỆN THOẠI")
root.geometry("1250x900")
root.configure(bg="#2c3e50")

tk.Label(root, text="CHẠY FILE .PY HOẶC .EXE TRÊN MÁY TÍNH\n(Điều khiển từng điện thoại riêng)", 
         font=("Arial", 19, "bold"), fg="#f1c40f", bg="#2c3e50").pack(pady=20)

canvas = tk.Canvas(root, bg="#2c3e50", highlightthickness=0)
sb = tk.Scrollbar(root, orient="vertical", command=canvas.yview)
frame = tk.Frame(canvas, bg="#2c3e50")
frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
canvas.create_window((0,0), window=frame, anchor="nw")
canvas.configure(yscrollcommand=sb.set)
canvas.pack(side="left", fill="both", expand=True)
sb.pack(side="right", fill="y")

container = tk.Frame(frame, bg="#2c3e50")
container.pack(fill="both", expand=True, padx=25, pady=10)

def refresh():
    for w in container.winfo_children():
        w.destroy()

    devices = get_adb_devices()
    if not devices:
        tk.Label(container, text="Không tìm thấy thiết bị ADB!\nCắm điện thoại + Bật USB Debugging", 
                 fg="#e74c3c", font=("Arial",16), bg="#2c3e50").pack(pady=100)
        return

    tk.Label(container, text=f"Đã phát hiện {len(devices)} thiết bị", 
             fg="#2ecc71", font=("Arial",15,"bold"), bg="#2c3e50").pack(pady=10)

    for i, dev in enumerate(sorted(devices)):
        f = tk.Frame(container, bg="#34495e", relief="flat", bd=2, highlightbackground="#4a6572", highlightthickness=2)
        f.pack(fill="x", pady=8, padx=10)

        tk.Label(f, text=f"{i+1:02d}. {dev}", font=("Consolas",14,"bold"), fg="#ecf0f1", bg="#34495e").pack(side="left", padx=20, pady=12)

        btns = tk.Frame(f, bg="#34495e")
        btns.pack(side="right", padx=20, pady=8)

        b_py = tk.Button(btns, text="BẬT .PY", bg="#9b59b6", fg="white", width=12, height=2,
                         font=("Arial",10,"bold"), command=lambda d=dev: run_py(d))
        b_py.pack(side="left", padx=6)

        b_exe = tk.Button(btns, text="BẬT .EXE", bg="#e67e22", fg="white", width=12, height=2,
                          font=("Arial",10,"bold"), command=lambda d=dev: run_exe(d))
        b_exe.pack(side="left", padx=6)

        b_stop = tk.Button(btns, text="TẮT", bg="#7f8c8d", fg="white", width=12, height=2, state="disabled",
                           command=lambda d=dev: stop_process(d))
        b_stop.pack(side="left", padx=6)

        logf = tk.Frame(f, bg="#1e1e1e", height=100)
        logf.pack(fill="x", padx=20, pady=(0,12))
        logf.pack_propagate(False)

        txt = tk.Text(logf, height=5, bg="#1e1e1e", fg="#00ff00", font=("Consolas",9))
        txt.pack(side="left", fill="both", expand=True)
        sb_log = tk.Scrollbar(logf, command=txt.yview)
        sb_log.pack(side="right", fill="y")
        txt.config(yscrollcommand=sb_log.set, state='disabled')

        # Lưu tham chiếu
        log_texts[dev] = txt
        btn_py[dev] = b_py
        btn_exe[dev] = b_exe
        btn_stop[dev] = b_stop

        log(dev, "Sẵn sàng – Chọn .py hoặc .exe để chạy trên PC")

tk.Button(root, text="LÀM MỚI DANH SÁCH THIẾT BỊ", command=refresh,
          bg="#3498db", fg="white", font=("Arial",14,"bold"), height=2, width=40).pack(pady=15)

threading.Thread(target=refresh, daemon=True).start()

# Cuộn chuột mượt
def _on_mousewheel(e):
    canvas.yview_scroll(int(-1*(e.delta/120)), "units")
root.bind_all("<MouseWheel>", _on_mousewheel)

root.mainloop()