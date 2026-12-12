# Project 03 - Multi-Agent Content Studio

Pipeline pembuatan artikel dengan CrewAI: empat agen (Researcher → Writer → Editor → SEO Specialist) bekerja berurutan. Backend FastAPI menjalankan pipeline sebagai background job; frontend Streamlit menampilkan progres via SSE dan hasil artikel.

Menjalankan:
- Backend: `uvicorn backend.main:app --reload`
- Frontend: `streamlit run frontend/app.py`

## backend/tools.py
- **Fungsi Utama**: Tool kustom CrewAI (turunan `BaseTool`) untuk analisis teks dan riset.
- **Alur Kerja**:
  - `WordCountTool`: menghitung kata, kalimat, paragraf, rata-rata kata per kalimat, estimasi waktu baca (200 wpm), dan penilaian keterbacaan.
  - `SEOAnalyserTool`: menghitung kemunculan dan densitas keyword, jumlah heading H1/H2/H3, keberadaan list, lalu memberi skor SEO 0-100 dan rekomendasi.
  - `ResearchSummaryTool`: masih mock, mengembalikan fakta, statistik, dan sudut pandang tulisan generik untuk topik dan audiens.

## backend/crew.py
- **Fungsi Utama**: Merakit crew CrewAI berdasarkan `ContentBrief` (topik, audiens, tone, target kata, keyword utama).
- **Alur Kerja**:
  - Membuat `LLM` CrewAI dengan `provider="anthropic"` yang diarahkan ke xKiro (`base_url` `https://api.xkiro.com`, `XKIRO_API_KEY`), model default `qwen/qwen3.7-flash:free`, dan `max_tokens=4000`. Parameter `temperature` tidak dikirim karena ditolak oleh versi Anthropic SDK yang terpasang.
  - Membuat 4 agen dengan role, goal, backstory, dan tool masing-masing: researcher (`ResearchSummaryTool`), writer dan editor (`WordCountTool`), SEO specialist (`SEOAnalyserTool` + `WordCountTool`).
  - Membuat 4 task berantai lewat `context`: research brief → artikel → hasil edit + catatan editor → artikel teroptimasi SEO + meta description + laporan SEO.
  - Menggabungkan semuanya dalam `Crew` dengan `Process.sequential`.

## backend/jobs.py
- **Fungsi Utama**: Job manager in-memory untuk menjalankan crew secara asinkron.
- **Alur Kerja**:
  - `Job` menyimpan status (`pending/running/completed/failed`), log progres, hasil, error, dan waktu.
  - `create_job()` membuat ID 8 karakter; `get_job()` mengambil job.
  - `run_job()` mengubah status ke running, menjalankan `progress_updater` yang menambah log tahapan tiap 3 detik (simulasi), dan menjalankan `crew.kickoff` di thread pool agar event loop tidak terblokir.
  - Setelah selesai, status, hasil/error, dan waktu selesai diperbarui.

## backend/main.py
- **Fungsi Utama**: API FastAPI untuk membuat dan memantau job konten.
- **Alur Kerja**:
  - `lifespan` membuat `JobManager` saat server start.
  - `POST /jobs` (202): validasi request (Pydantic), buat `ContentBrief`, daftarkan `run_job` sebagai `BackgroundTasks`, lalu langsung kembalikan `job_id`.
  - `GET /jobs/{job_id}`: polling status, progres, hasil, dan waktu berjalan.
  - `GET /jobs/{job_id}/stream`: SSE yang mengirim baris progres baru tiap detik sampai event `done` (hasil) atau `error`.
  - `GET /health`: cek status server.

## frontend/app.py
- **Fungsi Utama**: UI Streamlit untuk mengisi content brief dan menampilkan progres serta artikel hasil.
- **Alur Kerja**:
  - Sidebar: input topik, keyword, audiens, tone, target kata, dan model; tombol "Generate Article" aktif bila topik dan keyword terisi.
  - Memakai `requests.Session` dengan `trust_env=False` agar koneksi localhost tidak lewat proxy sistem.
  - Saat generate: `POST /jobs` → ambil `job_id` → baca stream `/jobs/{job_id}/stream`.
  - Event `progress` memperbarui log dan indikator tahap (Researcher/Writer/Editor/SEO); event `done` menandai semua tahap selesai, menampilkan artikel, menyimpannya ke riwayat, dan menyediakan tombol download `.md`.
  - Menampilkan error bila pipeline gagal atau backend tidak bisa dihubungi.

## Konfigurasi
- Semua panggilan LLM lewat xKiro (`https://api.xkiro.com`, format Anthropic) dengan `XKIRO_API_KEY` dari `.env`; pilihan model di frontend hanya `qwen/qwen3.7-flash:free`.
- Pilihan model di frontend dikirim ke `/jobs`, tetapi `main.py` belum meneruskannya ke `build_crew`, sehingga crew selalu memakai model default.
- `CONTENT_BACKEND_URL` (default `http://localhost:8000`) untuk frontend.
