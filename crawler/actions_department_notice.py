import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from crawler.modules import get_notice
from configs.config_department import DEPT_URLS

skip_push = os.environ.get("SKIP_PUSH", "false").lower() == "true"

def crawl_department(department):
    if department == "의과대학":
        return department, None, "SKIP"
    try:
        get_notice("단과대", department, None, 2, skip_push=skip_push)
        return department, None, "OK"
    except Exception as e:
        return department, e, "ERROR"

with ThreadPoolExecutor(max_workers=5) as executor:
    futures = {executor.submit(crawl_department, dept): dept for dept in DEPT_URLS.keys()}
    for future in as_completed(futures):
        dept, err, status = future.result()
        if status == "SKIP":
            print(f"의과대학은 NET 이슈로 생략합니다")
        elif status == "OK":
            print(f"{dept} 크롤링 완료")
        else:
            print(f"[ERROR] {dept} 크롤링 실패: {err}")
