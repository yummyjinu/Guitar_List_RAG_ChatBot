import json
import random
import re
import time
from pathlib import Path

from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

# 저장 경로 설정
DATA_DIR = Path(__file__).resolve().parent
OUTPUT_PATH = DATA_DIR / "guitar_data.json"

# 수집 대상 URL
GUITAR_BASE_URL = "https://www.schoolmusic.co.kr/Shop/index.php3?var=Middle&large_number=1&page={page}"
EFFECTOR_BASE_URL = "https://www.schoolmusic.co.kr/Shop/index.php3?var=Middle&large_number=87&abc=sale&nobn=1&page={page}"


def create_driver():
    """차단 방지 옵션이 적용된 크롬 웹드라이버 생성"""
    options = Options()
    options.add_argument("--window-size=1400,900")
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument(
        "user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    )
    return webdriver.Chrome(options=options)


def to_full_url(href):
    if href.startswith("http"):
        return href
    if href.startswith("/"):
        return "https://www.schoolmusic.co.kr" + href
    return "https://www.schoolmusic.co.kr/Shop/" + href.lstrip("./")


def is_excluded_item(text, item_type):
    """패키지 및 단품 악세사리(보호필름, 케이스, 어댑터 등) 필터링"""
    if "패키지" in text or "추가 구성품" in text:
        return True

    # 증정/포함 문구가 없는 보호필름·어댑터 단품 제외
    if "보호필름" in text and "증정" not in text:
        return True
    if "어댑터" in text and "포함" not in text and "증정" not in text:
        return True

    if item_type == "multi-effector":
        exclude_keywords = ["케이스", "가방", "파워서플라이", "페달보드", "케이블", "스탠드", "브라켓"]
        if any(k in text for k in exclude_keywords) and "증정" not in text and "포함" not in text:
            return True

    return False


def collect_detail_urls(driver, url_template, item_type, need_count, max_pages=10):
    """목록 페이지에서 상품 상세 URL 수집"""
    urls = []
    seen = set()

    for page in range(1, max_pages + 1):
        if len(urls) >= need_count:
            break

        url = url_template.format(page=page)
        print(f"[목록 수집] {item_type} - {page}페이지")
        driver.get(url)
        time.sleep(random.uniform(2.5, 4.0))

        soup = BeautifulSoup(driver.page_source, "html.parser")
        for link in soup.select("a[href*='Good_no']"):
            if len(urls) >= need_count:
                break

            raw_text = link.get_text(" ", strip=True)
            if not raw_text.startswith("상품번호"):
                continue
            if is_excluded_item(raw_text, item_type):
                continue

            full_url = to_full_url(link.get("href", ""))
            if full_url not in seen:
                seen.add(full_url)
                urls.append(full_url)

    print(f"  -> {item_type} 상세 URL {len(urls)}건 확보\n")
    return urls


def extract_field(lines, label, skip_next=None):
    """라인 리스트에서 특정 라벨 바로 다음 값 추출"""
    for i, line in enumerate(lines):
        if line == label and i + 1 < len(lines):
            val = lines[i + 1]
            if skip_next and val == skip_next and i + 2 < len(lines):
                return lines[i + 2]
            return val
    return ""


def parse_detail_page(driver, url, item_type, item_id):
    """상세 페이지에서 스쿨뮤직 100% 원본 텍스트 정보 추출"""
    driver.get(url)
    time.sleep(random.uniform(1.8, 3.0))

    soup = BeautifulSoup(driver.page_source, "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()

    lines = [line.strip() for line in soup.get_text("\n", strip=True).splitlines() if line.strip()]

    model = extract_field(lines, "상품명")
    brand = extract_field(lines, "브랜드")
    category = extract_field(lines, "분류")
    price_text = extract_field(lines, "판매가")
    origin = extract_field(lines, "제조국(원산지)")
    release_date = extract_field(lines, "동일모델의 출시년월", skip_next="(제조일자 아님)")

    price_match = re.search(r"(\d{1,3}(?:,\d{3})+)", price_text)
    price_krw = int(price_match.group(1).replace(",", "")) if price_match else 0

    return {
        "id": item_id,
        "type": item_type,
        "brand": brand,
        "model": model,
        "category": category,
        "price_krw": price_krw,
        "origin": origin,
        "release_date": release_date,
        "url": url,
    }


def save_json(items):
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)


def crawl_category(url_template, item_type, id_prefix, target_count, max_pages, accumulated_items):
    """카테고리별 새 브라우저 세션으로 안정적 수집 + 중간 자동 저장"""
    driver = create_driver()
    results = []
    try:
        # 상세 필터링 대비 여유분(+15) 확보
        urls = collect_detail_urls(driver, url_template, item_type, target_count + 15, max_pages)

        for url in urls:
            if len(results) >= target_count:
                break

            item_id = f"{id_prefix}_{len(results) + 1:03d}"
            try:
                item = parse_detail_page(driver, url, item_type, item_id)

                # 모델명/가격 누락 또는 불필요 상품 제외
                if not item["model"] or item["price_krw"] <= 0:
                    continue
                if is_excluded_item(item["model"], item_type):
                    continue

                results.append(item)
                print(
                    f"[{len(results)}/{target_count}] {item_id} | {item['brand']} | "
                    f"{item['model']} | {item['price_krw']:,}원"
                )

                # 10건마다 중간 저장
                if len(results) % 10 == 0:
                    save_json(accumulated_items + results)

            except Exception as e:
                print(f"[건너뜀] 수집 실패 ({url}): {e}")
    finally:
        driver.quit()

    return results


def main():
    all_items = []

    guitars = crawl_category(
        GUITAR_BASE_URL,
        item_type="electric-guitar",
        id_prefix="eg",
        target_count=120,
        max_pages=12,
        accumulated_items=all_items,
    )
    all_items.extend(guitars)
    save_json(all_items)

    # 카테고리 전환 시 잠시 대기 (차단 방지)
    print("\n--- 일렉기타 수집 완료. 5초 후 멀티이펙터 수집을 시작합니다 ---\n")
    time.sleep(5.0)

    effectors = crawl_category(
        EFFECTOR_BASE_URL,
        item_type="multi-effector",
        id_prefix="me",
        target_count=40,
        max_pages=6,
        accumulated_items=all_items,
    )
    all_items.extend(effectors)
    save_json(all_items)

    print(f"\n[최종 완료] 원본 데이터 총 {len(all_items)}건 저장됨 -> {OUTPUT_PATH}")
    print(f"  - 일렉트릭 기타: {len(guitars)}건")
    print(f"  - 멀티 이펙터: {len(effectors)}건")


if __name__ == "__main__":
    main()