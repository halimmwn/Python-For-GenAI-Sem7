## 16.1 hyde.py
- **Fungsi Utama**: Menggunakan dokumen hipotetis yang dibuat dari query untuk meningkatkan retrieval semantik.
- **Alur Kerja**:
  - Membuat passage hipotetis melalui xKiro.
  - Membuat embedding passage dan, opsional, query asli melalui OpenRouter.
  - Mengambil hasil dari koleksi, menggabungkan chunk duplikat berdasarkan ID dokumen dan indeks, lalu mengurutkannya berdasarkan skor.
