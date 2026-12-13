from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"
STATIC_DIR = BASE_DIR / "static"

DOC_PATH = DATA_DIR / "guitar_data.json"
EMD_PATH = DATA_DIR / "embedding_index.json"
ENV_PATH = BASE_DIR / ".env"

# 챗봇 기본 정보
CHATBOT_NAME = "기타:리스트 (Guitar:List)"
CHATBOT_DESC = "원하는 음악 장르와 예산에 맞는 일렉트릭 기타와 멀티 이펙터 조합을 추천합니다."

# 임베딩 설정
EMBEDDING_MODEL_NAME = "gemini-embedding-2"
EMBEDDING_DIMENSION = 768
TOP_K = 3  # 기타 3개, 멀티 이펙터 3개씩 추출

# 유사도 경계치 (테스트하면서 0.5 ~ 0.6 사이로 조정)
MIN_SIMILARITY = 0.5

# 생성 모델 설정
GEMINI_MODEL_NAME = "gemini-3.1-flash-lite"
REJECTION_MESSAGE = "제공된 악기 데이터베이스에서는 해당 질문에 대한 정보를 확인할 수 없습니다."