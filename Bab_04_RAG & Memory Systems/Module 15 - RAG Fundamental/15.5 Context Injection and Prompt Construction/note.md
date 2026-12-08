## 15.5_ContextInjection.py
- **Fungsi Utama**: Menyusun prompt RAG dari pertanyaan dan chunk hasil retrieval, dengan filter skor relevansi dan batas karakter konteks.
- **Alur Kerja**:
  - Memilih chunk yang memenuhi skor minimum.
  - Menambahkan label sumber dan memasukkan chunk selama konteks tetap dalam batas karakter.
  - Menghasilkan system prompt serta pesan pengguna berisi konteks dan pertanyaan.
