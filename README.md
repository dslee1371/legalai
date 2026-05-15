  아키텍처 요약

  [Frontend]  →  [FastAPI Backend]  →  [Elasticsearch 8.x]
  (업로드/채팅)    (파이프라인 처리)      (벡터 + BM25 검색)
                        ↓
                  [vLLM Server]
               (Qwen2.5-32B / A100)

  파이프라인 흐름

  1. 문서 업로드 (PDF/DOC)
  - extractor.py - PyMuPDF(PDF), python-docx(DOC) 텍스트 추출

  2. 법률 문서 청킹
  - chunker.py - 제X조 패턴 기반 조항별 분리 (기존 etl1.py 로직 통합)
  - 긴 조항은 overlap 포함 sub-chunking 
  
  3. 임베딩
  - embedder.py - BAAI/bge-m3 (1024차원, 한국어 지원)

  4. Elasticsearch 인덱싱
  - elastic.py - dense_vector(cosine) + nori 형태소 분석기
  
  5. RAG 질의
  - 질문 → 임베딩 → kNN 검색 → 관련 조항 + 질문 → Qwen LLM → 답변 (SSE 스트리밍)

  ---
  실행 방법
  
  # 1. Elasticsearch 시작
  docker compose up -d elasticsearch

  # 2. nori 플러그인 설치 (최초 1회)
  docker exec legalai-es bin/elasticsearch-plugin install analysis-nori
  docker compose restart elasticsearch

  # 3. GPU 서버에서 vLLM 실행 (A100)
  bash scripts/vllm_serve.sh

  # 4. 백엔드 실행
  pip install -r backend/requirements.txt
  uvicorn backend.app.main:app --port 8080

  # 5. 브라우저에서 http://localhost:8080 접속

  환경 변수로 설정 변경 가능합니다 (LEGAL_RAG_ 접두사, 예: LEGAL_RAG_VLLM_BASE_URL).
