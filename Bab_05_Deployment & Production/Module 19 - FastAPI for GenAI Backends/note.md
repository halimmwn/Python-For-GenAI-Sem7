# Module 19 - FastAPI for GenAI Backends

Semua panggilan LLM dan embedding memakai OpenAI SDK yang diarahkan ke OpenRouter (`base_url="https://openrouter.ai/api/v1"`, `OPENROUTER_API_KEY`). Model default `openai/gpt-4o-mini`, embedding `openai/text-embedding-3-small`.

## 19.3 core application/main.py
- **Fungsi Utama**: Kerangka aplikasi FastAPI: lifespan, CORS, middleware timing, dan global exception handler.
- **Alur Kerja**:
  - `lifespan` membuat satu `AsyncOpenAI` client ke OpenRouter (`app.state.openai`) saat start dan menutupnya saat shutdown.
  - CORS diatur dari env `ALLOWED_ORIGINS` (default `*`).
  - Middleware menambahkan header `X-Process-Time-Ms` di setiap response.
  - Exception yang tidak tertangani dicatat ke log dan dikembalikan sebagai JSON 500.
  - `GET /` mengembalikan status dan link ke `/docs`.

## 19.4 request response models/requests.py & responses.py
- **Fungsi Utama**: Skema Pydantic untuk validasi request dan bentuk response API.
- **Alur Kerja**:
  - `ChatRequest` membatasi jumlah pesan, rentang `temperature` dan `max_tokens`, serta memvalidasi model terhadap daftar model OpenRouter yang diizinkan.
  - `RAGRequest` dan `EmbedRequest` mendefinisikan input untuk RAG dan embedding.
  - `ChatResponse`, `RAGResponse`, `HealthResponse` mendefinisikan field output.

## 19.5 chat endpoint with streaming/chat.py
- **Fungsi Utama**: Router chat ke LLM (biasa dan streaming SSE) yang dilindungi API key.
- **Alur Kerja**:
  - `verify_api_key` mengecek header `X-API-Key` terhadap env `API_KEYS` (default `dev-key-123`); salah → 401.
  - `POST /v1/chat`: menyusun pesan (system prompt opsional), memanggil `chat.completions.create`, lalu mengembalikan jawaban, jumlah token, dan latensi.
  - `POST /v1/chat/stream`: completion dengan `stream=True`, mengirim event SSE `token` per potongan teks, lalu `done` berisi jumlah token; error dikirim sebagai event `error`.

## 19.5 chat endpoint with streaming/run_app.py
- **Fungsi Utama**: Penggabung agar router 19.5 bisa dijalankan sebagai server.
- **Alur Kerja**:
  - Memuat `app` dari `19.3 core application/main.py` dan `router` dari `chat.py` dengan `importlib`.
  - Mendaftarkan router chat ke app dengan prefix `/v1`.
  - Dijalankan dengan `python -m uvicorn run_app:app --reload --app-dir "Bab_05_Deployment & Production\Module 19 - FastAPI for GenAI Backends\19.5 chat endpoint with streaming"`, lalu dicoba lewat `/docs` dengan header `X-API-Key: dev-key-123`.

## 19.6 rag endpoint/rag.py
- **Fungsi Utama**: Indexing dokumen dan query RAG dengan ChromaDB in-memory.
- **Alur Kerja**:
  - `POST /v1/rag/index`: membuat Chroma client dan koleksi (cosine) bila belum ada, embed semua teks dalam satu batch, lalu simpan teks, embedding, dan metadata.
  - `POST /v1/rag/query`: embed pertanyaan → cari `k` chunk terdekat (opsional filter metadata) → 404 bila koleksi tidak ada.
  - Chunk disusun sebagai konteks `[Source: ...]`, LLM diminta menjawab hanya dari konteks, lalu sumber dikembalikan beserta skor similarity (`1 - distance/2`).

## 19.7 background tasks and rate limiting/rate_limit_and_bg.py
- **Fungsi Utama**: Logging interaksi ke SQLite di background dan rate limiter per API key.
- **Alur Kerja**:
  - `log_to_db()` menyimpan session, query, potongan response, token, dan latensi ke `/tmp/interactions.db`; dipanggil lewat `BackgroundTasks`.
  - `RateLimiter` menyimpan timestamp request per key dalam jendela 60 detik (dilindungi `asyncio.Lock`); melebihi batas → HTTP 429 dengan header `Retry-After`.
  - Blok `__main__` menjalankan demo log dan satu pengecekan rate limit.

## 19.8 health and metrics endpoints/health.py
- **Fungsi Utama**: Endpoint operasional untuk monitoring.
- **Alur Kerja**:
  - `GET /health`: menghitung uptime dan mengecek koneksi ke OpenRouter lewat `models.list()`; status `ok` atau `degraded`.
  - `GET /metrics`: uptime dan counter request/error/token dari `app.state`.

## 19.9 running and testing/test_chat.py
- **Fungsi Utama**: Test pytest yang merakit app dari file 19.3, 19.5, 19.6, dan 19.8.
- **Alur Kerja**:
  - Memuat modul dari path folder dengan `importlib`, lalu mendaftarkan router chat, rag, dan health ke app.
  - `test_health` → 200; `test_chat_missing_auth` → 401/403 tanpa header; `test_chat_invalid_model` → 422 untuk model yang tidak diizinkan.
  - Menjalankan lifespan (`with TestClient(app)`), jadi `OPENROUTER_API_KEY` harus ada di `.env`.

## 19.10 exercises/module_19_exercises.py
- **Fungsi Utama**: Latihan modul: endpoint embedding, streaming chat dengan riwayat SQLite, metrics, dan integration test async.
- **Alur Kerja**:
  - `ConversationStore` menyimpan dan membaca riwayat percakapan per `session_id` di SQLite.
  - `create_exercise_app()` menyediakan `POST /v1/embed`, `POST /v1/chat/stream` (menyimpan pesan user dan jawaban, menghitung token), `GET /v1/sessions/{id}`, dan `GET /metrics`.
  - `run_integration_tests()` memakai `httpx.AsyncClient` + `ASGITransport` untuk menguji keempat endpoint dan mencetak `[PASS]` per endpoint.

## Cara Menjalankan
- Test: `python -m pytest "19.9 running and testing/test_chat.py" -v`
- Latihan: `python "19.10 exercises/module_19_exercises.py"`
- Rate limit demo: `python "19.7 background tasks and rate limiting/rate_limit_and_bg.py"`
