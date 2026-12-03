import os
from crawler.modules import get_notice
from configs.config_department import DEPT_URLS

skip_push = os.environ.get("SKIP_PUSH", "false").lower() == "true"

# 단과대 공지 데이터 설정
for department in DEPT_URLS.keys():
    if department == "의과대학":
        print("의과대학은 NET 이슈로 생략합니다")
        continue
    try:
        get_notice("단과대", department, None, 2, skip_push=skip_push)
        print(department, "크롤링 완료")
    except Exception as e:
        print(f"[ERROR] {department} 크롤링 실패: {e}")
