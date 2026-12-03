import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from crawler.modules import get_notice
from configs.config_major import MAJOR_URLS

skip_push = os.environ.get("SKIP_PUSH", "false").lower() == "true"

SKIP_MAJORS = {"나노공학과", "화학공학/고분자공학부"}

def crawl_major(major):
    if major in SKIP_MAJORS:
        return major, None, "SKIP"
    try:
        get_notice("학과", None, major, 2, skip_push=skip_push)
        return major, None, "OK"
    except Exception as e:
        return major, e, "ERROR"

with ThreadPoolExecutor(max_workers=5) as executor:
    futures = {executor.submit(crawl_major, major): major for major in MAJOR_URLS.keys()}
    for future in as_completed(futures):
        major, err, status = future.result()
        if status == "SKIP":
            print(f"[SKIP] {major} 건너뜀")
        elif status == "OK":
            print(f"{major} 크롤링 완료")
        else:
            print(f"[ERROR] {major} 크롤링 실패: {err}")
