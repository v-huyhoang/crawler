# Universal Job Crawler (Crawl4AI + Python)

Hệ thống thu thập dữ liệu công việc (Job Crawler) linh hoạt, dựa trên cấu hình JSON, hỗ trợ trích xuất sâu (Deep Crawling) và dễ dàng tích hợp vào các workflow tự động hóa như n8n.

## 📁 Cấu trúc thư mục
- `core/`: Chứa mã nguồn chính (`engine.py`) xử lý logic crawl.
- `config/`: Chứa các file JSON định nghĩa selector CSS cho từng trang web (ví dụ: `topcv.json`).
- `models/`: Định nghĩa cấu trúc dữ liệu Pydantic.
- `output/`: Nơi lưu trữ kết quả crawl, được phân chia theo thư mục con của từng trang web (ví dụ: `output/topcv/`).
- `main.py`: Entry point chính để chạy crawler.
- `.env`: Lưu trữ các biến môi trường (API Key nếu dùng LLM).

## 🚀 Hướng dẫn cài đặt và sử dụng

Khi bạn tải code về máy mới, hãy thực hiện các bước sau:

### 1. Thiết lập môi trường
Mở terminal tại thư mục dự án và chạy các lệnh:

```bash
# Tạo môi trường ảo
python -m venv .venv

# Kích hoạt môi trường ảo (Windows)
.venv\Scripts\activate

# Cài đặt các thư viện cần thiết
pip install -r requirements.txt

# Cài đặt trình duyệt cho Playwright
playwright install
```

### 2. Cấu hình biến môi trường
1. Copy file `env.example` thành `.env`:
   ```bash
   cp env.example .env
   ```
2. Mở file `.env` và điền các API Key của bạn (nếu có).

### 3. Cửa sổ cấu hình (Config)
Để crawl một trang mới, bạn chỉ cần tạo một file JSON trong thư mục `config/`.
Ví dụ `config/topcv.json`:
- `list_extraction`: Selector cho danh sách công việc.
- `detail_extraction`: Selector cho trang chi tiết (mô tả, yêu cầu, quyền lợi).

### 4. Chạy Crawler
Sử dụng lệnh sau để bắt đầu crawl:
```bash
# Crawl trang 1, giới hạn 3 jobs
python main.py --site topcv --pages 1 --limit 3

# Crawl từ trang 1 đến trang 5, lấy tất cả jobs, chạy 5 luồng đồng thời
python main.py --site topcv --pages 1-5 --concurrency 5
```
*Lưu ý: Kết quả mỗi trang sẽ được lưu vào một file JSON riêng biệt (ví dụ: `page_1.json`, `page_2.json`) trong thư mục `output/[site_name]/` để đảm bảo không mất dữ liệu nếu gặp sự cố.*

---

## 🔗 Tích hợp n8n

Có hai cách chính để tích hợp công cụ này vào n8n:

### Cách 1: Sử dụng "Execute Command" Node (Khuyên dùng)
Đây là cách đơn giản nhất nếu n8n và crawler cùng nằm trên một server.

1.  Thêm node **Execute Command** vào workflow của bạn.
2.  Lệnh (Command):
    ```bash
    cd /path/to/crawler && python main.py
    ```
3.  Sau đó dùng node **Read Binary File** hoặc **HTTP Request** để lấy dữ liệu từ tệp `output/topcv_deep_results.json`.

### Cách 2: Tích hợp qua Webhook (API Wrapper)
Bạn có thể tạo một API đơn giản bằng Flask để n8n gọi qua **HTTP Request** node.

**Tạo file `api.py`:**
```python
from flask import Flask, request, jsonify
import asyncio
from main import main as crawl_logic

app = Flask(__name__)

@app.route('/run-crawl', methods=['POST'])
def run_crawl():
    # Chạy crawler async
    asyncio.run(crawl_logic())
    return jsonify({"status": "success", "message": "Crawling completed"})

if __name__ == '__main__':
    app.run(port=5000)
```

1.  Trong n8n, sử dụng node **HTTP Request**.
2.  Method: `POST`.
3.  URL: `http://your-server-ip:5000/run-crawl`.

### Cách 3: Gửi dữ liệu trực tiếp từ Python lên n8n
Bạn có thể chỉnh sửa `main.py` để sau khi crawl xong, dữ liệu sẽ được gửi thẳng lên Webhook của n8n.

**Thêm vào cuối `main.py`:**
```python
import requests

n8n_webhook_url = "https://your-n8n-instance.com/webhook/..."
requests.post(n8n_webhook_url, json=deep_data)
```

---

## 🛠️ Khắc phục sự cố
- **Lỗi Selector**: Nếu trang web thay đổi giao diện, hãy cập nhật lại file trong `config/`.
- **Bị chặn (Bot Detection)**: Công cụ sử dụng `crawl4ai` với Playwright, hỗ trợ giả lập trình duyệt để vượt qua một số rào cản cơ bản.
