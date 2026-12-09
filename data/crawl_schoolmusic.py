import json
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
    """macOS용 크롬 웹드라이버 생성"""
    options = Options()
    # options.add_argument("--headless=new")
    options.add_argument("--window-size=1400,900")
    options.add_argument("--disable-gpu")
    return webdriver.Chrome(options=options)


def extract_brand(model_name):
    """모델명 앞부분의 [태그]를 제거하고 브랜드명 추출"""
    cleaned = re.sub(r"^(\[.*?\]\s*)+", "", model_name).strip()
    parts = cleaned.split()
    return parts[0] if parts else ""


def parse_product_text(raw_text):
    """'상품번호 : ... 21 % 586,000원 465,000원' 형태에서 모델명과 실판매가 분리"""
    # 1. 모든 '000,000원' 가격 추출 (마지막 가격이 실제 판매가)
    prices = re.findall(r"(\d{1,3}(?:,\d{3})+)\s*원", raw_text)
    price_krw = int(prices[-1].replace(",", "")) if prices else ""

    # 2. 앞쪽 '상품번호 : 12345' 제거
    model = re.sub(r"^상품번호\s*:\s*\d+\s*", "", raw_text)

    # 3. 뒤쪽 할인율('20 % ...') 및 가격('1,000,000원 ...') 제거
    model = re.sub(r"\s+\d+\s*%.*$", "", model)
    model = re.sub(r"\s+\d{1,3}(?:,\d{3})+\s*원.*$", "", model)
    model = model.replace("로그인할인제품", "").strip()

    return model, price_krw


def crawl_category(driver, url_template, item_type, id_prefix, target_count, max_pages=10):
    """스쿨뮤직 카테고리 페이지를 순회하며 상품 정보 수집"""
    results = []
    seen_models = set()

    for page in range(1, max_pages + 1):
        if len(results) >= target_count:
            break

        url = url_template.format(page=page)
        print(f"[수집 중] {item_type} - {page}페이지 이동")
        driver.get(url)
        time.sleep(2.0)

        soup = BeautifulSoup(driver.page_source, "html.parser")
        for tag in soup(["script", "style"]):
            tag.decompose()

        product_links = soup.select("a[href*='Good_no']")

        for link in product_links:
            if len(results) >= target_count:
                break

            raw_text = link.get_text(" ", strip=True)

            # 진짜 상품 카드('상품번호 : ...')만 필터링 (사이드바/메뉴 제외)
            if not raw_text.startswith("상품번호"):
                continue

            model_name, price_krw = parse_product_text(raw_text)

            # 패키지 상품 및 중복 제외
            if not model_name or "패키지" in model_name or model_name in seen_models:
                continue

            # 부품/악세사리 제외 최소 가격 필터
            min_price = 150000 if item_type == "electric-guitar" else 100000
            if isinstance(price_krw, int) and price_krw < min_price:
                continue

            seen_models.add(model_name)
            idx = len(results) + 1

            results.append({
                "id": f"{id_prefix}_{idx:03d}",
                "type": item_type,
                "brand": extract_brand(model_name),
                "model": model_name,
                "price_krw": price_krw,
                "core_features": "",
                "best_genre": "",
                "tone_desc": "",
            })

        print(f"  -> 현재 누적 수집 건수 ({item_type}): {len(results)}건")

    return results


def main():
    driver = create_driver()
    try:
        # 일렉트릭 기타 120건, 멀티 이펙터 40건 수집 (총 160건)
        guitars = crawl_category(
            driver,
            GUITAR_BASE_URL,
            item_type="electric-guitar",
            id_prefix="eg",
            target_count=120,
            max_pages=10,
        )
        effectors = crawl_category(
            driver,
            EFFECTOR_BASE_URL,
            item_type="multi-effector",
            id_prefix="me",
            target_count=40,
            max_pages=5,
        )

        all_items = guitars + effectors

        with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
            json.dump(all_items, f, ensure_ascii=False, indent=2)

        print(f"\n[최종 완료] 총 {len(all_items)}건 저장됨 -> {OUTPUT_PATH}")
        print(f"  - 일렉트릭 기타: {len(guitars)}건")
        print(f"  - 멀티 이펙터: {len(effectors)}건")

    finally:
        driver.quit()


if __name__ == "__main__":
    main()