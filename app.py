import io
import streamlit as st
import numpy as np
import pandas as pd

# Konfigurasi Halaman
st.set_page_config(
    page_title="SPK Pemilihan Supplier - Metode AHP",
    page_icon="🏥",
    layout="wide"
)

# Tabel Random Index (RI) Oakridge Laboratory (Tabel 5 di Paper)
RI_DICT = {
    1: 0.00, 2: 0.00, 3: 0.58, 4: 0.90, 5: 1.12,
    6: 1.24, 7: 1.32, 8: 1.41, 9: 1.45, 10: 1.49
}

# Fungsi Perhitungan Inti AHP
def hitung_ahp(matrix):
    n = matrix.shape[0]
    col_sum = np.sum(matrix, axis=0)
    norm_matrix = matrix / col_sum
    weights = np.mean(norm_matrix, axis=1)
    weighted_sum = np.dot(matrix, weights)
    consistency_vector = weighted_sum / weights
    lambda_max = np.mean(consistency_vector)

    if n > 2:
        ci = (lambda_max - n) / (n - 1)
        ri = RI_DICT.get(n, 1.49)
        cr = ci / ri if ri != 0 else 0.0
    else:
        ci, ri, cr = 0.0, 0.0, 0.0

    return norm_matrix, weights, weighted_sum, lambda_max, ci, ri, cr

# Fungsi Membuat File Excel Multi-Sheet
def buat_laporan_excel(df_mat_k, df_norm_k, df_konsistensi, df_final):
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df_final.to_excel(writer, sheet_name="Peringkat Supplier", index=False)
        df_mat_k.to_excel(writer, sheet_name="Matriks Kriteria")
        df_norm_k.to_excel(writer, sheet_name="Bobot Kriteria")
        df_konsistensi.to_excel(writer, sheet_name="Uji Konsistensi", index=False)
    buffer.seek(0)
    return buffer.getvalue()

# Skala Perbandingan Saaty
SAATY_OPTIONS = {
    "1 - Sama penting": 1.0,
    "2 - Mendekati sedikit lebih penting": 2.0,
    "3 - Sedikit lebih penting": 3.0,
    "4 - Mendekati lebih penting": 4.0,
    "5 - Lebih penting": 5.0,
    "6 - Mendekati sangat lebih penting": 6.0,
    "7 - Sangat lebih penting": 7.0,
    "8 - Mendekati mutlak lebih penting": 8.0,
    "9 - Mutlak lebih penting": 9.0,
    "1/2 (0.50) - Kebalikan skala 2": 1/2,
    "1/3 (0.33) - Kebalikan skala 3": 1/3,
    "1/4 (0.25) - Kebalikan skala 4": 1/4,
    "1/5 (0.20) - Kebalikan skala 5": 1/5,
    "1/6 (0.17) - Kebalikan skala 6": 1/6,
    "1/7 (0.14) - Kebalikan skala 7": 1/7,
    "1/8 (0.13) - Kebalikan skala 8": 1/8,
    "1/9 (0.11) - Kebalikan skala 9": 1/9,
}
OPTION_KEYS = list(SAATY_OPTIONS.keys())

# Header Aplikasi
st.title("🏥 Sistem Pendukung Keputusan Pemilihan Supplier Klinik")
st.markdown(
    "Implementasi **Analytical Hierarchy Process (AHP)** berdasarkan studi kasus "
    "*Klinik Medika Insani* (Khoirunnisa & Susanti, 2025)."
)

tab1, tab2 = st.tabs([
    "1️⃣ Pembobotan Kriteria & Uji Konsistensi",
    "2️⃣ Penilaian & Perangkingan Supplier"
])

weights_k = None
df_mat_k = None
df_norm_k = None
df_konsistensi = None

# ==========================================
# TAB 1: PEMBOBOTAN KRITERIA (KOSONG AWAL)
# ==========================================
with tab1:
    st.subheader("Input Perbandingan Berpasangan Antar Kriteria")
    st.write("Silakan pilih tingkat kepentingan relatif untuk setiap pasangan kriteria di bawah ini.")

    kriteria = ["Harga", "Jarak Lokasi", "Waktu Pengiriman", "Kualitas"]
    n_k = len(kriteria)
    matrix_k = np.ones((n_k, n_k))
    semua_kriteria_terisi = True

    cols = st.columns(2)
    pair_idx = 0
    for i in range(n_k):
        for j in range(i + 1, n_k):
            with cols[pair_idx % 2]:
                label = f"**{kriteria[i]}** dibandingkan **{kriteria[j]}**"
                pilihan = st.selectbox(
                    label,
                    OPTION_KEYS,
                    index=None,
                    placeholder="Pilih skala perbandingan...",
                    key=f"k_{i}_{j}"
                )
                if pilihan is None:
                    semua_kriteria_terisi = False
                else:
                    val = SAATY_OPTIONS[pilihan]
                    matrix_k[i, j] = val
                    matrix_k[j, i] = 1.0 / val
            pair_idx += 1

    st.divider()

    if not semua_kriteria_terisi:
        st.info("ℹ️ Lengkapi seluruh **6 perbandingan kriteria** di atas untuk menampilkan matriks normalisasi, bobot prioritas, dan nilai CR.")
    else:
        norm_k, weights_k, wsum_k, lmax_k, ci_k, ri_k, cr_k = hitung_ahp(matrix_k)

        col_res1, col_res2 = st.columns(2)
        with col_res1:
            st.markdown("#### Matriks Perbandingan Desimal")
            df_mat_k = pd.DataFrame(matrix_k, index=kriteria, columns=kriteria)
            st.dataframe(df_mat_k.style.format("{:.2f}"), use_container_width=True)

        with col_res2:
            st.markdown("#### Normalisasi & Vektor Bobot")
            df_norm_k = pd.DataFrame(norm_k, index=kriteria, columns=kriteria)
            df_norm_k["Bobot Prioritas"] = weights_k
            st.dataframe(df_norm_k.style.format("{:.4f}"), use_container_width=True)

        st.markdown("#### Hasil Pengujian Konsistensi (CI & CR)")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Lambda Max (λ max)", f"{lmax_k:.4f}")
        m2.metric("Consistency Index (CI)", f"{ci_k:.4f}")
        m3.metric("Random Index (RI)", f"{ri_k:.2f}")
        m4.metric("Consistency Ratio (CR)", f"{cr_k:.4f}")

        status_konsisten = "KONSISTEN (Valid)" if cr_k <= 0.10 else "TIDAK KONSISTEN (Revisi)"
        df_konsistensi = pd.DataFrame({
            "Parameter": ["Lambda Max", "Consistency Index (CI)", "Random Index (RI)", "Consistency Ratio (CR)", "Status"],
            "Nilai": [round(lmax_k, 4), round(ci_k, 4), round(ri_k, 2), round(cr_k, 4), status_konsisten]
        })

        if cr_k <= 0.10:
            st.success(f"✅ **KONSISTEN** (CR = {cr_k:.4f} ≤ 0.10). Bobot kriteria valid digunakan.")
        else:
            st.error(f"❌ **TIDAK KONSISTEN** (CR = {cr_k:.4f} > 0.10). Silakan sesuaikan ulang perbandingan.")

# ==========================================
# TAB 2: PERANGKINGAN SUPPLIER (KOSONG AWAL)
# ==========================================
with tab2:
    st.subheader("Input Data & Perbandingan Alternatif Supplier")

    if weights_k is None:
        st.warning("⚠️ Selesaikan pengisian perbandingan kriteria pada **Tab 1** terlebih dahulu sebelum menilai supplier.")
    else:
        supplier_input = st.text_input(
            "Daftar Nama Supplier (pisahkan dengan koma)",
            value="",
            placeholder="Contoh: PT Sehat Bersama, PT Medis Mas, PT Seluruh Dunia"
        )
        suppliers = [s.strip() for s in supplier_input.split(",") if s.strip()]
        n_s = len(suppliers)

        if n_s < 2:
            st.info("ℹ️ Masukkan minimal **2 nama supplier** di atas untuk mulai membandingkan alternatif.")
        else:
            alt_weights_per_kriteria = np.zeros((n_s, n_k))
            semua_supplier_terisi = True

            for k_idx, k_name in enumerate(kriteria):
                with st.expander(
                    f"Perbandingan Supplier berdasarkan Kriteria: **{k_name}** (Bobot: {weights_k[k_idx]:.4f})",
                    expanded=True
                ):
                    mat_s = np.ones((n_s, n_s))
                    kriteria_ini_lengkap = True
                    s_cols = st.columns(2)
                    s_pair = 0

                    for i in range(n_s):
                        for j in range(i + 1, n_s):
                            with s_cols[s_pair % 2]:
                                pilihan_s = st.selectbox(
                                    f"**{suppliers[i]}** vs **{suppliers[j]}** ({k_name})",
                                    OPTION_KEYS,
                                    index=None,
                                    placeholder="Pilih skala perbandingan...",
                                    key=f"s_{k_idx}_{i}_{j}"
                                )
                                if pilihan_s is None:
                                    kriteria_ini_lengkap = False
                                    semua_supplier_terisi = False
                                else:
                                    val_s = SAATY_OPTIONS[pilihan_s]
                                    mat_s[i, j] = val_s
                                    mat_s[j, i] = 1.0 / val_s
                            s_pair += 1

                    if kriteria_ini_lengkap:
                        _, w_s, _, _, _, _, cr_s = hitung_ahp(mat_s)
                        alt_weights_per_kriteria[:, k_idx] = w_s

                        df_s_res = pd.DataFrame({
                            "Supplier": suppliers,
                            f"Bobot Lokal ({k_name})": w_s
                        })
                        st.dataframe(
                            df_s_res.style.format({f"Bobot Lokal ({k_name})": "{:.4f}"}),
                            use_container_width=True
                        )
                        if n_s > 2 and cr_s > 0.10:
                            st.warning(f"⚠️ CR untuk kriteria {k_name} adalah {cr_s:.4f} (> 0.10).")
                    else:
                        st.caption("Lengkapi semua perbandingan pada kriteria ini untuk melihat bobot lokal.")

            st.divider()
            st.subheader("🏆 Hasil Akhir Rekomendasi Supplier Terbaik")

            if not semua_supplier_terisi:
                st.info("ℹ️ Lengkapi seluruh perbandingan supplier pada semua kriteria di atas untuk melihat peringkat akhir.")
            else:
                final_scores = np.dot(alt_weights_per_kriteria, weights_k)

                df_final = pd.DataFrame(alt_weights_per_kriteria, columns=kriteria)
                df_final.insert(0, "Nama Supplier", suppliers)
                df_final["Skor Akhir AHP"] = final_scores
                df_final["Peringkat"] = df_final["Skor Akhir AHP"].rank(ascending=False, method="min").astype(int)
                df_final = df_final.sort_values(by="Peringkat").reset_index(drop=True)

                format_dict = {col: "{:.4f}" for col in kriteria + ["Skor Akhir AHP"]}
                                st.dataframe(df_final.style.format(format_dict), use_container_width=True)

                best_supplier = df_final.iloc[0]["Nama Supplier"]
                best_score = df_final.iloc[0]["Skor Akhir AHP"]
                st.success(f"Rekomendasi Supplier Terbaik: **{best_supplier}** dengan skor akhir **{best_score:.4f}**.")

                # Visualisasi Grafik Batang
                st.markdown("#### 📊 Grafik Perbandingan Skor Akhir Supplier")
                chart_data = df_final.set_index("Nama Supplier")[["Skor Akhir AHP"]]
                st.bar_chart(chart_data)

                # Tombol Unduh Laporan
                st.markdown("#### 📥 Unduh Laporan Hasil Keputusan")
                dl_col1, dl_col2 = st.columns(2)

                with dl_col1:
                    csv_data = df_final.to_csv(index=False).encode("utf-8")
                    st.download_button(
                        label="📄 Unduh Tabel Peringkat (CSV)",
                        data=csv_data,
                        file_name="laporan_peringkat_supplier_ahp.csv",
                        mime="text/csv",
                        use_container_width=True
                    )

                with dl_col2:
                    excel_data = buat_laporan_excel(df_mat_k, df_norm_k, df_konsistensi, df_final)
                    st.download_button(
                        label="📊 Unduh Laporan Lengkap (Excel .xlsx)",
                        data=excel_data,
                        file_name="laporan_lengkap_spk_ahp.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True
                    )

