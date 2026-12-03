import os
from crawler.modules import get_notice
from configs.config_major import MAJOR_URLS

skip_push = os.environ.get("SKIP_PUSH", "false").lower() == "true"

# 학과 공지 데이터 설정
for major in MAJOR_URLS.keys():
    if major == "나노공학과":
        print(f"[SKIP] {major} 건너뜀")
        continue

    get_notice("학과", None, major, 2, skip_push=skip_push)
    print(major, "크롤링 완료")
