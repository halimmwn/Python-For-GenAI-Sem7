## 17.4_EntityMemory.py
- **Fungsi Utama**: Mengekstrak entitas dan fakta dari percakapan, lalu menyediakan konteks entitas yang relevan untuk query.
- **Alur Kerja**:
  - Mengirim pesan dan perannya ke model OpenRouter untuk ekstraksi entitas.
  - Memvalidasi hasil dan memperbarui atribut entitas yang sudah tersimpan.
  - Mencari entitas yang disebut dalam query dan menyusun fakta tersimpan sebagai konteks.
