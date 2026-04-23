import shutil
from pathlib import Path
import social_video_bot as s
report_path = Path('_tmp_tiktok_probe.txt')
driver, profile_dir, profile_name, temp_root = s.create_tiktok_driver()
try:
    driver.get('https://www.tiktok.com/upload?lang=en')
    import time
    time.sleep(8)
    report_path.write_text('\n'.join([
        driver.current_url,
        driver.title,
        driver.page_source[:5000],
    ]), encoding='utf-8')
finally:
    driver.quit()
    if temp_root:
        shutil.rmtree(temp_root, ignore_errors=True)
