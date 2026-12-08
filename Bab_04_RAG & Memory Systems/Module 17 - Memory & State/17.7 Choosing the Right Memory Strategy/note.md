## 17.7 ChoosingRightMemory.py
- **Fungsi Utama**: Merekomendasikan strategi memori berdasarkan panjang sesi, jumlah sesi, kebutuhan pelacakan entitas, dan sensitivitas privasi.
- **Alur Kerja**:
  - Memilih WindowMemory, SummaryMemory, atau VectorMemory berdasarkan jumlah giliran.
  - Menambahkan rekomendasi EntityMemory dan persistensi lintas sesi bila diperlukan.
  - Menampilkan catatan penyimpanan lokal untuk skenario sensitif terhadap privasi.
