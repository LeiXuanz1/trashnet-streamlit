from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
KELAS = ["cardboard", "glass", "metal", "paper", "plastic", "trash"]
NAMA = ["Kardus", "Kaca", "Logam", "Kertas", "Plastik", "Residu"]
LATIHAN = {"s1": "Foto asli", "s2a": "+ Salinan", "s2b": "+ Buatan AI", "s3-s2a": "+ Filter"}
MODEL = {"m1": "ResNet-50", "m2": "Enhanced", "m3": "Enhanced + ImageNet"}
PUTARAN = [1, 2, 3, 4, 5]
FOTO_LATIH = [283, 351, 286, 416, 338, 95]
TARGET_LATIH = 416


class Hasil:
    def __init__(self, path=ROOT / "data" / "tebakan.parquet"):
        d = pd.read_parquet(path)
        self.tebakan, self.yakin = {}, {}
        for kunci, g in d.groupby(["latihan", "model", "putaran"], observed=True, sort=False):
            self.tebakan[kunci] = g["tebakan"].to_numpy()
            self.yakin[kunci] = g["yakin"].to_numpy()
        self.foto = g["foto"].astype(str).to_numpy()
        self.asli = g["asli"].to_numpy()
        self.jumlah = len(self.asli)
        self.salah = np.stack([t != self.asli for t in self.tebakan.values()]).sum(0)

    def matriks(self, latihan, model, putaran):
        m = np.zeros((6, 6), int)
        np.add.at(m, (self.asli, self.tebakan[latihan, model, putaran]), 1)
        return m

    def rata_matriks(self, latihan, model):
        return np.mean([self.matriks(latihan, model, k) for k in PUTARAN], axis=0)

    def ringkas(self, latihan, model, putaran):
        m = self.matriks(latihan, model, putaran)
        benar = int(np.trace(m))
        return {"salah": self.jumlah - benar, "akurasi": 100 * benar / self.jumlah, "f1": float(f1_kelas(m).mean())}

    def rata_f1_kelas(self, latihan, model):
        return np.mean([f1_kelas(self.matriks(latihan, model, k)) for k in PUTARAN], axis=0)

    def semua_putaran(self):
        baris = []
        for (s, m, k) in self.tebakan:
            r = self.ringkas(s, m, k)
            baris.append({"latihan": s, "model": m, "putaran": k, "Latihan": LATIHAN[s], "Model": MODEL[m],
                          "Salah bak": r["salah"], "Akurasi": r["akurasi"], "Macro-F1": r["f1"]})
        return pd.DataFrame(baris)

    def salah_bak(self, latihan, model, putaran, sorot=None):
        t, y = self.tebakan[latihan, model, putaran], self.yakin[latihan, model, putaran]
        i = np.flatnonzero(t != self.asli)
        if sorot is not None:
            i = i[self.asli[i] == sorot]
        i = i[np.lexsort((i, -y[i]))]
        return pd.DataFrame({"i": i, "Foto": [f"app/static/foto/{self.foto[j]}.jpg" for j in i],
                             "Sebenarnya": [NAMA[self.asli[j]] for j in i], "Masuk bak": [NAMA[t[j]] for j in i],
                             "Keyakinan": y[i], "Salah di": self.salah[i]})

    def riwayat(self, i):
        return pd.DataFrame([{"Latihan": LATIHAN[s], "Model": MODEL[m], "Putaran": k, "Tebakan": NAMA[t[i]],
                              "Hasil": "Benar" if t[i] == self.asli[i] else "Salah"}
                             for (s, m, k), t in self.tebakan.items()])

    def pengecoh(self, minimal=50):
        baris = []
        for i in np.flatnonzero(self.salah >= minimal):
            c = np.bincount([t[i] for t in self.tebakan.values()], minlength=6)
            c[self.asli[i]] = 0
            baris.append({"foto": self.foto[i], "asli": NAMA[self.asli[i]], "salah": int(self.salah[i]),
                          "tebakan": NAMA[int(c.argmax())], "kali": int(c.max())})
        return sorted(baris, key=lambda b: -b["salah"])

    def rata(self, latihan, nilai, model=None):
        return float(np.mean([nilai(self.matriks(*k)) for k in self.tebakan if k[0] == latihan and model in (None, k[1])]))

    def total_matriks(self):
        return sum(self.matriks(*k) for k in self.tebakan)

    def tabel(self, latihan, model, putaran):
        t, y = self.tebakan[latihan, model, putaran], self.yakin[latihan, model, putaran]
        return pd.DataFrame({"foto": self.foto, "sebenarnya": [NAMA[i] for i in self.asli], "tebakan": [NAMA[i] for i in t],
                             "yakin_persen": y, "benar": t == self.asli, "salah_dari_60_model": self.salah})

    def deret(self, model, nilai):
        return [[nilai(self.matriks(s, model, k)) for k in PUTARAN] for s in LATIHAN]


def salah_bak(m):
    return int(m.sum() - np.trace(m))


def tertukar_kaca(m):
    return int(m[1, 2] + m[2, 1] + m[1, 4] + m[4, 1])


def recall_residu(m):
    return 100 * m[5, 5] / m[5].sum()


def akurasi(m):
    return 100 * np.trace(m) / m.sum()


def macro_f1(m):
    return float(f1_kelas(m).mean())


def f1_kelas(m):
    return 200 * np.diag(m) / (m.sum(0) + m.sum(1))


def pasangan(m):
    u = m + m.T
    p = [{"a": a, "b": b, "Pasangan": f"{NAMA[a]} dan {NAMA[b].lower()}", "Jumlah": float(u[a, b])}
         for a in range(6) for b in range(a + 1, 6)]
    return pd.DataFrame(p).sort_values("Jumlah", ascending=False, kind="stable", ignore_index=True)
