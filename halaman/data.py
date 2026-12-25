import streamlit as st

from src import tampilan as t
from src.kueri import LATIHAN, MODEL

BATASAN = [("Fotonya terlalu rapi", "Setiap foto TrashNet berisi satu benda di atas latar polos. Hasil di tempat sampah sungguhan bisa jauh lebih rendah."),
           ("Residu hanya diuji dengan 21 foto", "Satu tebakan yang berubah menggeser hasil residu 4,8 poin."),
           ("Sembilan foto uji hampir kembar dengan foto latih atau validasi", "Tanpa kesembilan foto itu, rata-rata akurasi setiap kelompok turun 0,2 sampai 0,6 poin. Kesimpulan uji statistiknya tidak berubah."),
           ("Tiga foto punya dua label", "glass115 sama dengan metal91, glass176 dengan plastic152, dan glass389 dengan plastic332. Ketiganya tidak ada di data uji."),
           ("Arti macro-F1", "F1 menggabungkan ketepatan dan kelengkapan tebakan untuk satu jenis. Macro-F1 adalah rata-rata F1 keenam jenis, sehingga residu dihitung setara dengan kertas."),
           ("Arti putaran", "Setiap model dilatih lima kali dengan pembagian data latih yang berbeda (seed 0 sampai 4). Foto ujinya selalu 379 foto yang sama.")]


@st.cache_data(max_entries=60, show_spinner=False)
def csv(latihan, model, putaran):
    return t.hasil().tabel(latihan, model, putaran).to_csv(index=False).encode("utf-8")


def tampil(pilihan):
    s, md, k = pilihan["latihan"], pilihan["model"], pilihan["putaran"]
    h = t.hasil()
    with st.container(key="kartu_batasan"):
        t.kepala("Sebelum mempercayai angkanya")
        for r in range(0, 6, 3):
            for kolom, (judul, isi) in zip(st.columns(3, gap="large"), BATASAN[r:r + 3]):
                kolom.markdown(f"**{judul}**  \n{isi}")
    kiri, kanan = st.columns([6, 5])
    with kiri.container(key="kartu_tebakan", height="stretch"):
        t.kepala("Tebakan untuk 379 foto uji", f"{MODEL[md]}, {LATIHAN[s]}, putaran {k}.")
        st.dataframe(h.tabel(s, md, k), hide_index=True, height=420, width="stretch",
                     column_config={"foto": "Foto", "sebenarnya": "Sebenarnya", "tebakan": "Tebakan", "benar": "Benar",
                                    "yakin_persen": st.column_config.NumberColumn("Yakin", format="%d%%"),
                                    "salah_dari_60_model": "Salah di 60 model"})
        st.download_button("Unduh tebakan ini (CSV)", lambda: csv(s, md, k), f"tebakan_{s}_{md}_putaran{k}.csv", "text/csv", icon=":material/download:", on_click="ignore")
    with kanan.container(key="kartu_semua", height="stretch"):
        t.kepala("Ringkasan 60 pelatihan", "Tekan judul kolom untuk mengurutkan.")
        d = t.semua_putaran()[["Latihan", "Model", "putaran", "Salah bak", "Akurasi", "Macro-F1"]].rename(columns={"putaran": "Putaran"})
        st.dataframe(d.style.format(lambda v: t.angka(v, 2), subset=["Akurasi", "Macro-F1"]), hide_index=True, height=420, width="stretch")
        st.download_button("Unduh ringkasan (CSV)", d.to_csv(index=False).encode("utf-8"), "ringkasan_60_pelatihan.csv", "text/csv", icon=":material/download:", on_click="ignore")
