import asyncio
import json
import os
import argparse
from dotenv import load_dotenv
from core.engine import CrawlerEngine

async def main():
    load_dotenv(override=True)
    
    # Thiết lập tham số dòng lệnh
    parser = argparse.ArgumentParser(description="Universal Job Crawler")
    parser.add_argument("--site", type=str, default="topcv", help="Tên trang web cần crawl (ví dụ: topcv)")
    parser.add_argument("--pages", type=str, default="1", help="Dải trang cần crawl (ví dụ: 1-5 hoặc 1)")
    parser.add_argument("--limit", type=int, default=None, help="Giới hạn số lượng job crawl chi tiết MỖI TRANG (mặc định: tất cả)")
    parser.add_argument("--concurrency", type=int, default=3, help="Số lượng request đồng thời (mặc định: 3)")
    parser.add_argument("--output", type=str, help="Thư mục output tùy chỉnh (tùy chọn)")
    
    args = parser.parse_args()
    
    # Parse dải trang
    pages = []
    if "-" in args.pages:
        start, end = map(int, args.pages.split("-"))
        pages = list(range(start, end + 1))
    else:
        pages = [int(args.pages)]
    
    engine = CrawlerEngine()
    site_name = args.site
    concurrency = args.concurrency
    
    try:
        # 1. Load cấu hình
        print(f"--- 1. Loading config cho {site_name} ---")
        config = engine.load_config(site_name)
        
        # Tạo thư mục output
        site_output_dir = args.output if args.output else os.path.join("output", site_name)
        os.makedirs(site_output_dir, exist_ok=True)

        for page in pages:
            print(f"\n🚀 === ĐANG XỬ LÝ TRANG {page} === 🚀")
            
            # 2. Crawl danh sách (List) cho từng trang
            print(f"--- Crawling danh sách trang {page} ---")
            job_list = await engine.crawl_list(config, page=page)
            print(f"Tìm thấy {len(job_list)} công việc trên trang {page}.")
            
            if not job_list:
                print(f"⚠️ Không tìm thấy công việc nào trên trang {page}. Bỏ qua...")
                continue

            # 3. Crawl chi tiết (Detail)
            limit = args.limit if args.limit else len(job_list)
            print(f"--- Crawling chi tiết ({limit} jobs, Concurrency: {concurrency}) ---")
            deep_data = await engine.crawl_details(job_list, config, limit=limit, concurrency=concurrency)
            
            # 4. Lưu kết quả theo từng trang (Checkpoint)
            output_file = os.path.join(site_output_dir, f"page_{page}.json")
            
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(deep_data, f, indent=2, ensure_ascii=False)
                
            print(f"✅ Đã lưu kết quả trang {page} tại: {output_file}")
            
        print(f"\n🎉 HOÀN THÀNH TOÀN BỘ! Dữ liệu nằm trong: {site_output_dir}")
        
    except Exception as e:
        print(f"❌ Có lỗi xảy ra trong quá trình thực thi: {str(e)}")

if __name__ == "__main__":
    asyncio.run(main())
