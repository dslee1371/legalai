from openai import OpenAI

from backend.app.config import settings

_client: OpenAI | None = None


def get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(
            base_url=settings.vllm_base_url,
            api_key="not-needed",
        )
    return _client


SYSTEM_PROMPT = """당신은 한국 법률 문서 전문 AI 어시스턴트입니다.
제공된 계약서 조항을 기반으로 정확하고 근거 있는 답변을 제공합니다.

규칙:
1. 반드시 제공된 문맥(context)에 기반하여 답변하세요.
2. 문맥에 없는 내용은 "제공된 문서에서 해당 정보를 찾을 수 없습니다"라고 답변하세요.
3. 관련 조항 번호를 인용하여 답변하세요.
4. 법률 용어를 정확하게 사용하세요."""


def generate_answer(question: str, context_chunks: list[dict]) -> str:
    context_parts = []
    for i, chunk in enumerate(context_chunks, 1):
        title = chunk.get("article_title", "")
        header = f"[참조 {i}] {title}" if title else f"[참조 {i}]"
        context_parts.append(f"{header}\n{chunk['content']}")

    context = "\n\n---\n\n".join(context_parts)

    user_message = f"""다음은 계약서에서 검색된 관련 조항입니다:

{context}

---

질문: {question}

위 조항을 참고하여 답변해 주세요."""

    client = get_client()
    response = client.chat.completions.create(
        model=settings.vllm_model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        temperature=0.1,
        max_tokens=2048,
    )

    return response.choices[0].message.content


async def generate_answer_stream(question: str, context_chunks: list[dict]):
    context_parts = []
    for i, chunk in enumerate(context_chunks, 1):
        title = chunk.get("article_title", "")
        header = f"[참조 {i}] {title}" if title else f"[참조 {i}]"
        context_parts.append(f"{header}\n{chunk['content']}")

    context = "\n\n---\n\n".join(context_parts)

    user_message = f"""다음은 계약서에서 검색된 관련 조항입니다:

{context}

---

질문: {question}

위 조항을 참고하여 답변해 주세요."""

    client = get_client()
    stream = client.chat.completions.create(
        model=settings.vllm_model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        temperature=0.1,
        max_tokens=2048,
        stream=True,
    )

    for chunk in stream:
        if chunk.choices[0].delta.content:
            yield chunk.choices[0].delta.content
