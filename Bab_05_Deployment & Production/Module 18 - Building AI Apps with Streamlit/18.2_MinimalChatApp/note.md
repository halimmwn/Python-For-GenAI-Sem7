## 18.2_MinimalChat.py
- **Fungsi Utama**: Menyediakan aplikasi chat Streamlit dengan respons streaming dari model Qwen gratis melalui xKiro.
- **Alur Kerja**:
  - Menginisialisasi klien xKiro dan mengatur riwayat percakapan pada session state.
  - Menyediakan pilihan model Qwen gratis, batas token, system prompt, dan tombol untuk menghapus percakapan.
  - Menampilkan pesan terdahulu dan melakukan streaming respons assistant untuk input baru.
