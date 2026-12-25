# Panduan deploy ke Streamlit Community Cloud (terminal VS Code + venv)

Total waktu sekitar 20–25 menit. Semua perintah untuk **PowerShell**, terminal bawaan VS Code
di Windows.

## 0. Yang dibutuhkan

- **Akun GitHub.**
- **Git.** Cek dengan `git --version`. Kalau error, instal dari git-scm.com lalu buka ulang VS Code.
- **Python 3.12.** Cek dengan `py --list`. Kalau 3.12 tidak ada, instal dari python.org
  (centang "Add python.exe to PATH"). Versi 3.12 dipakai karena sama dengan versi di
  Streamlit Cloud, dan PyTorch 2.6 belum mendukung Python 3.14.
- **File model** `best.pt` dari `runs/s2a_m3_seed2/` (±52 MB, sama dengan yang diunggah ke Code Ocean).

## 1. Atur identitas git (sekali saja)

```powershell
git config --global user.name "Suryo Wisodono Prayogo"
git config --global user.email "suryaprayoga733@gmail.com"
```

## 2. Buka folder dan salin model

1. Ekstrak `trashnet-streamlit.zip`.
2. VS Code → **File → Open Folder** → pilih folder `trashnet-streamlit`.
3. Buka terminal: **Ctrl + `**.
4. Salin model (sesuaikan path sumbernya):

```powershell
Copy-Item "D:\PATH\KE\PROJECT\runs\s2a_m3_seed2\best.pt" "models\s2a_m3_seed2.pt"
```

## 3. Buat dan aktifkan venv

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
```

Setelah aktif, awal baris terminal berubah menjadi `(.venv)`. Setiap kali membuka terminal
baru untuk proyek ini, jalankan lagi `.venv\Scripts\Activate.ps1`.

- Kalau muncul "running scripts is disabled on this system", jalankan sekali
  `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, ketik `Y`, lalu aktifkan lagi.
- Supaya VS Code ikut memakai venv ini: **Ctrl + Shift + P** → **Python: Select Interpreter** →
  pilih `.venv`.

Pastikan Python yang aktif adalah milik venv:

```powershell
python --version              # harus Python 3.12.x
python -c "import sys; print(sys.prefix)"   # harus berakhiran \trashnet-streamlit\.venv
```

## 4. Instal paket

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

PyTorch versi CPU (±200 MB) diunduh dari server PyTorch, jadi langkah ini butuh beberapa menit.

## 5. Uji di laptop

```powershell
streamlit run app.py
```

Browser akan terbuka. Di halaman **Klasifikasi foto**, tekan contoh satu per satu dan cocokkan dengan Fig. 11 di artikel:

| Contoh | Hasil yang benar |
|---|---|
| Kardus, Kaca, Logam, Kertas, Plastik | benar, keyakinan ±100% |
| Residu | benar, ±99% |
| Kaca yang sulit (glass253) | **salah**, masuk bak logam (±75%) |
| Logam yang sulit (metal244) | **salah**, masuk bak kaca (±90%) |

Kalau hasilnya berbeda jauh, file model yang disalin bukan `s2a_m3_seed2`.
Tekan **Ctrl + C** di terminal untuk berhenti.

Buka juga halaman **Lini pilah** di menu kiri. Angka awalnya harus "43 salah bak".

## 6. Buat repository kosong di GitHub

github.com → **New repository** → nama `trashnet-streamlit` → **Public** →
jangan centang "Add a README file" → **Create repository**.

## 7. Push dari terminal

Ganti `NAMA_AKUN` dengan username GitHub Anda:

```powershell
git init
git add .
git status
```

Periksa hasil `git status`: harus ada `models/s2a_m3_seed2.pt`, dan **tidak boleh ada** `.venv/`
(folder itu sudah dikecualikan lewat `.gitignore`). Lalu:

```powershell
git commit -m "Streamlit app for TrashNet classification"
git branch -M main
git remote add origin https://github.com/NAMA_AKUN/trashnet-streamlit.git
git push -u origin main
```

- Saat push pertama, muncul jendela login GitHub → pilih **Sign in with your browser**.
- Peringatan "larger than GitHub's recommended maximum file size of 50 MB" boleh diabaikan;
  push tetap berhasil (batas keras GitHub 100 MB).
- Kalau muncul `remote origin already exists`, jalankan
  `git remote set-url origin https://github.com/NAMA_AKUN/trashnet-streamlit.git` lalu push lagi.

## 8. Deploy

1. Buka **share.streamlit.io** → **Continue with GitHub**, izinkan akses.
2. **Create app** → **Deploy a public app from GitHub**.
3. Repository: `NAMA_AKUN/trashnet-streamlit`, Branch: `main`, Main file path: `app.py`.
4. App URL: isi nama yang mudah, misalnya `trashnet-suryo`.
5. **Advanced settings** → Python version **3.12** → Save.
6. **Deploy**. Instalasi PyTorch memakan waktu 3–6 menit pada deploy pertama.
7. Setelah online, ulangi pengecekan tabel di langkah 5.

Streamlit Cloud membuat environment sendiri dari `requirements.txt`; venv di laptop tidak ikut
ter-push dan hanya dipakai untuk uji lokal.

## Kalau versi lama sudah pernah di-push

Ekstrak zip ini ke folder sementara, lalu salin isinya ke folder repo yang lama dan pilih
**Replace**. Jangan hapus folder `.git` dan `models/s2a_m3_seed2.pt` di repo lama.

Beberapa file pindah ke folder `src/`, jadi versi lamanya dihapus dari dalam folder repo:

```powershell
Remove-Item kueri.py, gambar.py, trashnet_models.py, dashboard_komponen.py, halaman\lini_pilah.py -ErrorAction SilentlyContinue
Remove-Item aset\tumpukan, dashboard -Recurse -ErrorAction SilentlyContinue
```

Setelah itu uji lagi (langkah 5), lalu jalankan perintah di langkah 9.

## 9. Kalau ada perubahan kode

```powershell
.venv\Scripts\Activate.ps1
git add .
git commit -m "Update"
git push
```

Streamlit Cloud memperbarui aplikasi secara otomatis setelah push.

## Opsional: tautan Code Ocean di kaki halaman

Isi `CODE_OCEAN_URL` di baris atas `app.py` dengan tautan DOI capsule Anda
(lihat panel metadata capsule di Code Ocean), lalu commit dan push.

## Opsional: supaya aplikasi tidak tidur

Folder `.github/` berisi penjaga yang sama dengan di PantauKemarau. Penjaga ini membuka aplikasi
setiap 6 jam, dan belum bekerja sebelum alamatnya diisi:

1. Repo di GitHub → **Settings** → **Secrets and variables** → **Actions** → tab **Variables**.
2. **New repository variable** → Name `STREAMLIT_URL`, Value alamat aplikasi Anda → **Add variable**.
3. Tab **Actions** → **Jaga Aplikasi Tetap Aktif** → **Run workflow** untuk mencobanya.

## Catatan

- Aplikasi gratis di Streamlit Cloud akan "tidur" kalau lama tidak dibuka. Pengunjung cukup klik
  **Yes, get this app back up** dan menunggu ±1 menit. Buka aplikasinya sendiri sebelum mengirim
  tautan ke dosen.
- Kalau deploy gagal, buka **Manage app** (kanan bawah halaman aplikasi) dan salin log error-nya.
