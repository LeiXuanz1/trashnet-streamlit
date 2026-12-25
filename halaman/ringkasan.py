import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from src import tampilan as t
from src.kueri import NAMA, akurasi, macro_f1, pasangan, recall_residu, salah_bak, tertukar_kaca

ARTI = {"s1": "Model ini hanya dilatih dengan foto asli, yang jumlahnya timpang.",
        "s2a": "Foto latihannya ditambah salinan yang divariasikan sampai 416 per jenis.",
        "s2b": "Kekurangan foto latihannya diisi foto buatan DCGAN sampai 416 per jenis.",
        "s3-s2a": "Foto latihannya ditambah salinan, lalu kontrasnya diperjelas dengan CLAHE dan Gaussian."}


def pasangan_teratas(m):
    p = pasangan(m)
    sama = p[p["Jumlah"] == p["Jumlah"][0]]["Pasangan"].str.lower().tolist()
    return ", juga ".join(sama), int(p["Jumlah"][0])


def tampil(pilihan, halaman_foto):
    s, md, k, sorot = pilihan["latihan"], pilihan["model"], pilihan["putaran"], pilihan["sorot"]
    h = t.hasil()
    m = h.matriks(s, md, k)
    salah = salah_bak(m)
    with st.container(key="sorotan"):
        kiri, kanan = st.columns([4, 7], gap="large", vertical_alignment="center")
        with kiri:
            nama, kali = pasangan_teratas(m)
            if sorot is None:
                ket = f"Dari {h.jumlah} foto uji. Paling sering tertukar: {nama}, {kali} kali. {ARTI[s]}"
                judul = f"{salah} salah bak"
            else:
                b = m[sorot]
                lain = sorted(((int(n), j) for j, n in enumerate(b) if n and j != sorot), key=lambda x: (-x[0], x[1]))
                judul = f"{b.sum() - b[sorot]} {NAMA[sorot].lower()} salah bak"
                ket = (f"Dari {b.sum()} foto {NAMA[sorot].lower()}, {b[sorot]} masuk bak yang benar. "
                       + (f"Sisanya jatuh ke {', '.join(f'{NAMA[j].lower()} ({n})' for n, j in lain)}." if lain else ""))
            st.html(f'<div class="temuan"><h2>{judul}</h2><p>{ket}</p></div>')
            st.page_link(halaman_foto, label="Lihat foto yang salah", icon=":material/arrow_forward:", icon_position="right")
        with kanan.container(key="lini"):
            gambar, y = t.gambar_lini(s, md, k, sorot, pilihan["ponsel"])
            t.ban_berjalan(y, pilihan["bergerak"])
            st.image(gambar, width="stretch", alt=f"Lini pilah: {h.jumlah - salah} foto masuk bak yang benar dan {salah} salah bak")

    awal = h.matriks("s1", md, k)
    ukur = [("akurasi", "Akurasi", akurasi, "%", " poin", "normal", 2, "Bagian dari 379 foto uji yang masuk bak yang benar."),
            ("f1", "Macro-F1", macro_f1, "", " poin", "normal", 2, "Rata-rata F1 keenam jenis, dari 0 sampai 100. Residu dihitung setara dengan kertas."),
            ("kaca", "Kaca tertukar", tertukar_kaca, " foto", "", "inverse", 0, "Kaca yang tertukar dengan logam atau plastik, kedua arah dijumlahkan."),
            ("residu", "Residu benar", recall_residu, "%", " poin", "normal", 1, "Bagian dari 21 foto residu yang masuk bak residu. Satu foto setara 4,8 poin.")]
    for kolom, (kunci, nama, f, satuan, beda, warna, d, bantuan) in zip(st.container(key="empat").columns(4), ukur):
        with kolom:
            selisih = f(m) - f(awal)
            delta = None if s == "s1" else ("sama" if abs(selisih) < 1e-9 else f"{t.tanda(selisih, d)}{beda}")
            t.kartu_angka(kunci, nama, t.angka(f(m), d) + satuan, delta,
                          t.batang_mini(t.deret(md, f.__name__), s, k, d), "off" if delta and delta.startswith("sama") else warna, bantuan)

    kiri, kanan = st.columns([6, 5])
    with kiri.container(key="kartu_jenis", height="stretch"):
        n = m.sum(1)
        e = n - np.diag(m)
        persen = 100 * e / n
        atas = int(persen.argmax())
        t.kepala(f"{NAMA[atas]} paling sering salah bak: {e[atas]} dari {n[atas]} foto",
                 "Bagian foto uji tiap jenis yang masuk bak yang salah, pada pilihan sekarang.")
        d = pd.DataFrame({"Jenis": NAMA, "Persen": persen, "Teks": [f"{t.angka(p, 1)}% ({a} dari {b})" for p, a, b in zip(persen, e, n)],
                          "Pilih": [i == (atas if sorot is None else sorot) for i in range(6)]})
        dasar = alt.Chart(d).encode(y=alt.Y("Jenis:N", sort="-x", title=None),
                                    x=alt.X("Persen:Q", axis=None, scale=alt.Scale(domain=[0, max(30, persen.max()) * 1.45])),
                                    tooltip=["Jenis", alt.Tooltip("Teks:N", title="Salah bak")])
        st.altair_chart(t.rapi(dasar.mark_bar(size=22, cornerRadiusEnd=3).encode(color=alt.condition("datum.Pilih", alt.value(t.MERAH), alt.value(t.ABU)))
                               + dasar.mark_text(align="left", dx=7, fontSize=14, color=t.TINTA).encode(text="Teks:N")), width="stretch", height=270)
    with kanan:
        a, b = h.rata("s1", salah_bak), h.rata("s2a", salah_bak)
        t.insight("salinan", "Menambah salinan foto memangkas kesalahan paling banyak", f"−{t.angka(100 * (1 - b / a))}%",
                  "salah bak, rata-rata 15 pelatihan",
                  f"Rata-rata salah bak turun dari {t.angka(a, 1)} menjadi {t.angka(b, 1)} foto setelah jumlah foto latihan disamakan dengan salinan.",
                  "ketimpangan jumlah foto adalah masalah nyata di TrashNet, dan cara termurah sudah cukup menolong.",
                  "diuji pada foto berlatar polos, bukan di tempat sampah sungguhan.")
