## 18.5_PerformancePatterns.py
- **Fungsi Utama**: Mendemonstrasikan pola performa Streamlit: `@st.cache_resource` untuk koneksi ChromaDB, `@st.cache_data` untuk data benchmark JSON, dan progress bar untuk proses indexing yang lama.
- **Alur Kerja**:
  - `get_vector_store()` membuat koleksi ChromaDB persisten di folder `chroma_db` satu kali per proses server, lalu dipakai ulang di setiap rerun.
  - Membuat `benchmark_results.json` contoh jika belum ada, lalu `load_benchmark_results()` membacanya dan menyimpan hasilnya di cache selama satu jam.
  - Waktu eksekusi tiap fungsi ditampilkan; pada rerun kedua waktunya turun drastis karena diambil dari cache.
  - Tombol "Index dokumen" menjalankan `index_with_progress()` pada 5 dokumen contoh dengan progress bar dan status per file.
  - Tombol "Bersihkan cache" mengosongkan `st.cache_data` dan `st.cache_resource` sehingga rerun berikutnya memuat ulang semuanya.
- **Cara Menjalankan**: `python -m streamlit run "Bab_05_Deployment & Production\Module 18 - Building AI Apps with Streamlit\18.5 Performance Patterns\18.5_PerformancePatterns.py"`
