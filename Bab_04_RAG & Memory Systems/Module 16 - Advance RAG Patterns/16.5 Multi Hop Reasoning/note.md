## 16.5_MultiHopReasoning.py
- **Fungsi Utama**: Mengambil konteks secara bertahap dengan membuat query lanjutan saat hasil retrieval belum cukup menjawab pertanyaan.
- **Alur Kerja**:
  - Mengambil chunk untuk pertanyaan awal dan menghapus duplikat.
  - Meminta model OpenRouter menentukan apakah perlu pencarian tambahan.
  - Mengulang retrieval hingga konteks cukup atau jumlah hop maksimum tercapai.
