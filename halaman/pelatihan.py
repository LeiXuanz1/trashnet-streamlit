import altair as alt
import streamlit as st

from src import tampilan as t
from src.kueri import LATIHAN, MODEL, ROOT, macro_f1, salah_bak


def pilih_dari_titik(kunci):
    titik = st.session_state[kunci].selection.get("titik", [])
    if titik:
        for k in ("latihan", "model", "putaran"):
            st.session_state[k] = titik[0][k]


def grafik(pilihan, ukuran):
    d = t.semua_putaran().copy()
    jumlah = ukuran == "Salah bak"
    d["Nilai"] = d[ukuran]
    d["Teks"] = [t.angka(v, 0 if jumlah else 2) for v in d["Nilai"]]
    d["Kini"] = (d["latihan"] == pilihan["latihan"]) & (d["model"] == pilihan["model"]) & (d["putaran"] == pilihan["putaran"])
    d["Rata"] = [t.angka(v, 1 if jumlah else 2) for v in d.groupby(["latihan", "model"], observed=True)["Nilai"].transform("mean")]
    skala = alt.Scale(domain=[30, 145] if jumlah else [66, 96])
    for kolom, (m, nama) in zip(st.columns(3, gap="medium"), MODEL.items()):
        kolom.markdown(f"**{nama}**")
        titik = alt.selection_point(name="titik", fields=["latihan", "model", "putaran"], on="click", empty=False)
        dasar = alt.Chart(d[d["model"] == m]).encode(y=alt.Y("Latihan:N", sort=list(LATIHAN.values()), title=None))
        garis = dasar.mark_tick(thickness=4, size=30, color=t.TINTA).encode(x=alt.X("mean(Nilai):Q", scale=skala))
        bulat = dasar.mark_circle(size=170, stroke="white", strokeWidth=1.5, cursor="pointer").encode(
            x=alt.X("Nilai:Q", scale=skala, title="foto salah bak, dari 379" if jumlah else f"{ukuran} (%)", axis=alt.Axis(tickCount=4)),
            color=alt.condition("datum.Kini", alt.value(t.MERAH), alt.value(t.MESIN)), opacity=alt.condition("datum.Kini", alt.value(1), alt.value(.7)),
            tooltip=["Model:N", "Latihan:N", "putaran:O", alt.Tooltip("Teks:N", title=ukuran)]).add_params(titik)
        angka = dasar.transform_filter("datum.putaran == 1").mark_text(align="right", dx=-2, fontSize=14, fontWeight="bold", color=t.TINTA).encode(
            x=alt.value("width"), text="Rata:N")
        kolom.altair_chart(t.rapi(garis + bulat + angka), width="stretch", height=250, key=f"titik_{m}",
                           on_select=lambda k=f"titik_{m}": pilih_dari_titik(k), selection_mode="titik")


def tampil(pilihan, halaman_lini):
    h = t.hasil()
    with st.container(key="kartu_titik"):
        t.kepala("Menambah foto latihan membantu, cara menambahnya tidak terbukti berpengaruh",
                 "Satu titik adalah satu putaran. Garis tegak dan angka di kanan adalah rata-ratanya. Tekan titik untuk memilih putaran itu.")
        with st.container(horizontal=True, vertical_alignment="bottom"):
            ukuran = st.segmented_control("Ukuran", ["Salah bak", "Akurasi", "Macro-F1"], default="Salah bak", required=True, key="ukuran")
            st.page_link(halaman_lini, label="Buka titik merah di lini pilah", icon=":material/conveyor_belt:")
        grafik(pilihan, ukuran)
    a, b = h.rata("s2a", salah_bak), h.rata("s2b", salah_bak)
    t.insight("dcgan", "Foto buatan AI tidak lebih baik daripada salinan biasa", t.tanda(b - a, 1), "foto salah bak dibanding salinan, rata-rata 15 pelatihan",
              "Selisih macro-F1 terhadap salinan hanya −0,18, −0,10, dan −0,41 poin di ketiga model, tidak signifikan.",
              "DCGAN butuh 1.000 epoch pelatihan tambahan, tetapi hasilnya setara dengan memvariasikan foto yang sudah ada.",
              "lima putaran per kelompok, jadi selisih kecil memang sulit terdeteksi.")
    kiri, kanan = st.columns([4, 7])
    with kiri.container(key="kartu_dcgan", height="stretch"):
        t.kepala("Foto buatan DCGAN masih kabur", "Contoh keluaran setelah 1.000 epoch.")
        st.image(str(ROOT / "aset" / "contoh_dcgan.webp"), width="stretch", alt="Contoh foto sampah buatan DCGAN")
    with kanan.container(key="kartu_uji", height="stretch"):
        t.kepala("Hanya langkah pertama yang signifikan", "Perubahan macro-F1 (poin), rata-rata lima putaran. Tebal: signifikan setelah koreksi Bonferroni.")
        f = {(s, m): h.rata(s, macro_f1, m) for s in LATIHAN for m in MODEL}
        langkah = [("Ditambah salinan", "s1", "s2a", True), ("Salinan diganti buatan AI", "s2a", "s2b", False), ("Salinan ditambah filter", "s2a", "s3-s2a", False)]
        baris = "| Langkah | " + " | ".join(("ResNet-50", "Enhanced", "Enhanced + ImageNet")) + " |\n|---|---:|---:|---:|\n"
        for nama, a, b, nyata in langkah:
            baris += f"| {nama} | " + " | ".join(("**{}**" if nyata else "{}").format(t.tanda(f[b, m] - f[a, m], 2)) for m in MODEL) + " |\n"
        st.markdown(baris)
        st.markdown("Nilai p terkoreksi untuk langkah pertama: 0,030 (ResNet-50), 0,006 (Enhanced), dan 0,001 (Enhanced + ImageNet). "
                    "Filter CLAHE dan Gaussian kemungkinan tidak menolong karena foto TrashNet sudah diambil dengan cahaya yang cukup.")
