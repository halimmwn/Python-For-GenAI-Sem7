# Module 20 - Evaluation and Observability

Panggilan LLM (judge dan latihan) memakai OpenAI SDK yang diarahkan ke OpenRouter (`base_url="https://openrouter.ai/api/v1"`, `OPENROUTER_API_KEY`).

## 20.2 structured logging/logging.py
- **Fungsi Utama**: Logging terstruktur dalam format JSON satu baris dan middleware log request.
- **Alur Kerja**:
  - Menghapus folder file dari `sys.path` agar `import logging` tidak memuat file ini sendiri.
  - `JSONFormatter` mengubah log record menjadi JSON (`ts`, `level`, `logger`, `msg`, exception, dan field `extra`).
  - `configure_logging()` memasang handler stdout dengan formatter JSON pada root logger.
  - `log_requests` mencatat request start/completed dengan `request_id`, method, path, status code, dan latensi.

## 20.3 request tracing/tracer.py
- **Fungsi Utama**: Tracer sederhana berbasis span untuk mengukur tiap tahap request.
- **Alur Kerja**:
  - `Span` menyimpan trace/span/parent id, waktu, atribut, event, dan status; `duration_ms` dihitung saat span selesai.
  - `Tracer.span()` adalah context manager: membuat span, menandai `error` bila ada exception, lalu menyimpan dan me-log span.
  - `traced_rag_query()` mencontohkan trace RAG: span induk `rag_request` dengan anak `retrieve` dan `generate`.

## 20.4 llm as judge evaluation/llm_judge.py
- **Fungsi Utama**: Evaluasi jawaban RAG memakai LLM sebagai juri (`openai/gpt-4o` via OpenRouter).
- **Alur Kerja**:
  - `judge()` memanggil LLM dengan `temperature=0` dan `response_format=json_object`, lalu mem-parse `score` dan `reasoning` menjadi `EvalScore` (lulus bila ≥ 0.7).
  - `eval_faithfulness`, `eval_answer_relevance`, `eval_hallucination` memakai prompt juri berbeda untuk tiap metrik.
  - `eval_conciseness` menggabungkan skor LLM dengan rasio panjang jawaban terhadap panjang ideal.
  - `run_eval_suite()` menjalankan tiga metrik untuk setiap `RAGEvalCase` dan menghitung rata-ratanya.

## 20.5 automated regression testing/regression_suite.py
- **Fungsi Utama**: Mendeteksi penurunan skor evaluasi dibanding baseline.
- **Alur Kerja**:
  - `RegressionSuite` memuat dan menyimpan baseline skor dalam file JSON.
  - `compare_to_baseline()` menandai metrik yang turun lebih dari `threshold` (default 0.05).
  - `run_regression_check()` menjalankan pipeline untuk setiap test case, menilai hasilnya dengan eval suite, lalu membandingkan ke baseline.

## 20.6 metrics dashboard/metrics_dashboard.py
- **Fungsi Utama**: Dashboard Streamlit untuk metrik sistem GenAI (data simulasi).
- **Alur Kerja**:
  - `get_metrics()` (di-cache) membuat 200 data latensi, biaya, dan skor evaluasi acak dengan seed tetap.
  - Baris KPI: total request, error rate, rata-rata latensi, dan rata-rata biaya per request.
  - Menampilkan P50/P95/P99 dan histogram latensi, progress bar skor evaluasi, serta grafik biaya rolling 20 request.

## 20.7 production checklist/production_checklist.py
- **Fungsi Utama**: Daftar periksa kesiapan produksi untuk pipeline CI/CD.
- **Alur Kerja**:
  - `CHECKLIST` berisi 21 item dalam kategori security, reliability, observability, evaluation, dan performance.
  - `print_checklist()` mencetak setiap item beserta cara memeriksanya.

## 20.8 exercises/module_20_exercises.py
- **Fungsi Utama**: Latihan modul: tracer span JSON, evaluasi nightly, monitor halusinasi, dan atribusi biaya per sesi.
- **Alur Kerja**:
  - `SpanTracer` mencatat durasi dan atribut tiap span lalu mencetaknya sebagai JSON.
  - `run_nightly_eval()` membaca pasangan QA dari SQLite, menilai faithfulness dengan LLM, memberi alert untuk skor < 0.75, dan menulis hasil ke file JSON harian.
  - `ObservabilityDB` menyimpan pasangan eval, catatan halusinasi, dan biaya LLM (dihitung dari `MODEL_COST_PER_1K`).
  - `create_obs_app()` menyediakan `POST /v1/rag` (trace embedding → retrieval → reranking → generation), `GET /monitoring/hallucination-rate` (7 hari), `GET /analytics/cost`, dan `GET /analytics/cost/daily`.

## Cara Menjalankan
- `python "20.2 structured logging/logging.py"`
- `python "20.3 request tracing/tracer.py"`
- `python "20.5 automated regression testing/regression_suite.py"`
- `streamlit run "20.6 metrics dashboard/metrics_dashboard.py"`
- `python "20.7 production checklist/production_checklist.py"`
- `python "20.8 exercises/module_20_exercises.py"`
- `20.4` adalah modul fungsi; import `llm_judge` lalu panggil `run_eval_suite(...)`.
