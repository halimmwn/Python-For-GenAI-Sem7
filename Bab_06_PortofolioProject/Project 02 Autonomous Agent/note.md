# Project 02 - Autonomous Agent

Agen ReAct berbasis LangGraph dengan beberapa tool (calculator, python_repl, web_search, get_datetime, save_note). Backend FastAPI menyediakan endpoint biasa dan streaming SSE; frontend Streamlit menampilkan proses pemanggilan tool secara real-time.

Menjalankan:
- Backend: `uvicorn backend.main:app --reload`
- Frontend: `streamlit run frontend/app.py`

## backend/tools.py
- **Fungsi Utama**: Mendefinisikan skema dan implementasi tool yang bisa dipanggil agen.
- **Alur Kerja**:
  - `TOOL_SCHEMAS` berisi nama, deskripsi, dan `input_schema` (JSON Schema) untuk setiap tool.
  - `calculator()` mengevaluasi ekspresi matematika dengan `eval` tanpa builtins, hanya fungsi dari modul `math`.
  - `python_repl()` menulis kode ke file sementara dan menjalankannya sebagai subprocess (timeout 15 detik, output maksimal 3000 karakter).
  - `web_search()` masih mock: mengembalikan 3 hasil palsu dalam format JSON.
  - `get_datetime()` mengembalikan waktu sekarang; `save_note()` / `get_notes()` menyimpan catatan per `session_id` di memori.
  - `TOOL_FUNCTIONS` memetakan nama tool ke fungsinya.

## backend/agent.py
- **Fungsi Utama**: Membangun graph agen ReAct dengan LangGraph (node LLM ↔ node tools) dan checkpointer memori.
- **Alur Kerja**:
  - `make_agent()` membuat client OpenAI SDK yang diarahkan ke OpenRouter (default model `openai/gpt-4o-mini`) dan mengubah `TOOL_SCHEMAS` ke format tool OpenAI.
  - `_to_openai_messages()` mengonversi pesan internal (blok `text`, `tool_use`, `tool_result`) ke format pesan OpenAI (`tool_calls`, role `tool`).
  - `llm_node` memanggil LLM dengan daftar tool, lalu menyimpan respons sebagai blok `text`/`tool_use` dan menambah `iteration`.
  - `tool_node` menjalankan setiap `tool_use` (menyisipkan `session_id` untuk `save_note`) dan mengembalikan blok `tool_result`.
  - `route` mengarahkan ke `tools` bila ada pemanggilan tool, atau ke `END` bila tidak ada atau `MAX_ITERATIONS` (15) tercapai.
  - Graph: `START → llm → (tools → llm)* → END`, dikompilasi dengan `MemorySaver` agar state tersimpan per `thread_id`.
  - `extract_final_answer()` mengambil teks assistant terakhir; `extract_tool_calls()` mengumpulkan semua pemanggilan tool untuk ditampilkan.

## backend/main.py
- **Fungsi Utama**: API FastAPI untuk menjalankan agen.
- **Alur Kerja**:
  - `lifespan` membuat agen dan checkpointer sekali saat server start.
  - `POST /agent/query`: menjalankan `agent.invoke()` dan mengembalikan jawaban, daftar tool call, jumlah iterasi, dan latensi.
  - `POST /agent/query/stream`: `agent.astream(stream_mode="updates")` lalu mengirim event SSE `thinking`, `tool_call`, `tool_result`, dan terakhir `done` berisi jawaban final.
  - `GET /agent/sessions/{session_id}/notes`: menampilkan catatan yang disimpan agen.
  - `GET /health`: status dan uptime server.

## frontend/app.py
- **Fungsi Utama**: UI chat Streamlit yang terhubung ke backend agen via SSE.
- **Alur Kerja**:
  - Membuat `session_id` acak (8 karakter); tombol "New session" mereset sesi dan riwayat.
  - Sidebar berisi contoh tugas yang bisa diklik (disimpan sebagai `pending_query`).
  - Saat ada query: `POST /agent/query/stream`, membaca baris `data: ...`, lalu memperbarui status (💭 thinking, 🔧 tool, ✓ selesai) dan menampilkan input tool di expander.
  - Event `done` menampilkan jawaban final; jawaban dan daftar tool call disimpan ke riwayat.
  - Menampilkan pesan error bila backend tidak bisa dihubungi.

## Konfigurasi
- Semua panggilan LLM lewat OpenRouter (`https://openrouter.ai/api/v1`) dengan `OPENROUTER_API_KEY` dari `.env`.
- `AGENT_BACKEND_URL` (default `http://localhost:8000`) untuk frontend.
