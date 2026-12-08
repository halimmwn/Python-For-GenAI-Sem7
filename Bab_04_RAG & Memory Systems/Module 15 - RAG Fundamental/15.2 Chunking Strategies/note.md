## 15.2_Strategy.py
- **Fungsi Utama**: Membagi teks menjadi potongan berukuran karakter tetap dengan overlap dan menyimpan metadata posisi setiap potongan.
- **Alur Kerja**:
  - Membuat data contoh dengan mengulang kalimat.
  - Memproses teks melalui `fixed_char_chunk` dengan ukuran chunk 200 karakter dan overlap 30 karakter.
  - Menampilkan jumlah chunk serta cuplikan teks dari chunk pertama dan terakhir.

## 15.2.2_Strategy2.py
- **Fungsi Utama**: Membagi teks secara rekursif berdasarkan pemisah alami, lalu menambahkan overlap dari chunk sebelumnya.
- **Alur Kerja**:
  - Mencoba pemisah dari paragraf, baris, akhir kalimat, spasi, hingga karakter.
  - Memecah ulang bagian yang masih melebihi ukuran chunk.
  - Menambahkan overlap dan metadata pada setiap chunk, lalu menampilkan cuplikan hasil.

## 15.2.3_Strategy3.py
- **Fungsi Utama**: Mengelompokkan sejumlah kalimat tetap ke dalam chunk dengan overlap antarkelompok.
- **Alur Kerja**:
  - Memisahkan teks berdasarkan tanda akhir kalimat.
  - Mengelompokkan kalimat sesuai jumlah yang ditentukan dan langkah yang mempertahankan overlap.
  - Menyimpan teks serta metadata setiap chunk, lalu menampilkan cuplikannya.
