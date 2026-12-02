import streamlit as st
import numpy as np
import pandas as pd

st.set_page_config(page_title="SPK Metode AHP", layout="wide")

st.title("📊 Sistem Pendukung Keputusan (SPK) - Metode AHP")
st.write("Aplikasi pembobotan kriteria dan perankingan alternatif berbasis web.")

# Tabel Random Index (RI) standar Saaty untuk n = 1 s.d. 10
RI_DICT = {1: 0.00, 2: 0.00, 3: 0.58, 4: 0.90, 5: 1.12, 6: 1.24, 7: 1.32, 8: 1.41, 9: 1.45, 10: 1.49}

def hitung_ahp(matrix):
    n = matrix.shape[0]
    # Normalisasi matriks
    col_sum = np.sum(matrix, axis=0)
    norm_matrix = matrix / col_sum
    # Bobot prioritas (rata-rata baris)
    weights = np.mean(norm_matrix, axis=1)
    
    # Hitung Lambda Max & Consistency Ratio (CR)
    weighted_sum = np.dot(matrix, weights)
    lambda_max = np.mean(weighted_sum / weights)
    ci = (lambda_max - n) / (n - 1) if n > 1 else 0
    ri = RI_DICT.get(n, 1.49)
    cr = ci / ri if ri > 0 else 0
    
    return weights, cr, lambda_max

# --- SIDEBAR: KONFIGURASI ---
st.sidebar.header("1. Pengaturan Data")
kriteria_input = st.sidebar.text_area(
    "Masukkan Kriteria (pisahkan dengan koma)", 
    "Harga, Kualitas, Fitur, Garansi"
)
alternatif_input = st.sidebar.text_area(
    "Masukkan Alternatif (pisahkan dengan koma)", 
    "Produk A, Produk B, Produk C"
)

kriteria = [k.strip() for k in kriteria_input.split(",") if k.strip()]
alternatif = [a.strip() for a in alternatif_input.split(",") if a.strip()]

if len(kriteria) < 2 or len(alternatif) < 2:
    st.warning("Masukkan minimal 2 kriteria dan 2 alternatif di panel sebelah kiri.")
    st.stop()

# --- BAGIAN 1: PERBANDINGAN KRITERIA ---
st.header("2. Perbandingan Berpasangan Antar Kriteria")
st.info("Skala Saaty: 1 = Sama penting, 3 = Sedikit lebih penting, 5 = Lebih penting, 7 = Sangat lebih penting, 9 = Mutlak lebih penting.")

n_k = len(kriteria)
matriks_k = np.ones((n_k, n_k))

cols = st.columns(2)
idx = 0
for i in range(n_k):
    for j in range(i + 1, n_k):
        with cols[idx % 2]:
            pilihan = st.selectbox(
                f"Bandingkan **{kriteria[i]}** vs **{kriteria[j]}**",
                options=[
                    f"{kriteria[i]} lebih penting (9)",
                    f"{kriteria[i]} lebih penting (7)",
                    f"{kriteria[i]} lebih penting (5)",
                    f"{kriteria[i]} lebih penting (3)",
                    "Sama penting (1)",
                    f"{kriteria[j]} lebih penting (3)",
                    f"{kriteria[j]} lebih penting (5)",
                    f"{kriteria[j]} lebih penting (7)",
                    f"{kriteria[j]} lebih penting (9)",
                ],
                index=4,
                key=f"k_{i}_{j}"
            )
            nilai = int(pilihan.split("(")[1].replace(")", ""))
            if pilihan.startswith(kriteria[i]):
                matriks_k[i, j] = nilai
                matriks_k[j, i] = 1 / nilai
            elif pilihan.startswith(kriteria[j]):
                matriks_k[i, j] = 1 / nilai
                matriks_k[j, i] = nilai
        idx += 1

bobot_k, cr_k, lmax_k = hitung_ahp(matriks_k)

st.subheader("Hasil Bobot & Konsistensi Kriteria")
df_k = pd.DataFrame({"Kriteria": kriteria, "Bobot Prioritas": bobot_k})
st.dataframe(df_k.style.format({"Bobot Prioritas": "{:.4f}"}), use_container_width=True)

if cr_k <= 0.1:
    st.success(f"Matriks KONSISTEN (CR = {cr_k:.4f} ≤ 0.10)")
else:
    st.error(f"Matriks TIDAK KONSISTEN (CR = {cr_k:.4f} > 0.10). Silakan sesuaikan ulang perbandingan.")

# --- BAGIAN 2: PENILAIAN ALTERNATIF ---
st.header("3. Penilaian Alternatif pada Setiap Kriteria")
st.write("Masukkan skor penilaian masing-masing alternatif (misal skala 1 - 100):")

skor_alt = np.zeros((len(alternatif), n_k))
for j, k_nama in enumerate(kriteria):
    st.markdown(f"**Kriteria: {k_nama}**")
    alt_cols = st.columns(len(alternatif))
    for i, a_nama in enumerate(alternatif):
        with alt_cols[i]:
            skor_alt[i, j] = st.number_input(
                f"{a_nama}", min_value=1.0, max_value=100.0, value=75.0, key=f"alt_{i}_{j}"
            )

# Normalisasi skor alternatif per kriteria & hitung skor akhir
norm_skor_alt = skor_alt / np.sum(skor_alt, axis=0)
skor_akhir = np.dot(norm_skor_alt, bobot_k)

# --- BAGIAN 3: HASIL PERANKINGAN ---
st.header("4. Hasil Akhir & Perankingan")
df_hasil = pd.DataFrame({
    "Alternatif": alternatif,
    "Skor Akhir": skor_akhir
}).sort_values(by="Skor Akhir", ascending=False).reset_index(drop=True)
df_hasil["Ranking"] = df_hasil.index + 1

st.dataframe(df_hasil[["Ranking", "Alternatif", "Skor Akhir"]].style.format({"Skor Akhir": "{:.4f}"}), use_container_width=True)
st.bar_chart(df_hasil.set_index("Alternatif")["Skor Akhir"])
