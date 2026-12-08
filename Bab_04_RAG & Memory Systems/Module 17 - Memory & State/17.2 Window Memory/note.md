## 17.2 WindowMemory.py
- **Fungsi Utama**: Menyimpan pesan percakapan terbaru hingga batas jumlah giliran dan menyiapkannya untuk API LLM.
- **Alur Kerja**:
  - Menambahkan pesan user dan assistant ke memori.
  - Menghapus pesan tertua saat jumlah pesan melewati batas.
  - Menyediakan pesan dengan system prompt, estimasi token, dan operasi clear.
