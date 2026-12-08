## 16.2_SelfQuery.py
- **Fungsi Utama**: Mengubah pertanyaan bahasa alami menjadi query semantik dan filter metadata untuk ChromaDB.
- **Alur Kerja**:
  - Mengirim pertanyaan dan skema metadata yang tersedia ke model OpenRouter.
  - Memvalidasi hasil terstruktur, termasuk operator dan nama field metadata.
  - Mengonversi filter menjadi klausa `where` ChromaDB dan menampilkan hasil parsing.
