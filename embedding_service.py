import json
import time

from google.genai import types

from config import EMBEDDING_DIMENSION, EMBEDDING_MODEL_NAME, EMD_PATH


# 웹페이지에서 입력받은 질문에 과업을 의미하는 task를 붙여서 의도를 명확하게 한다.
def prepare_question_for_embedding(question):
    return f"task: question answering | query: {question}"


# 스쿨뮤직 원본 데이터 필드를 하나의 문자열로 결합하여 임베딩
def prepare_document_for_embedding(document):
    item_type = "일렉트릭 기타" if document.get("type") == "electric-guitar" else "멀티 이펙터"
    brand = document.get("brand", "")
    model = document.get("model", "")
    category = document.get("category", "")
    price = document.get("price_krw", 0)
    origin = document.get("origin", "")
    release_date = document.get("release_date", "")

    return (
        f"종류: {item_type} | 브랜드: {brand} | 모델명: {model} | "
        f"분류: {category} | 가격: {price:,}원 | 원산지: {origin} | 출시일: {release_date}"
    )


# 임의의 text를 임베딩 벡터로 변환
def create_embedding(client, text):
    result = client.models.embed_content(
        model=EMBEDDING_MODEL_NAME,
        contents=text,
        config=types.EmbedContentConfig(output_dimensionality=EMBEDDING_DIMENSION),
    )
    return result.embeddings[0].values


# 문서 리스트를 임베딩하여 doc_index 생성
def create_document_index(client, docs):
    doc_index = []
    print("\n=== 문서 임베딩 생성 ===")
    for index, doc in enumerate(docs, start=1):
        doc_id = doc["id"]
        model = doc.get("model", "(모델명 없음)")
        doc_text = prepare_document_for_embedding(doc)
        print(f"{index}/{len(docs)} {doc_id} / {model}")
        doc_embedding = create_embedding(client, doc_text)
        doc_index.append({"document": doc, "embedding": doc_embedding})
        time.sleep(0.7)  # 무료 티어 분당 100회 요청 제한 방지
    print("\n=== 문서 임베딩 생성 완료 ===")
    return doc_index


# doc_index를 파일로 저장
def save_document_index(doc_index):
    index_data = {
        "embedding_model": EMBEDDING_MODEL_NAME,
        "embedding_dimension": EMBEDDING_DIMENSION,
        "item": doc_index,
    }

    with open(EMD_PATH, "w", encoding="utf-8") as f:
        json.dump(index_data, f, ensure_ascii=False)

    print("임베딩 인덱스를 저장했습니다.", EMD_PATH)


def load_saved_index():
    with open(EMD_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def load_or_create_doc_index(client, docs):
    if EMD_PATH.exists():
        print("저장된 임베딩 인덱스를 발견했습니다.")
        index_data = load_saved_index()
        return index_data["item"]
    doc_index = create_document_index(client, docs)
    save_document_index(doc_index)
    return doc_index