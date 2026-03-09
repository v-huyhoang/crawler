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
        self.browser_config = BrowserConfig(headless=True, verbose=False)
        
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
            
            return strategy.extract(url, result.html)

    async def crawl_details(self, job_list: List[Dict[str, Any]], site_config: Dict[str, Any], limit: int = 5, concurrency: int = 3) -> List[Dict[str, Any]]:
        detail_cfg = site_config["detail_extraction"]
        jobs_to_crawl = job_list[:limit]
        
        print(f"🚀 Đang lấy chi tiết cho {len(jobs_to_crawl)} công việc (Độ ưu tiên đồng thời: {concurrency})...")

        semaphore = asyncio.Semaphore(concurrency)

        async def crawl_job_with_semaphore(crawler, job, strategy):
            async with semaphore:
                job_data = job.copy()
                try:
                    # Truy cập trang chi tiết
                    result = await crawler.arun(
                        url=job["url"], 
                        config=CrawlerRunConfig(cache_mode=CacheMode.BYPASS)
                    )
                    
                    if result.success:
                        if detail_cfg["strategy"] == "llm":
                            # Logic cho LLM (có thể mở rộng sau)
                            job_data["details"] = "LLM extraction not yet fully integrated in concurrent mode"
                        else:
                            # Logic cho CSS (mặc định)
                            if strategy:
                                extracted = strategy.extract(job["url"], result.html)
                                job_data["details"] = extracted[0] if extracted else "Không tìm thấy selector chi tiết"
                            else:
                                job_data["details"] = "Thiếu extraction strategy"
                    else:
                        job_data["details"] = f"Lỗi crawl: {result.error_message}"
                except Exception as e:
                    job_data["details"] = f"Lỗi hệ thống: {str(e)}"
                
                print(f"  - Done: {job['title'][:30]}...")
                return job_data

        async with AsyncWebCrawler(config=self.browser_config) as crawler:
            strategy = None
            if detail_cfg["strategy"] == "css":
                strategy = JsonCssExtractionStrategy(detail_cfg["schema"])

            # Tạo danh sách các task để chạy đồng thời
            tasks = [crawl_job_with_semaphore(crawler, job, strategy) for job in jobs_to_crawl]
            
            # Thực thi tất cả các task và chờ kết quả
            results = await asyncio.gather(*tasks)
        
        return results
