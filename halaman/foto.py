import altair as alt
import streamlit as st

from src import tampilan as t
from src.kueri import LATIHAN, MODEL, ROOT


@st.fragment
def periksa(s, md, k, sorot, ponsel):
    h = t.hasil()
    d = h.salah_bak(s, md, k, sorot)
    if d.empty:
        with st.container(key="kartu_kosong"):
            t.kepala("Semua foto jenis ini masuk bak yang benar", "Ganti jenis, model, atau putaran di bilah samping untuk melihat yang salah.")
        return
    kiri, kanan = st.columns([6, 5])
    with kiri.container(key="kartu_daftar", height="stretch"):
        t.kepala(f"{len(d)} foto salah bak", "Urut dari tebakan yang paling yakin. Tekan satu baris untuk memeriksa fotonya.")
        pilih = st.dataframe(
            d.drop(columns="i"), hide_index=True, on_select="rerun", selection_mode="single-row-required",
            selection_default={"selection": {"rows": [0]}}, height=520, row_height=58, width="stretch", key=f"tabel_{s}_{md}_{k}_{sorot}",
            column_order=["Foto", "Sebenarnya", "Masuk bak", "Keyakinan"] if ponsel else None,
            column_config={"Foto": st.column_config.ImageColumn(width="small"),
                           "Keyakinan": st.column_config.NumberColumn("Yakin", format="%d%%", width="small"),
                           "Salah di": st.column_config.ProgressColumn("Salah di", format="%d model", min_value=0, max_value=60)})
    b = d.iloc[pilih.selection.rows[0]]
    nama = h.foto[b["i"]]
    with kanan.container(key="kartu_periksa", height="stretch"):
        t.kepala(f"Ini {b['Sebenarnya'].lower()}, tetapi masuk bak {b['Masuk bak'].lower()}",
                 f"Model {b['Keyakinan']}% yakin. Dari 60 model yang dilatih, {b['Salah di']} salah menebak foto ini.")
        st.image(str(ROOT / "static" / "foto" / f"{nama}.jpg"), width="stretch", caption=nama)
        r = alt.Chart(h.riwayat(b["i"])).mark_rect(stroke="white", strokeWidth=2).encode(
            x=alt.X("Latihan:N", sort=list(LATIHAN.values()), title=None, scale=alt.Scale(paddingInner=.12),
                    axis=alt.Axis(orient="top", labelAngle=0, labelFlush=False, labelOverlap=False, labelFontSize=10,
                                                                                                    labelExpr="{'Foto asli': 'Asli', '+ Salinan': 'Salinan', '+ Buatan AI': 'AI', '+ Filter': 'Filter'}[datum.label]")),
            xOffset=alt.XOffset("Putaran:O"),
            y=alt.Y("Model:N", sort=list(MODEL.values()), title=None, axis=alt.Axis(labelLimit=200, labelFlush=False, labelOverlap=False)),
            color=alt.Color("Hasil:N", scale=alt.Scale(domain=["Benar", "Salah"], range=["#8FB3A8", t.MERAH]), legend=alt.Legend(orient="bottom", title=None)),
            tooltip=["Model", "Latihan", "Putaran", "Tebakan", "Hasil"])
        st.altair_chart(t.rapi(r), width="stretch", height=235)


def tampil(pilihan):
    periksa(pilihan["latihan"], pilihan["model"], pilihan["putaran"], pilihan["sorot"], pilihan["ponsel"])
    h = t.hasil()
    daftar = h.pengecoh()
    with st.container(key="kartu_pengecoh"):
        t.kepala(f"{len(daftar)} foto ini mengecoh sedikitnya 50 dari 60 model", "Dihitung dari seluruh pelatihan, jadi tidak berubah saat pilihan diganti.")
        st.html('<div class="galeri">' + "".join(
            f'<div><img src="app/static/foto/{f["foto"]}.jpg" width="400" height="300" loading="lazy" alt="{f["asli"]}, {f["foto"]}"><b>{f["salah"]} dari 60 salah</b>'
            f'<p>{f["asli"]}, {f["kali"]} kali ditebak {f["tebakan"].lower()}. {f["foto"]}</p></div>' for f in daftar) + "</div>")
    bagian = 100 * sum(f["salah"] for f in daftar) / h.salah.sum()
    t.insight("pengecoh", f"{len(daftar)} foto menyumbang hampir seperlima kesalahan", f"{t.angka(bagian)}%", f"dari {t.angka(h.salah.sum())} kesalahan di 60 model",
              f"Padahal {len(daftar)} foto itu hanya {t.angka(100 * len(daftar) / h.jumlah, 1)}% dari data uji. Sebaliknya, {(h.salah == 0).sum()} foto selalu ditebak benar oleh semua model.",
              "melatih ulang model saja tidak akan menolong foto-foto ini. plastic40 dan plastic68, misalnya, berlabel plastik tetapi tampak seperti botol kaca tebal.",
              "dugaan salah label itu dari melihat fotonya, belum diperiksa ke pembuat dataset.")
