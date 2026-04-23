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
#d = ADB('emulator-5554')
# =============================================
# GUI CHỌN THIẾT BỊ ADB - CHẠY SAU d = ADB(...)
# =============================================
import subprocess
import tkinter as tk
from tkinter import ttk, messagebox
import threading

def get_adb_devices():
    try:
        result = subprocess.check_output("adb devices", shell=True).decode()
        devices = []
        for line in result.strip().split('\n')[1:]:
            if '\tdevice' in line:
                dev_id = line.split('\t')[0].strip()
                if dev_id: devices.append(dev_id)
        return devices
    except:
        return []

def run_bot_on_device(device):
    d = ADB(device)
    print(f"Bắt đầu bot trên thiết bị: {device}")
    name11(d)  # Chạy bot từ name11 - thay bằng hàm bắt đầu của bạn nếu cần

def select_adb_devices():
    devices_list = get_adb_devices()
    if not devices_list:
        messagebox.showerror("Lỗi", "Không tìm thấy thiết bị ADB!\nChạy: adb devices")
        return

    win = tk.Toplevel()
    win.title("Chọn nhiều thiết bị ADB")
    win.geometry("500x300")
    win.grab_set()
    win.configure(bg="#f4f4f4")

    tk.Label(win, text="Chọn thiết bị để chạy bot (có thể chọn nhiều):", font=("Arial", 11, "bold"), bg="#f4f4f4").pack(pady=12)

    selected_vars = {}
    for dev in devices_list:
        var = tk.BooleanVar(value=False)
        chk = tk.Checkbutton(win, text=dev, variable=var, font=("Arial", 10), bg="#f4f4f4")
        chk.pack(anchor='w', padx=20)
        selected_vars[dev] = var

    def connect():
        selected = [dev for dev, var in selected_vars.items() if var.get()]
        if not selected:
            messagebox.showwarning("Cảnh báo", "Vui lòng chọn ít nhất 1 thiết bị!")
            return
        messagebox.showinfo("Thành công", f"Đã chọn: {', '.join(selected)}\nBot sẽ chạy đồng thời trên các thiết bị này.")
        win.destroy()
        # Chạy bot trên từng thiết bị bằng luồng riêng
        for dev in selected:
            threading.Thread(target=run_bot_on_device, args=(dev,), daemon=True).start()

    tk.Button(win, text="KẾT NỐI & CHẠY BOT", command=connect, bg="#4CAF50", fg="white", font=("Arial", 10, "bold"), width=20).pack(pady=15)
    tk.Button(win, text="Hủy", command=win.destroy, bg="#f44336", fg="white", width=10).pack(pady=5)

# GỌI GUI CHỌN THIẾT BỊ (TỰ ĐỘNG HIỆN SAU KHI CHẠY)
threading.Thread(target=select_adb_devices, daemon=True).start()
def name11(d):
    while True: 
        try:
            print('Đang chờ "kiem tra kho tien"...')
            
            # Tìm TẤT CẢ 4 biến hình cùng lúc (nhanh hơn)
            anh1 = d.find('khoday.png')
            anh2 = d.find('khoday1.png')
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
def edit_name11():
    win = tk.Toplevel()
    win.title("Chỉnh name11")
    win.geometry("350x200")

    tk.Label(win, text="Ảnh 1:").pack(); e1 = tk.Entry(win); e1.insert(0, "khoday.png"); e1.pack()
    tk.Label(win, text="Ảnh 2:").pack(); e2 = tk.Entry(win); e2.insert(0, "khoday1.png"); e2.pack()

    def save():
        global name11_images
        name11_images = [e1.get().strip(), e2.get().strip()]
        messagebox.showinfo("OK", "Đã cập nhật name11!")
        win.destroy()

    tk.Button(win, text="CẬP NHẬT", command=save, bg="green", fg="white").pack(pady=10)

# Gọi GUI: edit_name11()
name11_images = ['khoday.png', 'khoday1.png']  # Biến toàn cục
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
            return 0
# GUI CHỈNH SỬA name1 (THÊM NGAY SAU HÀM)
def edit_name1():
    win = tk.Toplevel()
    win.title("Chỉnh name1 - Click & Ảnh")
    win.geometry("400x500")

    clicks = [
        (29,854), (263,183), (357,85), (300,123),
        (276,334), (270,470), (235,118),
        (276,334), (270,470), (276,334), (270,470), (29,854)
    ]
    entries = []
    for i, (x, y) in enumerate(clicks):
        frame = tk.Frame(win)
        frame.pack()
        e1 = tk.Entry(frame, width=6); e1.insert(0, x); e1.pack(side='left')
        e2 = tk.Entry(frame, width=6); e2.insert(0, y); e2.pack(side='left')
        tk.Label(frame, text=f"Click {i+1}").pack(side='left')
        entries.append((e1, e2))

    tk.Label(win, text="Ảnh tìm:").pack()
    img_entry = tk.Entry(win); img_entry.insert(0, "baotien.png"); img_entry.pack()

    def save():
        global name1_clicks, name1_image
        name1_clicks = [(int(e1.get()), int(e2.get())) for e1, e2 in entries]
        name1_image = img_entry.get().strip()
        messagebox.showinfo("OK", "Đã cập nhật name1!")
        win.destroy()

    tk.Button(win, text="CẬP NHẬT", command=save, bg="green", fg="white").pack(pady=10)

# Gọi GUI: edit_name1()
name1_clicks = [(29,854), (263,183), (357,85), (300,123), (276,334), (270,470), (235,118), (276,334), (270,470), (276,334), (270,470), (29,854)]
name1_image = 'baotien.png'
def name2(d):
    while True:
        try:
            print('Đang chờ "Luôn bao tiền"...')
            
            # Tìm TẤT CẢ 4 biến hình cùng lúc (nhanh hơn)
            anh1 = d.find('luombaotien.png')
            anh2 = d.find('luombaotien1.png')
            anh3 = d.find('luombaotien2.png')
            anh4 = d.find('luombaotien3.png')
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
# GUI CHỈNH SỬA name2
def edit_name2():
    win = tk.Toplevel()
    win.title("Chỉnh name2 - Luôn bao")
    win.geometry("350x250")
    imgs = ['luombaotien.png', 'luombaotien1.png', 'luombaotien2.png', 'luombaotien3.png']
    entries = []
    for img in imgs:
        e = tk.Entry(win); e.insert(0, img); e.pack(); entries.append(e)
    def save():
        global name2_images
        name2_images = [e.get().strip() for e in entries if e.get().strip()]
        messagebox.showinfo("OK", "Đã cập nhật name2!")
        win.destroy()
    tk.Button(win, text="CẬP NHẬT", command=save, bg="green", fg="white").pack(pady=10)
name2_images = ['luombaotien.png', 'luombaotien1.png', 'luombaotien2.png', 'luombaotien3.png']
def name3(d):
    while True:
        try:
            print('Đang chờ "Xác nhận"...')
            anh1 = d.find('xacnhanbaotien.png')
            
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
# GUI CHỈNH SỬA name3
def edit_name3():
    win = tk.Toplevel()
    win.title("Chỉnh name3 - Xác nhận")
    win.geometry("300x150")
    e = tk.Entry(win); e.insert(0, "xacnhanbaotien.png"); e.pack(pady=5)
    def save():
        global name3_image
        name3_image = e.get().strip()
        messagebox.showinfo("OK", "Đã cập nhật name3!")
        win.destroy()
    tk.Button(win, text="CẬP NHẬT", command=save, bg="green", fg="white").pack(pady=10)

name3_image = 'xacnhanbaotien.png'
def name12(d):
    while True:
        try:
            print('Đang chờ "kiem tra ban tất cả"...')
            
            # Tìm TẤT CẢ 4 biến hình cùng lúc (nhanh hơn)
            anh1 = d.find('bantatca.png')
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
def edit_name12():
    win = tk.Toplevel()
    win.title("Chỉnh name12 - Bán tất cả")
    win.geometry("350x200")
    tk.Label(win, text="Ảnh bán:").pack(); e_img = tk.Entry(win); e_img.insert(0, "bantatca.png"); e_img.pack()
    tk.Label(win, text="Click thêm (x,y):").pack()
    frame = tk.Frame(win); frame.pack()
    e_x = tk.Entry(frame, width=6); e_x.insert(0, "26"); e_x.pack(side='left')
    e_y = tk.Entry(frame, width=6); e_y.insert(0, "300"); e_y.pack(side='left')
    def save():
        global name12_image, name12_extra
        name12_image = e_img.get().strip()
        name12_extra = (int(e_x.get()), int(e_y.get()))
        messagebox.showinfo("OK", "Đã cập nhật name12!")
        win.destroy()
    tk.Button(win, text="CẬP NHẬT", command=save, bg="green", fg="white").pack(pady=10)

name12_image = 'bantatca.png'
name12_extra = (26, 300)
# CHẠY: Gọi name1(d) ở ngoài
# CHẠY BOT
if __name__ == "__main__":
    # Tạo cửa sổ chính để mở GUI
    root = tk.Tk()
    root.title("BOT FARM - NHẤN NÚT ĐỂ CHỈNH")
    root.geometry("300x300")

    tk.Button(root, text="Chỉnh name1", command=edit_name1, width=20).pack(pady=5)
    tk.Button(root, text="Chỉnh name2", command=edit_name2, width=20).pack(pady=5)
    tk.Button(root, text="Chỉnh name3", command=edit_name3, width=20).pack(pady=5)
    tk.Button(root, text="Chỉnh name11", command=edit_name11, width=20).pack(pady=5)
    tk.Button(root, text="Chỉnh name12", command=edit_name12, width=20).pack(pady=5)

    # Chạy bot trong luồng riêng
    import threading
    threading.Thread(target=lambda: [time.sleep(2), name11(d)], daemon=True).start()

    root.mainloop()
name11(d)