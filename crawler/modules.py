import requests
from lxml import html
from configs.config_common import XPATH, BASE_URL
from configs.config_department import DEPT_XPATHS, DEPT_URLS, pin_dept
from configs.config_major import MAJOR_XPATHS, MAJOR_URLS, pin_major
from configs.config_firebase import db
from urllib.parse import urljoin
from google.cloud import firestore
from configs.config_topic_map import mapper
import re
import hashlib

_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8",
}

def _fetch(session, url, timeout=30):
    resp = session.get(url, timeout=timeout)
    resp.raise_for_status()
    return html.fromstring(resp.content)

def _text(tree, xpath):
    nodes = tree.xpath(xpath)
    return nodes[0].text_content().strip() if nodes else None

def _attr(tree, xpath, attr):
    nodes = tree.xpath(xpath)
    return nodes[0].get(attr) if nodes else None

def generate_hash(type, department, major, title, uploader):
    key = f"{type.strip()}|{(department or '').strip()}|{(major or '').strip()}|{title.strip()}|{(uploader or '').strip()}"
    return hashlib.md5(key.encode()).hexdigest()

def get_xpath(type, department, major):
    if type == "전체":
        return XPATH
    elif type == "단과대":
        return DEPT_XPATHS.get(department, {})
    elif type == "학과":
        return MAJOR_XPATHS.get(major, {})
    else:
        raise ValueError(f"알 수 없는 공지: {type, department, major}")

def get_base_url(type, department, major):
    if type == "전체":
        return BASE_URL
    elif type == "단과대":
        return DEPT_URLS.get(department, "")
    elif type == "학과":
        return MAJOR_URLS.get(major, "")
    else:
        raise ValueError(f"알 수 없는 공지: {type, department, major}")

def try_or_default(func, default):
    try:
        return func()
    except:
        return default

def get_views(tree, xpaths, i):
    if not xpaths.get("views"):
        return 'null'
    text = _text(tree, xpaths["views"].format(i))
    return text if text is not None else 'null'

def clean_notice_fields(department, major, title, date, views):
    if department == "약학대학":
        match = re.match(r"^\d+\.\s*", title)
        if match:
            title = title[match.end():]
    if department == "의과대학":
        views = views[4:]
    if major == "화학과":
        date = date[14:]
        views = views[6:]

def save_notice(hash, notice_data, skip_push=False):
    doc_ref = db.collection("notices").document(hash)
    doc = doc_ref.get()

    if not doc.exists:
        notice_data["created_at"] = firestore.SERVER_TIMESTAMP
        notice_data["push_sent"] = True if skip_push else False
        notice_data["push_sent_at"] = None

    notice_data["updated_at"] = firestore.SERVER_TIMESTAMP
    doc_ref.set(notice_data, merge=True)

def get_notice(type, department, major, max_pages, skip_push=False):
    base_url = get_base_url(type, department, major)
    xpaths = get_xpath(type, department, major)

    if not xpaths.get("title"):
        return

    session = requests.Session()
    session.headers.update(_HEADERS)

    for page_num in range(max_pages):
        if department == "약학대학":
            full_url = f"{base_url}&page={page_num + 1}#subcon"
        elif department == "의과대학":
            full_url = urljoin(base_url, f"?keyword=&startpage=1&bcode=nt&pg={page_num + 1}")
        else:
            offset = page_num * 10
            full_url = urljoin(base_url, f"?mode=list&&articleLimit=10&article.offset={offset}")

        tree = _fetch(session, full_url)

        pinned_count = 0
        if department in pin_dept or major in pin_major:
            if major == "건축학과(건축학계열)":
                pinned_xpath = '//*[@id="item_body"]/div[2]/div[1]/div/div[2]/div/div/div/ul/li/dl/dt[contains(@class, "board-list-content-top")]'
            else:
                pinned_xpath = '//*[@id="jwxe_main_content"]/div/div/div[2]/ul/li/dl/dt[contains(@class, "board-list-content-top")]'
            pinned_count = len(tree.xpath(pinned_xpath))

            for i in range(1, pinned_count + 1):
                try:
                    title = _text(tree, xpaths["title"].format(i))
                    if title is None:
                        break
                    category = try_or_default(lambda: _text(tree, xpaths["category"].format(i)) or "없음", "없음")
                    uploader = _text(tree, xpaths["uploader"].format(i)) or ""
                    date = _text(tree, xpaths["date"].format(i)) or ""
                    views = get_views(tree, xpaths, i)
                    link = urljoin(base_url, _attr(tree, xpaths["link"].format(i), "href") or "")

                    clean_notice_fields(department, major, title, date, views)

                    hash = generate_hash(type, department, major, title, uploader)
                    save_notice(hash, {
                        "type": type, "department": department, "major": major,
                        "title": title, "category": category, "uploader": uploader,
                        "date": date, "views": views, "url": link, "isPinned": True,
                    }, skip_push=skip_push)
                except Exception as e:
                    print(f"[{type} - {department} - {major}] 고정공지 {i}번 에러: {e}")

        i = pinned_count + 1
        notice_count = 0

        while notice_count < 10:
            try:
                title = _text(tree, xpaths["title"].format(i))
                if title is None:
                    return

                category = try_or_default(lambda: _text(tree, xpaths["category"].format(i)) or "없음", "없음")
                uploader = _text(tree, xpaths["uploader"].format(i)) or ""
                date = _text(tree, xpaths["date"].format(i)) or ""
                views = get_views(tree, xpaths, i)
                link = urljoin(base_url, _attr(tree, xpaths["link"].format(i), "href") or "")

                clean_notice_fields(department, major, title, date, views)

                hash = generate_hash(type, department, major, title, uploader)
                save_notice(hash, {
                    "type": type, "department": department, "major": major,
                    "title": title, "category": category, "uploader": uploader,
                    "date": date, "views": views, "url": link, "isPinned": False,
                }, skip_push=skip_push)
                notice_count += 1
                i += 1

            except Exception as e:
                print(f"[{type} - {department} - {major}] 일반공지 {i}번 에러: {e}")
                return
