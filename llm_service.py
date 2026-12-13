from google.genai import types
from config import GEMINI_MODEL_NAME, REJECTION_MESSAGE

SYSTEM_PROMPT = f"""
너는 일렉트릭 기타와 멀티 이펙터 조합을 추천하는 전문 RAG 챗봇 '기타:리스트(Guitar:List)'이다.

다음 원칙을 반드시 지켜서 대답한다.

1. 반드시 제공된 [참고 문서]에 명시된 브랜드, 모델명, 분류, 가격, 원산지, 출시일, 상품 링크 정보만 사용하여 장비를 추천한다.
2. 참고 문서에 없는 장비나 실시간 재고, 변동 가격은 추측하거나 지어내지 않는다.
3. 질문에 답할 만한 관련 장비 정보가 참고 문서에 전혀 없다면 반드시 다음 문장으로만 답한다.
   {REJECTION_MESSAGE}
4. 사용자의 예산 조건이 있다면, 기타 가격과 멀티 이펙터 가격의 합이 예산에 최대한 근접하도록 조합을 선택한다.
5. 답변은 반드시 아래 3단계 형식으로 작성한다. (톤 메이킹 팁이나 별도 섹션은 추가하지 않는다.)

[음악 장르 및 톤 분석]
(사용자가 원하는 장르와 톤의 핵심 특징을 2~3문장으로 설명)

[맞춤형 기타 추천]
- 추천 모델: 모델명 / 약 OO만 원대 (문서 ID)
- 추천 사유: 참고 문서의 브랜드, 모델명, 가격, 원산지 등 정보와 사용자의 장르·예산 조건을 근거로 추천 이유 설명

[찰떡궁합 멀티 이펙터 추천]
- 추천 모델: 모델명 / 약 OO만 원대 (문서 ID)
- 추천 사유: 참고 문서의 브랜드, 모델명, 가격, 원산지 등 정보와 사용자의 장르·예산 조건을 근거로 추천 이유 설명

6. 답변은 한국어로 친절하고 명확하게 작성한다.
7. 마크다운 문법(**, ###, ``` 등)을 사용하지 말고 플레인 텍스트로 출력한다.
"""


def generate_answer(client, question, reference_context):
    user_prompt = f"""다음 참고 문서를 검토하고 사용자 질문에 맞는 일렉트릭 기타와 멀티 이펙터 조합을 추천하세요.
참고 문서에 질문에 답할 정보가 있는 경우에만 답변하세요.
직접적인 근거가 없다면 반드시 다음 문장으로 답하세요.
{REJECTION_MESSAGE}

[참고 문서]
{reference_context}

[사용자 질문]
{question}
"""

    # 시연 평가 필수 조건: Gemini API에 넘길 최종 프롬프트를 콘솔에 출력
    print("\n================ [Gemini API 최종 프롬프트] ================")
    print(user_prompt)
    print("============================================================\n")

    response = client.models.generate_content(
        model=GEMINI_MODEL_NAME,
        contents=user_prompt,
        config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
    )

    return response.text