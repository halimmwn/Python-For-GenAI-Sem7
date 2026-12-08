## 15.6 Reranking.py
- **Fungsi Utama**: Mengurutkan ulang chunk hasil retrieval berdasarkan relevansi terhadap query menggunakan model bahasa.
- **Alur Kerja**:
  - Mengirim kandidat chunk dan query ke model untuk memperoleh skor relevansi.
  - Memvalidasi format serta rentang skor yang dikembalikan.
  - Memperbarui skor dan mengembalikan sejumlah chunk dengan peringkat tertinggi.
