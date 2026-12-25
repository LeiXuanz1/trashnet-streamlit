from functools import lru_cache
from io import BytesIO
from math import ceil

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from src.kueri import NAMA, ROOT

ASET = ROOT / "aset"
MESIN, GELAP, KARET, PELAT = (31, 95, 86), (23, 72, 63), (46, 55, 53), (241, 246, 244)
TINTA, KUNING, PUTIH = (23, 48, 44), (255, 210, 63), (255, 255, 255)
WARNA = [(176, 122, 62), (47, 138, 91), (126, 139, 151), (255, 253, 245), (62, 155, 208), (106, 76, 110)]
UBIN = 72


@lru_cache(maxsize=1)
def _ubin():
    s = cv2.cvtColor(cv2.imread(str(ASET / "ubin.webp")), cv2.COLOR_BGR2RGB)
    return [s[r:r + UBIN, c:c + UBIN] for r in range(0, s.shape[0], UBIN) for c in range(0, s.shape[1], UBIN)]


@lru_cache(maxsize=None)
def _huruf(tebal, ukuran):
    return ImageFont.truetype(str(ASET / f"Overpass-{tebal}.ttf"), ukuran)


def _tempel(warna_k, i, warna, x, y, sisi, sudut, pudar):
    kartu = np.empty((sisi, sisi, 3), np.uint8)
    kartu[:] = warna
    b = max(3, sisi // 13)
    kartu[b:-b, b:-b] = cv2.resize(_ubin()[i], (sisi - 2 * b, sisi - 2 * b), interpolation=cv2.INTER_AREA)
    p = int(sisi * 0.16)
    n = sisi + 2 * p
    m = cv2.getRotationMatrix2D((sisi / 2, sisi / 2), sudut, 1)
    m[:, 2] += p
    isi = cv2.warpAffine(kartu, m, (n, n), flags=cv2.INTER_LINEAR)
    topeng = cv2.warpAffine(np.full((sisi, sisi), 255, np.uint8), m, (n, n), flags=cv2.INTER_LINEAR)
    x, y = int(x) - p, int(y) - p
    for geser, bayangan, kuat in ((3, True, 0.28), (0, False, 1.0)):
        q = warna_k[y + geser:y + geser + n, x + geser:x + geser + n]
        t = topeng[:q.shape[0], :q.shape[1]]
        a = (t[..., None] / 255.0) * kuat * (0.16 if pudar else 1.0)
        depan = np.array(TINTA) if bayangan else isi[:q.shape[0], :q.shape[1]]
        q[:] = (q * (1 - a) + depan * a).astype(np.uint8)


def lini_pilah(asli, tebakan, sorot=None, ponsel=False):
    kolom, lebar = (2, 960) if ponsel else (3, 1440)
    kecil, besar = 14, 7
    sela, tepi, ban, corong, plat = 26, 14, 112, 26, 88
    bak = (lebar - 2 * tepi - (kolom - 1) * sela) // kolom
    isi = bak - 36
    u, s = isi / kecil, isi / besar
    benar = [np.flatnonzero((tebakan == j) & (asli == j)) for j in range(6)]
    salah = [np.flatnonzero((tebakan == j) & (asli != j)) for j in range(6)]
    salah = [i[np.argsort(asli[i], kind="stable")] for i in salah]
    isi_bak = [ceil(len(benar[j]) / kecil) * u + ceil(len(salah[j]) / besar) * s + 36 for j in range(6)]
    baris = [range(r, r + kolom) for r in range(0, 6, kolom)]
    tinggi = [int(max(isi_bak[j] for j in b)) for b in baris]
    atas_ban = [ban] + [0] * (len(baris) - 1)
    H = sum(a + 44 + corong + t + plat + 16 for a, t in zip(atas_ban, tinggi))
    warna = np.zeros((H, lebar, 3), np.uint8)
    alfa = np.zeros((H, lebar), np.uint8)
    teks, y0 = [], 0
    for b, tb, a in zip(baris, tinggi, atas_ban):
        y1 = y0 + a
        cv2.rectangle(warna, (0, y1), (lebar, y1 + 22), KARET, -1)
        cv2.rectangle(warna, (0, y1 + 22), (lebar, y1 + 44), MESIN, -1)
        alfa[y1:y1 + 44] = 255
        for x in range(18, lebar, 36):
            cv2.circle(warna, (x, y1 + 11), 7, (110, 122, 116), -1, cv2.LINE_AA)
        atas, dasar = y1 + 44 + corong, y1 + 44 + corong + tb
        for n, j in enumerate(b):
            x = tepi + n * (bak + sela)
            corongan = np.int32([[x + bak * .3, y1 + 44], [x + bak * .7, y1 + 44], [x + bak * .75, atas], [x + bak * .25, atas]])
            sisi = np.int32([[x - 4, atas], [x + 7, dasar], [x + bak - 7, dasar], [x + bak + 4, atas]])
            alas = np.int32([[x + 2, dasar - 4], [x + bak - 2, dasar - 4], [x + bak - 10, dasar + plat], [x + 10, dasar + plat]])
            for kanvas, isian in ((warna, (GELAP, PELAT, MESIN)), (alfa, (255, 255, 255))):
                cv2.fillPoly(kanvas, [corongan], isian[0], cv2.LINE_AA)
                cv2.fillPoly(kanvas, [sisi], isian[1], cv2.LINE_AA)
                cv2.fillPoly(kanvas, [alas], isian[2], cv2.LINE_AA)
                cv2.polylines(kanvas, [sisi], False, isian[2], 11, cv2.LINE_AA)
            xi, yb = x + 18, dasar - 13
            for q, i in enumerate(benar[j]):
                r, c = divmod(q, kecil)
                p1 = (round(xi + c * u) + 1, round(yb - (r + 1) * u) + 1)
                p2 = (round(xi + (c + 1) * u) - 2, round(yb - r * u) - 2)
                w = WARNA[j]
                if sorot is not None and sorot != j:
                    w = tuple(int(v * .16 + d * .84) for v, d in zip(w, PELAT))
                cv2.rectangle(warna, p1, p2, w, -1)
                if j == 3:
                    cv2.rectangle(warna, p1, p2, (185, 182, 166), 1)
            lantai = yb - ceil(len(benar[j]) / kecil) * u - 6
            for q, i in enumerate(salah[j]):
                r, c = divmod(q, besar)
                _tempel(warna, i, WARNA[asli[i]], xi + c * s + 2, lantai - (r + 1) * s + 2, int(s) - 4,
                        (i * 47) % 21 - 10, sorot is not None and asli[i] != sorot)
            teks.append((x + bak / 2, dasar + 8, j))
        y0 = dasar + plat + 16
    hasil = Image.fromarray(np.dstack([warna, alfa]), "RGBA")
    d = ImageDraw.Draw(hasil)
    f1, f2, f3 = _huruf(900, 38), _huruf(400, 28), _huruf(700, 28)
    for xc, y, j in teks:
        d.text((xc, y), NAMA[j], PUTIH, f1, anchor="ma")
        a, b = f"{len(benar[j])} benar, ", f"{len(salah[j])} salah bak"
        la, lb = d.textlength(a, f2), d.textlength(b, f3)
        d.text((xc - (la + lb) / 2, y + 42), a, PUTIH, f2)
        d.text((xc - (la + lb) / 2 + la, y + 42), b, KUNING, f3)
    simpan = BytesIO()
    hasil.save(simpan, "WEBP", quality=80, method=2)
    return simpan.getvalue(), ban / H
