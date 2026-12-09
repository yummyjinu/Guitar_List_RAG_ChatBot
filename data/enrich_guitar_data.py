import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

DATA_DIR = Path(__file__).resolve().parent
BASE_DIR = DATA_DIR.parent
ENV_PATH = BASE_DIR / ".env"
DATA_PATH = DATA_DIR / "guitar_data.json"

load_dotenv(ENV_PATH)
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise RuntimeError(".env 파일에 GEMINI_API_KEY가 없습니다.")

client = genai.Client(api_key=api_key)


def enrich_batch(batch):
    prompt = f"""
아래는 스쿨뮤직에서 수집한 악기 데이터 목록이다.
각 항목의 모델명과 브랜드명을 깔끔하게 정제하고, 빈 칸("core_features", "best_genre", "tone_desc")을 채워서 JSON 배열로 반환해줘.

규칙:
1. 반드시 순수 JSON 배열(`[...]`)만 출력한다.
2. 기존의 "id", "type", "price_krw" 값은 절대 변경하지 말고 그대로 유지한다.
3. "brand": 깔끔한 영문 브랜드명만 남긴다. (예: "베일톤" -> "Valeton", "보스" -> "Boss", "아이바네즈" -> "Ibanez")
4. "model": 앞뒤의 모든 홍보/부가 문구를 제거하고 핵심 모델명만 깔끔하게 남긴다.
   - 제거 대상: [액정보호필름 증정], [New], [세일페스타] 같은 대괄호 태그, "어댑터 포함", "한글매뉴얼 다운로드", "검증된 글로벌 베스트셀러!"와 같은 수식어
   - 예시: "[액정보호필름 증정] 핫톤 Hotone Ampero 2 Stomp 앰프모델러 & 멀티이펙터" -> "Hotone Ampero II Stomp"
5. "core_features": 해당 모델의 핵심 스펙 1문장 (기타는 바디/픽업/넥 특징, 멀티이펙터는 앰프모델링/오디오인터페이스/헤드폰 출력 등)
6. "best_genre": ["Rock", "Heavy Metal", "J-Pop", "J-Rock", "Blues"] 중에서 가장 잘 어울리는 장르 2~3개를 리스트로 작성
7. "tone_desc": 해당 장비의 톤 특징과 추천 포인트를 한국어 1~2문장으로 작성

[입력 데이터]
{json.dumps(batch, ensure_ascii=False)}
"""
    response = client.models.generate_content(
        model="gemini-3.1-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    return json.loads(response.text)

def main():
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        items = json.load(f)

    print(f"총 {len(items)}건 정제 시작...")
    enriched_all = []
    batch_size = 15

    for i in range(0, len(items), batch_size):
        batch = items[i : i + batch_size]
        print(f"[진행 중] {i + 1} ~ {min(i + batch_size, len(items))} / {len(items)}")
        try:
            enriched_batch = enrich_batch(batch)
            enriched_all.extend(enriched_batch)
        except Exception as e:
            print(f"  -> 오류 발생 ({i + 1}번 배치), 원본 유지: {e}")
            enriched_all.extend(batch)
        time.sleep(0.5)

    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(enriched_all, f, ensure_ascii=False, indent=2)

    print(f"\n[완료] {len(enriched_all)}건 정제 저장 완료 -> {DATA_PATH}")


if __name__ == "__main__":
    main()