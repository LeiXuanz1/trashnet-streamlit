import altair as alt
import streamlit as st

from src import tampilan as t
from src.kueri import NAMA, pasangan, tertukar_kaca


def tampil(pilihan):
    s, md, k = pilihan["latihan"], pilihan["model"], pilihan["putaran"]
    h = t.hasil()
    kiri, kanan = st.columns([5, 6])
    with kiri.container(key="kartu_pasangan", height="stretch"):
        p = pasangan(h.rata_matriks(s, md)).head(6)
        p["Teks"] = [t.angka(v, 1) for v in p["Jumlah"]]
        p["Atas"] = p.index == 0
        t.kepala(f"{p['Pasangan'][0]} paling sering saling tertukar", "Rata-rata foto per putaran dari kelima putaran. Kedua arah dijumlahkan.")
        dasar = alt.Chart(p).encode(y=alt.Y("Pasangan:N", sort=None, title=None, axis=alt.Axis(labelLimit=180)),
                                    x=alt.X("Jumlah:Q", axis=None, scale=alt.Scale(domain=[0, 21])),
                                    tooltip=["Pasangan", alt.Tooltip("Teks:N", title="Rata-rata foto tertukar")])
        st.altair_chart(t.rapi(dasar.mark_bar(size=26, cornerRadiusEnd=3).encode(color=alt.condition("datum.Atas", alt.value(t.MERAH), alt.value(t.ABU)))
                               + dasar.mark_text(align="left", dx=6, fontSize=15, fontWeight="bold", color=t.TINTA).encode(text="Teks:N")),
                        width="stretch", height=330)
    with kanan.container(key="kartu_matriks", height="stretch"):
        t.kepala(f"Semua arah pada putaran {k}", "Baris: jenis sebenarnya. Kolom: bak tempat foto itu jatuh.")
        m = h.matriks(s, md, k)
        sel = [{"Sebenarnya": NAMA[a], "Masuk bak": NAMA[b], "Foto": int(m[a, b]), "Jenis": "benar" if a == b else "salah" if m[a, b] else "nol",
                "Kuat": 1.0 if a == b else min(0.9, 0.15 + m[a, b] * 0.055)} for a in range(6) for b in range(6)]
        dasar = alt.Chart(alt.Data(values=sel)).encode(
            x=alt.X("Masuk bak:N", sort=NAMA, title=None, axis=alt.Axis(orient="top", labelAngle=0, labelFlush=False, labelFontSize=10 if pilihan["ponsel"] else 14)),
            y=alt.Y("Sebenarnya:N", sort=NAMA, title=None, axis=alt.Axis(labelFlush=False)), tooltip=["Sebenarnya:N", "Masuk bak:N", "Foto:Q"])
        kotak = dasar.mark_rect(stroke="white", strokeWidth=3).encode(
            color=alt.Color("Jenis:N", legend=None, scale=alt.Scale(domain=["benar", "salah", "nol"], range=[t.MESIN, "#E8674A", "#F1F6F4"])),
            opacity=alt.Opacity("Kuat:Q", legend=None, scale=None))
        isi = dasar.mark_text(fontSize=16, fontWeight="bold").encode(text="Foto:Q", color=alt.condition("datum.Jenis == 'benar'", alt.value("white"), alt.value(t.TINTA)))
        st.altair_chart(t.rapi(kotak + isi), width="stretch", height=330)
    m = h.total_matriks()
    kaca = tertukar_kaca(m)
    t.insight("kaca", "Kaca adalah biang tertukar di semua cara latihan", f"{t.angka(100 * kaca / h.salah.sum())}%",
              f"dari {t.angka(h.salah.sum())} kesalahan di 60 model",
              f"Kaca yang tertukar dengan logam atau plastik terjadi {t.angka(kaca)} kali. Arah terbanyak: kaca masuk bak logam, {m[1, 2]} kali.",
              "kaca, logam, dan plastik bening sama-sama memantulkan cahaya, jadi foto berwarna saja sering tidak cukup membedakannya.",
              "sebab pantulan adalah dugaan dari melihat foto yang salah, bukan hasil pengujian.")
