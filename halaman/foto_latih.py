import streamlit as st

from src import tampilan as t
from src.kueri import FOTO_LATIH, KELAS, NAMA, TARGET_LATIH

URUT = [3, 1, 4, 2, 0, 5]


def tampil(pilihan):
    s, md = pilihan["latihan"], pilihan["model"]
    h = t.hasil()
    f = h.rata_f1_kelas(s, md)
    rendah = int(f.argmin())
    if s == "s1":
        judul = ("Residu paling sedikit fotonya, dan paling sulit dikenali" if rendah == 5 else
                 f"{NAMA[rendah]} lebih sulit dikenali daripada residu, padahal fotonya jauh lebih banyak")
    else:
        judul = ("Setelah jumlahnya disamakan, residu masih paling sulit dikenali" if rendah == 5 else
                 f"Setelah jumlahnya disamakan, yang paling sulit dikenali justru {NAMA[rendah].lower()}")
    versi = {"s1": "asli", "s2b": "dcgan"}.get(s, "salinan")
    with st.container(key="kartu_tumpuk"):
        t.kepala(judul, "Setiap petak adalah satu foto latihan, contoh dari putaran 1. Label kuning: F1 rata-rata lima putaran, dari 0 sampai 100. "
                 + {"s1": "", "s2b": "Petak ungu: foto buatan DCGAN."}.get(s, "Petak jingga: salinan."))
        isi = ""
        for c in URUT:
            tambah = TARGET_LATIH - FOTO_LATIH[c]
            ket = f"{FOTO_LATIH[c]} foto" if versi == "asli" or not tambah else f"{FOTO_LATIH[c]} foto + {tambah} {'buatan AI' if versi == 'dcgan' else 'salinan'}"
            isi += (f'<div><span class="tag{" r" if c == rendah else ""}">{t.angka(f[c], 1)}<small>F1</small></span>'
                    f'<img src="app/static/tumpukan/{KELAS[c]}_{versi}.webp" alt="Tumpukan {ket} {NAMA[c].lower()}"><b>{NAMA[c]}</b><p>{ket}</p></div>')
        st.html(f'<div class="tumpuk">{isi}</div>')
    a, b = h.rata_f1_kelas("s1", md), h.rata_f1_kelas("s2a", md)
    naik = b - a
    j = int(naik.argmax())
    t.insight("latih", f"{NAMA[j]} paling terbantu saat jumlah foto disamakan", t.tanda(naik[j], 1), f"poin F1 {NAMA[j].lower()}, foto asli ke + Salinan",
              f"F1 {NAMA[j].lower()} naik dari {t.angka(a[j], 1)} menjadi {t.angka(b[j], 1)} pada model yang dipilih. "
              f"Kertas, yang fotonya tidak ditambah jumlahnya, tetap naik {t.angka(naik[3], 1)} poin." if naik[3] > 0 else
              f"F1 {NAMA[j].lower()} naik dari {t.angka(a[j], 1)} menjadi {t.angka(b[j], 1)} pada model yang dipilih.",
              "yang menolong bukan hanya jumlah yang seimbang, tetapi juga variasi foto yang dilihat model selama latihan.",
              "residu hanya diuji dengan 21 foto, sehingga angkanya mudah bergeser.")
