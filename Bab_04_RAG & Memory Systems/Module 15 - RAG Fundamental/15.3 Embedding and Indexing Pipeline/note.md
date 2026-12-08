## 15.3 EmbeddingAndIndex.py
- **Fungsi Utama**: Membuat embedding untuk teks dan menyimpan chunk beserta metadata ke koleksi ChromaDB.
- **Alur Kerja**:
  - Memuat konfigurasi environment dan menginisialisasi klien OpenRouter.
  - Membuat embedding secara bertahap dalam batch.
  - Menyimpan chunk yang belum terindeks, melewatkan ID yang sudah ada, dan menyediakan operasi untuk menghapus dokumen serta menghitung isi koleksi.
