import asyncio
from crawl4ai import AsyncWebCrawler
from crawl4ai.async_configs import BrowserConfig, CrawlerRunConfig, CacheMode

async def debug_careerviet():
    url = "https://careerviet.vn/vi/tim-viec-lam/nhan-vien-ky-thuat-may-phat-dien.35C6B581.html"
    async with AsyncWebCrawler(config=BrowserConfig(headless=True)) as crawler:
        result = await crawler.arun(url=url, config=CrawlerRunConfig(cache_mode=CacheMode.BYPASS))
        if result.success:
            with open("output/careerviet_debug.html", "w", encoding="utf-8") as f:
                f.write(result.html)
            print("Đã lưu HTML tại output/careerviet_debug.html")
        else:
            print(f"Lỗi: {result.error_message}")

if __name__ == "__main__":
    asyncio.run(debug_careerviet())
