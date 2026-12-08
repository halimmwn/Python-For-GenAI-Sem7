## 16.6 RAGEvaluationFramework.py
- **Fungsi Utama**: Mengevaluasi faithfulness jawaban, relevansi jawaban, dan recall konteks pada pipeline RAG.
- **Alur Kerja**:
  - Menjalankan pertanyaan uji melalui pipeline dan mengambil jawaban serta konteks yang digunakan.
  - Meminta model OpenRouter memberi skor untuk tiga metrik dan memvalidasi skor dalam rentang 0–1.
  - Mengumpulkan hasil dan mencetak ringkasan metrik.
