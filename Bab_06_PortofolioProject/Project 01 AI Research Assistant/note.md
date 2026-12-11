# Project 01 - AI Research Assistant

Aplikasi RAG berbasis Streamlit: unggah dokumen (PDF/TXT/MD), lalu ajukan pertanyaan dan dapatkan jawaban yang disertai sitasi `[Source N]`.

Menjalankan: `streamlit run app.py`

## app.py
- **Fungsi Utama**: Antarmuka Streamlit untuk upload dokumen, mengelola indeks, dan chat tanya-jawab dengan sitasi.
- **Alur Kerja**:
  - Membuat `ResearchIndex` dan `Retriever` sekali saja via `@st.cache_resource`.
  - Sidebar: upload file → disimpan ke file sementara → `index.add_file()` jika belum terindeks; daftar dokumen bisa dihapus (✕) dan difilter dengan multiselect.
  - Panel Settings: pilihan model (`openai/gpt-4o-mini`, `openai/gpt-4o`), jumlah chunk (`k`), skor relevansi minimum, temperature, dan opsi menampilkan chunk hasil retrieval.
  - Saat ada pertanyaan: `retriever.retrieve()` mengambil chunk relevan; jika kosong, tampilkan pesan "No relevant content".
  - Jika ada chunk: kirim 6 pesan terakhir sebagai history ke `stream_answer()` dan tampilkan jawaban secara streaming dengan `st.write_stream`.
  - Sitasi di jawaban diparse oleh `extract_cited_sources()` lalu daftar sumber ditambahkan di bawah jawaban dan disimpan ke `session_state.messages`.

## src/ingestion.py
- **Fungsi Utama**: Membaca file dan memecahnya menjadi `DocumentChunk` berisi teks, nama sumber, halaman, dan posisi karakter.
- **Alur Kerja**:
  - `DocumentChunk` membuat `doc_id` unik dari hash MD5 `source_chunkindex` (12 karakter).
  - `load_pdf()` mengekstrak teks per halaman dengan `pdfplumber`; `load_text()` membaca TXT/MD sebagai satu halaman.
  - `chunk_page()` memecah teks berdasarkan batas paragraf (`\n\n`) hingga ±`chunk_size` karakter, dengan overlap `overlap` karakter antar chunk.
  - `ingest_file()` memilih loader sesuai ekstensi, lalu meng-chunk setiap halaman dengan nomor `chunk_index` yang berlanjut.

## src/indexer.py
- **Fungsi Utama**: Mengelola koleksi ChromaDB persisten (`research_docs`, metrik cosine) beserta proses embedding.
- **Alur Kerja**:
  - `get_embed_client()` membuat client OpenAI SDK yang diarahkan ke OpenRouter (`base_url` OpenRouter, `OPENROUTER_API_KEY`).
  - `embed_texts()` membuat embedding per batch 100 teks dengan model `openai/text-embedding-3-large`.
  - `add_file()`: ingest file → lewati chunk yang `doc_id`-nya sudah ada → embed → simpan id, teks, embedding, dan metadata ke Chroma.
  - `indexed_sources()`, `is_indexed()`, `remove_file()`, dan `total_chunks` untuk melihat, mengecek, menghapus, dan menghitung isi indeks.

## src/retriever.py
- **Fungsi Utama**: Pencarian semantik terhadap `ResearchIndex` dan mengembalikan daftar `RetrievedChunk`.
- **Alur Kerja**:
  - Embed pertanyaan lewat OpenRouter dengan model embedding yang sama dengan indexer.
  - Query Chroma dengan `n_results = k*2` (over-fetch), opsional filter `where source $in [...]`.
  - Ubah cosine distance menjadi skor similarity (`1 - dist/2`), buang yang di bawah `min_score`.
  - Urutkan berdasarkan skor dan kembalikan top-`k`.

## src/generator.py
- **Fungsi Utama**: Menghasilkan jawaban LLM secara streaming yang hanya berdasarkan sumber yang diberikan.
- **Alur Kerja**:
  - `SYSTEM_PROMPT` mewajibkan setiap klaim diberi sitasi `[Source N]` dan melarang mengarang fakta.
  - `build_context()` menyusun chunk menjadi daftar sumber bernomor (nama file + halaman).
  - `stream_answer()` membuat client OpenRouter (default model `openai/gpt-4o-mini`), menggabungkan system prompt + history + sumber + pertanyaan, lalu memanggil `chat.completions.create(stream=True)` dan meng-`yield` setiap token.

## src/citations.py
- **Fungsi Utama**: Mengambil sitasi dari teks jawaban dan memformat daftar sumber.
- **Alur Kerja**:
  - `extract_cited_sources()` mencari pola `[Source N]` dengan regex, memetakan ke chunk yang sesuai (unik), dan mengembalikan metadata serta cuplikan 200 karakter.
  - `format_sources_for_display()` membuat bagian markdown "**Sources used:**" berisi sumber, halaman, dan skor relevansi.

## Konfigurasi
- `requirements.txt`: openai, chromadb, pdfplumber, streamlit, python-dotenv.
- Semua panggilan LLM dan embedding lewat OpenRouter (`https://openrouter.ai/api/v1`) dengan `OPENROUTER_API_KEY` dari `.env`.
- Indeks lama di `data/chroma_db` dibuat dengan model embedding lain; jika dimensi embedding tidak cocok, hapus folder tersebut lalu upload ulang dokumen.
- Data indeks disimpan di `data/chroma_db`.
