## 17.5 Cross-Session.py
- **Fungsi Utama**: Menyimpan riwayat pesan, fakta entitas, dan ringkasan sesi ke SQLite agar dapat dipakai kembali.
- **Alur Kerja**:
  - Membuat skema SQLite untuk pesan, entitas, dan ringkasan.
  - Menyimpan dan membaca data berdasarkan `session_id`.
  - Membuka kembali sesi dari database persisten tanpa menghapus database saat program selesai.
