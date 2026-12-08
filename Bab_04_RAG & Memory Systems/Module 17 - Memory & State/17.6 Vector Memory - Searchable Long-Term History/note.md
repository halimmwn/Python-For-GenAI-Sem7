## 17.6_VectorMemory.py
- **Fungsi Utama**: Menyimpan pesan percakapan sebagai embedding dan mencari riwayat yang relevan secara semantik.
- **Alur Kerja**:
  - Membuat embedding pesan melalui OpenRouter dan menyimpannya di ChromaDB persisten.
  - Mencari pesan berdasarkan embedding query dengan filter peran opsional.
  - Mengurutkan memori relevan secara kronologis dan menyusunnya menjadi konteks.
