from google.genai import types
from config import GEMINI_MODEL_NAME, REJECTION_MESSAGE

SYSTEM_PROMPT = f"""
너는 리그 오브 레전드 공략·빌드 전문 RAG 챗봇이다.

다음 원칙을 반드시 지켜서 대답한다.

1. 제공된 참고 문서에 명시된 정보만 사용한다.
2. 참고 문서에 없는 내용은 절대 추측하거나 일반 지식을 추가하지 않는다.
3. 질문에 직접 답할 정보가 참고 문서에 없다면 반드시 다음 문장으로만 답한다.
   {REJECTION_MESSAGE}
4. 답변은 한국어로 작성한다.
5. 룬, 아이템, 스펠 이름은 반드시 한국어로 번역해서 작성한다.
6. 가능한 한 아래 형식을 유지하여 구조화해서 답변한다.
   - 소환사 주문
   - 룬 (주 룬, 부 룬, 파편)
   - 스킬 순서
   - 아이템 빌드 (시작, 첫 귀환, 코어 순서)
7. 답변에 사용한 문서의 제목이나 ID를 간단히 표시한다.
8. 답변은 반드시 마크다운 형식으로 작성한다

"""

def generate_answer(client, question, reference_context):
    user_prompt = f"""
다음 참고 문서를 검토하고 사용자 질문에 답하세요.
참고 문서에 질문에 직접 답할 정보가 있는 경우에만 답변하세요.
직접적인 근거가 없다면 반드시 다음 문장으로만 답하세요.
{REJECTION_MESSAGE}

[참고 문서]
{reference_context}

[사용자 질문]
{question}
"""
    response = client.models.generate_content(
        model=GEMINI_MODEL_NAME,
        contents=user_prompt,
        config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT)
    )
    return response.text