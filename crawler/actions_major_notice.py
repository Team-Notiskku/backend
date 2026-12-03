import os
from crawler.modules import get_notice
from configs.config_major import MAJOR_URLS

skip_push = os.environ.get("SKIP_PUSH", "false").lower() == "true"

# 학과 공지 데이터 설정
for major in MAJOR_URLS.keys():
    if major in ("나노공학과", "화학공학/고분자공학부"):
        print(f"[SKIP] {major} 건너뜀")
        continue

    try:
        get_notice("학과", None, major, 2, skip_push=skip_push)
        print(major, "크롤링 완료")
    except Exception as e:
        print(f"[ERROR] {major} 크롤링 실패: {e}")
