from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
import time

# Cấu hình Chrome options (chạy ẩn, không mở cửa sổ nếu muốn)
chrome_options = Options()
# chrome_options.add_argument("--headless")  # Bỏ comment để chạy ẩn
chrome_options.add_argument("--disable-blink-features=AutomationControlled")
chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
chrome_options.add_experimental_option('useAutomationExtension', False)

# Khởi tạo driver (thay '/path/to/chromedriver' bằng đường dẫn thực tế nếu cần)
driver = webdriver.Chrome(options=chrome_options)

# Danh sách URL DePIN để mở (ví dụ: Grass, Helium dashboard, chỉnh sửa theo dự án của bạn)
depin_urls = [
    "https://app.grass.io/",  # Ví dụ Grass DePIN
]
try:
    # Mở nhiều tab
    for i, url in enumerate(depin_urls):
        if i == 0:
            # Tab đầu tiên: Mở trực tiếp
            driver.get(url)
        else:
            # Các tab sau: Mở mới
            driver.execute_script(f"window.open('{url}', '_blank');")
        
        # Chờ tab load (tăng thời gian nếu cần)
        time.sleep(3)
        
        # Tự động hóa công việc cơ bản trên từng tab
        # Ví dụ: Chờ element load và click button "Start Node" hoặc "Run Task"
        # (Chỉnh selector theo trang web thực tế, dùng Inspect Element để lấy)
        try:
            # Chuyển sang tab hiện tại (nếu cần)
            driver.switch_to.window(driver.window_handles[i])
            
            # Ví dụ 1: Đăng nhập (nếu có, thay bằng username/password thực)
            # username_field = WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.NAME, "username")))
            # username_field.send_keys("your_username")
            # password_field = driver.find_element(By.NAME, "password")
            # password_field.send_keys("your_password")
            # driver.find_element(By.XPATH, "//button[@type='submit']").click()
            # time.sleep(2)
            
            # Ví dụ 2: Click button "Start Running" hoặc "Farm"
            start_button = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Start') or contains(text(), 'Run')]"))
            )
            start_button.click()
            print(f"Đã click Start trên tab {i+1} ({url})")
            
            # Ví dụ 3: Refresh định kỳ để "chạy" task (mỗi 5 phút)
            # for _ in range(10):  # Chạy 10 lần
            #     time.sleep(300)  # 5 phút
            #     driver.refresh()
            
        except Exception as e:
            print(f"Lỗi trên tab {i+1}: {e}")
        
        time.sleep(2)  # Nghỉ giữa các tab

    # Giữ trình duyệt mở để theo dõi (hoặc comment để đóng tự động)
    input("Nhấn Enter để đóng tất cả tab...")
    
except Exception as e:
    print(f"Lỗi chính: {e}")

finally:
    driver.quit()