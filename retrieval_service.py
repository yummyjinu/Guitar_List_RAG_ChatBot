import math
from embedding_service import create_embedding, prepare_question_for_embedding


# 코사인 유사도 계산
def cosine_similarity(vector_a, vector_b):
    dot_product = 0
    magnitude_a = 0
    magnitude_b = 0

    for element_a, element_b in zip(vector_a, vector_b):
        dot_product += element_a * element_b
        magnitude_a += element_a * element_a
        magnitude_b += element_b * element_b

    magnitude_a = math.sqrt(magnitude_a)
    magnitude_b = math.sqrt(magnitude_b)

    if magnitude_a == 0 or magnitude_b == 0:
        return 0.0
    return dot_product / (magnitude_a * magnitude_b)


# 장비 종류(기타 / 멀티 이펙터)별로 각각 유사도를 측정해 top_k개씩 추출
def retrieve_docs_by_embedding(client, doc_index, question, top_k):
    question_text = prepare_question_for_embedding(question)
    question_embedding = create_embedding(client, question_text)

    guitar_results = []
    effector_results = []

    for idx_item in doc_index:
        document = idx_item["document"]
        doc_embedding = idx_item["embedding"]
        similarity = cosine_similarity(question_embedding, doc_embedding)
        result_item = {"similarity": similarity, "document": document}

        if document.get("type") == "electric-guitar":
            guitar_results.append(result_item)
        elif document.get("type") == "multi-effector":
            effector_results.append(result_item)

    guitar_results.sort(key=lambda r: r["similarity"], reverse=True)
    effector_results.sort(key=lambda r: r["similarity"], reverse=True)

    return guitar_results[:top_k], effector_results[:top_k]


# 최소 유사도(min_similarity) 이상인 문서만 필터링
def filter_results_by_similarity(retrieval_results, min_similarity):
    filtered_results = []
    for result in retrieval_results:
        if result["similarity"] >= min_similarity:
            filtered_results.append(result)
    return filtered_results


# 필터링된 기타 / 멀티 이펙터 문서를 LLM에 넘길 참고 문서 문자열로 조합
def build_reference_context(guitar_results, effector_results):
    lines = []

    if guitar_results:
        lines.append("=== [검색된 일렉트릭 기타 목록] ===")
        for item in guitar_results:
            doc = item["document"]
            sim = item["similarity"]
            lines.append(
                f"- ID: {doc.get('id', '')} | 브랜드: {doc.get('brand', '')} | "
                f"모델명: {doc.get('model', '')} | 분류: {doc.get('category', '')} | "
                f"가격: {doc.get('price_krw', 0):,}원 | 원산지: {doc.get('origin', '')} | "
                f"출시일: {doc.get('release_date', '')} | 링크: {doc.get('url', '')} "
                f"(유사도: {sim:.4f})"
            )

    if effector_results:
        lines.append("\n=== [검색된 멀티 이펙터 목록] ===")
        for item in effector_results:
            doc = item["document"]
            sim = item["similarity"]
            lines.append(
                f"- ID: {doc.get('id', '')} | 브랜드: {doc.get('brand', '')} | "
                f"모델명: {doc.get('model', '')} | 분류: {doc.get('category', '')} | "
                f"가격: {doc.get('price_krw', 0):,}원 | 원산지: {doc.get('origin', '')} | "
                f"출시일: {doc.get('release_date', '')} | 링크: {doc.get('url', '')} "
                f"(유사도: {sim:.4f})"
            )

    return "\n".join(lines)