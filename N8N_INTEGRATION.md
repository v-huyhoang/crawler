# Hướng dẫn Tích hợp Universal Crawler vào n8n

Tài liệu này hướng dẫn cách kết nối bộ công cụ Crawler (Python/Crawl4AI) với workflow tự động hóa của **n8n**.

## 1. Chuẩn bị môi trường cho n8n
Đảm bảo máy chủ chạy n8n đã được cài đặt Python và Playwright.

```bash
# Cài đặt tại thư mục crawler
python -m venv .venv
source .venv/bin/activate  # Hoặc .venv\Scripts\activate trên Windows
pip install -r requirements.txt
playwright install chromium
```

---

## 2. Các chiến lược tích hợp

### Chiến lược A: Sử dụng node "Execute Command" (Khuyên dùng)
Đây là cách nhanh nhất nếu n8n và crawler nằm cùng một server/container.

**Cấu hình node Execute Command:**
1.  **Command**: 
    ```bash
    # Thay /absolute/path bằng đường dẫn thực tế trên server
    cd /absolute/path/to/crawler && .venv/bin/python main.py --site topcv --pages 1 --concurrency 3
    ```
2.  **Lưu ý quan trọng**: Luôn sử dụng đường dẫn tuyệt đối tới `.venv/bin/python` (Linux) hoặc `.venv/Scripts/python` (Windows).

---

### Chiến lược B: Tích hợp qua Webhook (Push Dữ liệu)
Tự động gửi dữ liệu lên n8n ngay khi crawl xong.

1.  Trong n8n: Thêm node **Webhook** (Method: POST), copy URL.
2.  Trong code Crawler: Sau khi lưu file thành công, thêm lệnh gửi request:
    ```python
    import requests
    requests.post("URL_WEBHOOK_N8N", json=deep_data)
    ```

---

### Chiến lược C: Tích hợp qua API (Pull Dữ liệu)
Dùng n8n gọi tới một API Flask để kích hoạt crawler.

**Code API đơn giản (`api.py`):**
```python
from flask import Flask, jsonify
import subprocess

app = Flask(__name__)

@app.route('/run', methods=['POST'])
def run_crawler():
    # Chạy lệnh hệ thống
    subprocess.Popen([".venv/bin/python", "main.py", "--site", "topcv"])
    return jsonify({"status": "processing"})

if __name__ == "__main__":
    app.run(port=5000)
```
1.  Trong n8n: Dùng node **HTTP Request** để gọi tới endpoint `/run`.

---

## ⚠️ Các lưu ý sống còn (CRITICAL)

### 1. Đường dẫn tuyệt đối (Absolute Paths)
n8n không chạy trong môi trường shell thông thường của bạn. Mọi lệnh gọi file, thư mục output, hay execute phải dùng đường dẫn tuyệt đối (ví dụ: `/var/www/crawler/...` thay vì `./...`).

### 2. Timeout của node n8n
Crawl 50 trang có thể mất 10-20 phút. Mặc định các node n8n có thể bị timeout. 
- **Giải pháp**: Nên chạy crawler ở chế độ nền (Background) hoặc sử dụng cơ chế Webhook để crawler chủ động gọi lại n8n khi xong.

### 3. Tài nguyên hệ thống (RAM/CPU)
Mỗi "Concurrency" (tab trình duyệt) tiêu tốn khoảng 200MB - 500MB RAM. 
- Nếu server n8n của bạn yếu (ví dụ VPS 1GB RAM), hãy để `--concurrency 1`.

### 4. Quản lý Output Checkpoint
Vì tool lưu theo từng trang (`page_1.json`, `page_2.json`), bạn cần một bước trong n8n để đọc danh sách file trong thư mục output:
- Sử dụng node **Read Binary Files từ Folder** để lấy toàn bộ kết quả sau khi kết thúc.

### 5. Headless Mode
Luôn đảm bảo crawler chạy ở chế độ **Headless=True** (mặc định đã bật) vì server thường không có giao diện màn hình.
