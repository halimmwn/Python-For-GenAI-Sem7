## 15.7_E2ERagPipeline.py
- **Fungsi Utama**: Mengorkestrasi proses RAG dari pemecahan dokumen dan indexing hingga retrieval, penyusunan prompt, dan pembuatan jawaban.
- **Alur Kerja**:
  - Menggunakan chunker dan komponen pipeline yang diberikan, lalu mengirim chunk ke indexer.
  - Mengambil chunk relevan dan opsional melakukan reranking.
  - Menyusun prompt, memanggil model OpenRouter atau xKiro, lalu mengembalikan jawaban dan sumber.
