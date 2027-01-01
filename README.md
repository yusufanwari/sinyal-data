# sinyal-data

Arsip candle publik dari Kraken untuk aplikasi Sinyal. Isinya cuma harga pasar.

- `data/M5`, `data/M15`, `data/H1`: file CSV berisi 288 candle per pair (1, 3 dan 12 hari). Nama file adalah tanggal mulainya, dalam UTC.
- `emas/YYYY-MM.csv`: riwayat panjang emas, candle M5 per bulan. Bulan lama disusun dari semua transaksi PAXG di Kraken dengan `isi_emas.py`.
- Kolom: waktu buka (detik UTC), pair, open, high, low, close, jumlah transaksi.
- `index.json`: daftar file yang periodenya sudah selesai.
- `apk/`: aplikasi Sinyal untuk Android. `versi.json` dibaca aplikasi untuk mengecek versi baru.
- `berita.json`: jam rilis NFP, CPI dan FOMC (waktu New York). Jadwal 2027 dari OMB (NFP, CPI) dan Federal Reserve (FOMC). Diisi tangan: kalau tanggalnya diubah pemerintah AS, file ini harus diubah juga.
- XAUUSD memakai harga token emas PAXG.

GitHub Actions menambah data tiap 12 jam. Untuk menjalankannya sekarang: tab **Actions**, **Kumpulkan candle**, **Run workflow**.

GitHub mematikan jadwal otomatis di repo publik yang 60 hari tanpa aktivitas. Kalau pengumpulan berhenti, nyalakan lagi dari tab Actions.
