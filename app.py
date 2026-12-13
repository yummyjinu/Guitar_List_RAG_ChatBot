import json
import os
import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from google import genai
from pydantic import BaseModel

from config import DOC_PATH, ENV_PATH, MIN_SIMILARITY, REJECTION_MESSAGE, STATIC_DIR, TOP_K
from embedding_service import load_or_create_doc_index
from llm_service import generate_answer
from retrieval_service import (
    build_reference_context,
    filter_results_by_similarity,
    retrieve_docs_by_embedding,
)

load_dotenv(ENV_PATH)
api_key = os.getenv("GEMINI_API_KEY")

if api_key is None:
    raise RuntimeError(".env 파일에 GEMINI_API_KEY가 없습니다.")

client = genai.Client(api_key=api_key)

# 지식 데이터 로드 및 임베딩 인덱스 준비
with open(DOC_PATH, "r", encoding="utf-8") as f:
    docs = json.load(f)

doc_index = load_or_create_doc_index(client, docs)

app = FastAPI()
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class QuestionRequest(BaseModel):
    question: str

@app.get("/")
def index():
    target = STATIC_DIR / "index.html"
    print(">>> 실제 불러오는 HTML 경로:", target.resolve())
    return FileResponse(target, headers={"Cache-Control": "no-store"})


@app.post("/ask")
def ask(request: QuestionRequest):
    print("\n[서버] POST /ask 요청을 받았습니다.")
    print("[서버] 사용자 질문:", request.question)

    # 1. 기타 / 멀티 이펙터 분리 유사도 검색
    guitar_top, effector_top = retrieve_docs_by_embedding(
        client, doc_index, request.question, TOP_K
    )

    # 2. 최소 유사도 필터링
    filtered_guitars = filter_results_by_similarity(guitar_top, MIN_SIMILARITY)
    filtered_effectors = filter_results_by_similarity(effector_top, MIN_SIMILARITY)

    # 3. 참고 문서 문자열 생성
    reference_context = build_reference_context(filtered_guitars, filtered_effectors)

    if not reference_context.strip():
        print("[서버] 유사도 기준을 통과한 문서가 없습니다.")
        answer = REJECTION_MESSAGE
    else:
        answer = generate_answer(client, request.question, reference_context)

    response_data = {
        "question": request.question,
        "answer": answer,
    }
    print("[서버] 클라이언트에 응답을 반환합니다.")
    return response_data


def main():
    uvicorn.run(app, host="127.0.0.1", port=8010)


if __name__ == "__main__":
    main()