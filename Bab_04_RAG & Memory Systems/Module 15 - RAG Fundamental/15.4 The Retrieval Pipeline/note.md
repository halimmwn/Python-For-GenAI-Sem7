## 15.4_TheRetrievalPipeline.py
- **Fungsi Utama**: Mengubah query menjadi embedding, mencari chunk relevan di koleksi ChromaDB, dan mengurutkan hasil berdasarkan skor kemiripan.
- **Alur Kerja**:
  - Menginisialisasi klien OpenRouter untuk membuat embedding query.
  - Mengirim pencarian top-k ke ChromaDB dengan filter metadata opsional.
  - Mengubah jarak cosine menjadi skor kemiripan dan mengembalikan metadata hasil.
