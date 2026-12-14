from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"
STATIC_DIR = BASE_DIR / "static"

DOC_PATH = DATA_DIR / "lol_docs.json"
EMD_PATH = DATA_DIR / "embedding_index.json"
ENV_PATH = BASE_DIR / ".env"

# 챗봇 기본 정보
CHATBOT_NAME = "롤 빌드 챗봇"
CHATBOT_DESC = "리그 오브 레전드 챔피언 빌드, 룬, 스킬 순서, 라인전 팁을 안내합니다."

# 임베딩 설정
EMBEDDING_MODEL_NAME = "gemini-embedding-2"
EMBEDDING_DIMENSION = 768
TOP_K = 3

MIN_SIMILARITY = 0.45

# 생성 모델 설정
GEMINI_MODEL_NAME = "gemini-3.1-flash-lite"
REJECTION_MESSAGE = "제공된 지식에서는 확인할 수 없습니다."

