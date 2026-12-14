import json
from pathlib import Path
from google import genai
from google.genai import types

from config import EMBEDDING_DIMENSION, EMBEDDING_MODEL_NAME, EMD_PATH, DOC_PATH, API_KEY


def prepare_document_for_embedding(document):
    title = document.get("title", "none")
    content = document.get("content", "")
    return f"title: {title} | text: {content}"


def create_embeddings_batch(client, texts, batch_size=250):
    """여러 텍스트를 배치로 임베딩"""
    all_embeddings = []
    total = len(texts)

    for i in range(0, total, batch_size):
        batch = texts[i:i + batch_size]
        print(f"  임베딩 중: {i + 1}~{min(i + batch_size, total)} / {total}")

        result = client.models.embed_content(
            model=EMBEDDING_MODEL_NAME,
            contents=batch,
            config=types.EmbedContentConfig(output_dimensionality=EMBEDDING_DIMENSION)
        )
        all_embeddings.extend([e.values for e in result.embeddings])

    return all_embeddings


def create_document_index(client, docs):
    print("\n=== 문서 임베딩 생성 ===")

    # 모든 문서 텍스트 준비
    texts = [prepare_document_for_embedding(doc) for doc in docs]

    # 배치 임베딩
    embeddings = create_embeddings_batch(client, texts, batch_size=250)

    # 결과 조합
    doc_index = []
    for doc, embedding in zip(docs, embeddings):
        doc_index.append({
            "document": doc,
            "embedding": embedding
        })

    print("=== 문서 임베딩 생성 완료 ===")
    return doc_index


def save_document_index(doc_index):
    index_data = {
        "embedding_model": EMBEDDING_MODEL_NAME,
        "embedding_dimension": EMBEDDING_DIMENSION,
        "item": doc_index
    }
    with open(EMD_PATH, "w", encoding="utf-8") as f:
        json.dump(index_data, f, ensure_ascii=False)
    print(f"임베딩 인덱스를 저장했습니다. {EMD_PATH}")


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


def main():
    # 문서 로드
    if not DOC_PATH.exists():
        raise FileNotFoundError(f"문서 파일이 없습니다: {DOC_PATH}")

    with open(DOC_PATH, "r", encoding="utf-8") as f:
        documents = json.load(f)

    print(f"문서 {len(documents)}개 로드")

    # 클라이언트 생성
    client = genai.Client(api_key=API_KEY)

    # 임베딩 생성 또는 로드
    doc_index = load_or_create_doc_index(client, documents)
    print(f"완료: {len(doc_index)}개 문서 임베딩")


if __name__ == "__main__":
    main()