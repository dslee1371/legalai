from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from backend.app.models import ChatRequest, ChatResponse, RetrievedChunk
from backend.app.services import embedder, elastic, llm

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("/", response_model=ChatResponse)
async def chat(request: ChatRequest):
    query_embedding = embedder.embed_query(request.question)

    results = elastic.search_similar(
        query_embedding=query_embedding,
        top_k=request.top_k,
        document_id=request.document_id,
    )

    answer = llm.generate_answer(request.question, results)

    sources = [
        RetrievedChunk(
            chunk_id=r["chunk_id"],
            document_id=r["document_id"],
            article_title=r["article_title"],
            content=r["content"],
            score=r["score"],
        )
        for r in results
    ]

    return ChatResponse(answer=answer, sources=sources)


@router.post("/stream")
async def chat_stream(request: ChatRequest):
    query_embedding = embedder.embed_query(request.question)

    results = elastic.search_similar(
        query_embedding=query_embedding,
        top_k=request.top_k,
        document_id=request.document_id,
    )

    async def event_generator():
        import json

        sources = [
            {
                "chunk_id": r["chunk_id"],
                "document_id": r["document_id"],
                "article_title": r["article_title"],
                "content": r["content"],
                "score": r["score"],
            }
            for r in results
        ]
        yield f"data: {json.dumps({'type': 'sources', 'sources': sources}, ensure_ascii=False)}\n\n"

        async for token in llm.generate_answer_stream(request.question, results):
            yield f"data: {json.dumps({'type': 'token', 'content': token}, ensure_ascii=False)}\n\n"

        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
