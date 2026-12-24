# Panduan deploy ke Streamlit Community Cloud

Total waktu sekitar 20 menit. Yang dibutuhkan: akun GitHub dan file model
`s2a_m3_seed2.pt` (file yang sama dengan yang diunggah ke Code Ocean, ±54 MB;
aslinya `runs/s2a_m3_seed2/best.pt`).

## 1. Buat repository GitHub

1. Buka github.com → **New repository**.
2. Nama: `trashnet-streamlit`, pilih **Public**, lalu **Create repository**.
3. Klik **uploading an existing file**, lalu seret **isi** folder `trashnet-streamlit`
   (bukan folder induknya): `app.py`, `trashnet_models.py`, `requirements.txt`,
   `README.md`, `PANDUAN_DEPLOY.md`, folder `samples`, `models`, dan `.streamlit`.
4. **Commit changes**.

Pastikan folder `.streamlit` ikut terunggah. Kalau tidak terlihat di Windows Explorer,
aktifkan View → Show → Hidden items.

## 2. Unggah file model lewat GitHub Release

Unggah lewat web GitHub dibatasi 25 MB per file, sedangkan model 54 MB. Karena itu
model diunggah sebagai lampiran Release (batasnya 2 GB).

1. Di halaman repo, klik **Releases** (kolom kanan) → **Create a new release**.
2. **Choose a tag** → ketik `v1.0` → **Create new tag**.
3. Judul: `Model v1.0`.
4. Seret file `s2a_m3_seed2.pt` ke kotak "Attach binaries". Tunggu sampai selesai terunggah.
5. **Publish release**.
6. Di halaman release, klik kanan `s2a_m3_seed2.pt` → **Copy link address**. Bentuknya:
   `https://github.com/NAMA_AKUN/trashnet-streamlit/releases/download/v1.0/s2a_m3_seed2.pt`

## 3. Tempel tautan model ke app.py

1. Buka `app.py` di GitHub → ikon pensil (Edit).
2. Cari baris `MODEL_URL = ""` lalu isi dengan tautan tadi:
   `MODEL_URL = "https://github.com/NAMA_AKUN/trashnet-streamlit/releases/download/v1.0/s2a_m3_seed2.pt"`
3. **Commit changes**.

Kalau Anda memakai git dari terminal, cara ini tidak perlu: salin `s2a_m3_seed2.pt` ke folder
`models/` lalu `git push` (batas git 100 MB).

## 4. Deploy

1. Buka share.streamlit.io → **Continue with GitHub**, izinkan akses.
2. **Create app** → **Deploy a public app from GitHub**.
3. Repository: `NAMA_AKUN/trashnet-streamlit`, Branch: `main`, Main file path: `app.py`.
4. App URL: isi nama yang mudah, misalnya `trashnet-suryo`.
5. **Advanced settings** → Python version **3.12** → Save.
6. **Deploy**. Instalasi PyTorch memakan waktu 3–6 menit pada deploy pertama.

## 5. Cek bahwa model yang terpasang benar

Buka tab **Klasifikasi** → **Contoh data uji**. Hasilnya harus sama dengan Fig. 11 di artikel:

| Contoh | Hasil yang benar |
|---|---|
| cardboard165, glass296, metal31, paper22, plastic366 | benar, keyakinan ±100% |
| trash36 | benar, ±99% |
| glass253 | **salah**, diprediksi logam (±75%) |
| metal244 | **salah**, diprediksi kaca (±90%) |

Kalau hasilnya berbeda jauh, file model yang terunggah bukan `s2a_m3_seed2`.

## Catatan

- Aplikasi gratis di Streamlit Cloud akan "tidur" kalau lama tidak dibuka.
  Pengunjung cukup klik **Yes, get this app back up** dan menunggu ±1 menit.
  Buka aplikasinya sendiri sebelum mengirim tautan ke dosen.
- Kalau deploy gagal, buka **Manage app** (kanan bawah) → salin log error.
