## 17.3 SummoryMemory.py
- **Fungsi Utama**: Menyimpan pesan terbaru dan merangkum percakapan lama agar konteks tetap ringkas.
- **Alur Kerja**:
  - Menambahkan pesan user atau assistant ke memori.
  - Saat batas pesan terlampaui, mengirim pesan lama dan ringkasan sebelumnya ke xKiro untuk diringkas.
  - Menyediakan riwayat percakapan dengan ringkasan pada system prompt serta statistik memori.
