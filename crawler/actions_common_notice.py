import os
from crawler.modules import get_notice

skip_push = os.environ.get("SKIP_PUSH", "false").lower() == "true"

# 전체 공지 데이터 설정
get_notice("전체", None, None, 2, skip_push=skip_push)
print("전체 공지 크롤링 완료")
