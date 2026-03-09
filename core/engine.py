import asyncio
import json
import os
from pathlib import Path
from typing import List, Dict, Any

from crawl4ai import AsyncWebCrawler
from crawl4ai.async_configs import BrowserConfig, CrawlerRunConfig, CacheMode, LLMConfig
from crawl4ai.extraction_strategy import JsonCssExtractionStrategy, LLMExtractionStrategy

class CrawlerEngine:
    def __init__(self):
        # Kích hoạt magic_mode để giả lập trình duyệt người dùng tốt hơn, tránh bị chặn
        self.browser_config = BrowserConfig(
            headless=True, 
            verbose=False,
            magic_mode=True,
            # Giảm bớt tài nguyên tiêu thụ
            extra_args=["--disable-gpu", "--disable-dev-shm-usage"]
        )
        self.history_dir = Path("history")
        self.history_dir.mkdir(exist_ok=True)
        
    def _get_history_file(self, site_name: str) -> Path:
        return self.history_dir / f"{site_name}_history.txt"

    def _normalize_url(self, url: str) -> str:
        # Bỏ các tham số query (tracking) để nhận diện job chính xác hơn
        return url.split('?')[0]

    def load_history(self, site_name: str) -> set:
        history_file = self._get_history_file(site_name)
        if not history_file.exists():
            return set()
        with open(history_file, "r", encoding="utf-8") as f:
            return set(self._normalize_url(line.strip()) for line in f if line.strip())

    def save_history(self, site_name: str, urls: List[str]):
        history_file = self._get_history_file(site_name)
        with open(history_file, "a", encoding="utf-8") as f:
            for url in urls:
                normalized = self._normalize_url(url)
                f.write(f"{normalized}\n")
        
    def load_config(self, site_name: str) -> Dict[str, Any]:
        config_path = Path(f"config/{site_name}.json")
        if not config_path.exists():
            raise FileNotFoundError(f"Không tìm thấy cấu hình cho site: {site_name}")
        with open(config_path, "r", encoding="utf-8") as f:
            return json.load(f)

    async def crawl_list(self, site_config: Dict[str, Any], page: int = None) -> List[Dict[str, Any]]:
        if page and "pagination_pattern" in site_config["urls"]:
            url = site_config["urls"]["pagination_pattern"].format(page=page)
        else:
            url = site_config["urls"]["list"]
            
        list_cfg = site_config["list_extraction"]
        
        if list_cfg["strategy"] == "css":
            strategy = JsonCssExtractionStrategy(list_cfg["schema"])
        else:
            raise ValueError("Hiện tại list chỉ hỗ trợ strategy 'css'")

        run_config = CrawlerRunConfig(
            cache_mode=CacheMode.BYPASS,
            exclude_external_links=False
        )

        async with AsyncWebCrawler(config=self.browser_config) as crawler:
            result = await crawler.arun(url=url, config=run_config)
            if not result.success:
                print(f"Lỗi crawl list: {result.error_message}")
                return []
            
            extracted_data = strategy.extract(url, result.html)
            
            # Xử lý URL tương đối
            from urllib.parse import urljoin
            for item in extracted_data:
                if item.get("url") and not item["url"].startswith("http"):
                    item["url"] = urljoin(url, item["url"])
            
            return extracted_data

    async def crawl_details(self, job_list: List[Dict[str, Any]], site_config: Dict[str, Any], limit: int = 5, concurrency: int = 3, exclude_urls: set = None) -> List[Dict[str, Any]]:
        detail_cfg = site_config["detail_extraction"]
        
        # Lọc bỏ URL đã crawl
        if exclude_urls:
            jobs_to_crawl = [job for job in job_list if self._normalize_url(job["url"]) not in exclude_urls][:limit]
            skipped_count = len([job for job in job_list if self._normalize_url(job["url"]) in exclude_urls])
            if skipped_count > 0:
                print(f"⏩ Đã bỏ qua {skipped_count} công việc đã tồn tại trong lịch sử.")
        else:
            jobs_to_crawl = job_list[:limit]
        
        if not jobs_to_crawl:
            print("✨ Tất cả công việc trong trang này đã được crawl trước đó.")
            return []

        print(f"🚀 Đang lấy chi tiết cho {len(jobs_to_crawl)} công việc mới (Độ ưu tiên đồng thời: {concurrency})...")

        semaphore = asyncio.Semaphore(concurrency)
        successful_urls = []

        async def crawl_job_with_semaphore(crawler, job, strategy, max_retries=3):
            async with semaphore:
                job_data = job.copy()
                last_error = ""
                
                for attempt in range(max_retries):
                    try:
                        # Thêm delay nhỏ giữa các request để tránh bị rate limit
                        if attempt > 0:
                            wait_time = (attempt + 1) * 2
                            print(f"  ⚠️ Thử lại lần {attempt} cho: {job['title'][:20]}... sau {wait_time}s")
                            await asyncio.sleep(wait_time)
                            
                        result = await crawler.arun(
                            url=job["url"], 
                            config=CrawlerRunConfig(
                                cache_mode=CacheMode.BYPASS,
                                page_timeout=90000, # Tăng lên 90s
                            )
                        )
                        
                        if result.success:
                            successful_urls.append(job["url"])
                            if detail_cfg["strategy"] == "llm":
                                job_data["details"] = "LLM extraction not yet fully integrated in concurrent mode"
                            else:
                                if strategy:
                                    extracted = strategy.extract(job["url"], result.html)
                                    job_data["details"] = extracted[0] if extracted else "Không tìm thấy selector chi tiết"
                                else:
                                    job_data["details"] = "Thiếu extraction strategy"
                            
                            print(f"  ✅ Done: {job['title'][:30]}...")
                            return job_data
                        else:
                            last_error = result.error_message
                            if "Timeout" in last_error:
                                # Nếu bị timeout, loop sẽ tự động thử lại
                                continue
                            else:
                                # Nếu lỗi khác thì thoát sớm (hoặc tùy bạn muốn thử lại không)
                                break
                                
                    except Exception as e:
                        last_error = str(e)
                        await asyncio.sleep(1)
                
                # Nếu chạy hết số lần retry mà vẫn lỗi
                job_data["details"] = f"Lỗi sau {max_retries} lần thử: {last_error}"
                print(f"  ❌ Thất bại: {job['title'][:20]}... ({last_error[:50]})")
                return job_data

        async with AsyncWebCrawler(config=self.browser_config) as crawler:
            strategy = None
            if detail_cfg["strategy"] == "css":
                strategy = JsonCssExtractionStrategy(detail_cfg["schema"])

            tasks = [crawl_job_with_semaphore(crawler, job, strategy) for job in jobs_to_crawl]
            results = await asyncio.gather(*tasks)
        
        # Lưu vào history ngay lập tức
        if successful_urls:
            self.save_history(site_config.get("site_name", "unknown").lower(), successful_urls)
            
        return results
