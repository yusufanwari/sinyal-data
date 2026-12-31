"""Mengumpulkan candle publik Kraken ke file CSV.

Tiap file berisi 288 candle per pair (M5 = 1 hari, M15 = 3 hari, H1 = 12 hari)
dan tidak berubah lagi setelah periodenya selesai, jadi HP cukup mengunduh tiap
file satu kali. index.json mendaftar file yang sudah selesai.
"""
import csv
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.abspath(__file__))
FRAMES = {"M5": 5, "M15": 15, "H1": 60}
ROWS = 288
# nama di MT5 -> nama di Kraken; harus sama dengan Pairs.java di sinyal-apk
PAIRS = {
    "XAUUSD": "PAXGUSD", "BTCUSD": "XBTUSD", "ETHUSD": "ETHUSD", "SOLUSD": "SOLUSD",
    "XRPUSD": "XRPUSD", "DOGEUSD": "XDGUSD", "LTCUSD": "LTCUSD", "ADAUSD": "ADAUSD",
    "AVAXUSD": "AVAXUSD", "BNBUSD": "BNBUSD", "DOTUSD": "DOTUSD", "LINKUSD": "LINKUSD",
    "EURUSD": "EURUSD", "GBPUSD": "GBPUSD", "USDCHF": "USDCHF", "USDCAD": "USDCAD",
    "AUDUSD": "AUDUSD",
}


def parse(body, step, now):
    """[(waktu, open, high, low, close, jumlah transaksi)], hanya yang sudah tutup."""
    if body.get("error"):
        raise ValueError(body["error"])
    rows = next(v for k, v in body["result"].items() if k != "last")
    return [(int(r[0]), r[1], r[2], r[3], r[4], int(r[7])) for r in rows if int(r[0]) + step <= now]


def fetch(pair, minutes):
    url = f"https://api.kraken.com/0/public/OHLC?pair={pair}&interval={minutes}"
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "candle-archive"})
            with urllib.request.urlopen(req, timeout=20) as r:
                return parse(json.load(r), minutes * 60, time.time())
        except (OSError, ValueError, StopIteration) as e:
            if attempt == 3:
                raise RuntimeError(f"{pair} {minutes}m: {e}") from e
            time.sleep(5 * (attempt + 1))


def path_of(root, frame, start):
    day = datetime.fromtimestamp(start, timezone.utc).strftime("%Y-%m-%d")
    return os.path.join(root, "data", frame, day + ".csv")


def read(path):
    try:
        with open(path, newline="") as f:
            return {(int(r[0]), r[1]): r[2:] for r in csv.reader(f)}
    except FileNotFoundError:
        return {}


def merge(root, frame, candles):
    """candles: {pair: baris}. Candle lama tidak ditimpa. Mengembalikan jumlah baris baru."""
    span = ROWS * FRAMES[frame] * 60
    files, added = {}, 0
    for pair, rows in candles.items():
        for r in rows:
            start = r[0] // span * span
            if start not in files:
                files[start] = read(path_of(root, frame, start))
            if (r[0], pair) not in files[start]:
                files[start][(r[0], pair)] = [str(x) for x in r[1:]]
                added += 1
    for start, rows in files.items():
        path = path_of(root, frame, start)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".tmp", "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            for (t, pair), v in sorted(rows.items()):
                w.writerow([t, pair, *v])
        os.replace(path + ".tmp", path)
    return added


def gold(root, rows):
    """Riwayat emas M5 per bulan di emas/YYYY-MM.csv. Mengembalikan jumlah baris baru."""
    months, added = {}, 0
    for r in rows:
        name = datetime.fromtimestamp(r[0], timezone.utc).strftime("%Y-%m")
        path = os.path.join(root, "emas", name + ".csv")
        if path not in months:
            months[path] = read(path)
        if (r[0], "XAUUSD") not in months[path]:
            months[path][(r[0], "XAUUSD")] = [str(x) for x in r[1:]]
            added += 1
    os.makedirs(os.path.join(root, "emas"), exist_ok=True)
    for path, have in months.items():
        with open(path + ".tmp", "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            for (t, pair), v in sorted(have.items()):
                w.writerow([t, pair, *v])
        os.replace(path + ".tmp", path)
    return added


def index(root, now):
    """File selesai = periodenya lewat dan sudah ada pengambilan sesudahnya."""
    out = {}
    for frame, minutes in FRAMES.items():
        folder = os.path.join(root, "data", frame)
        names = sorted(n[:-4] for n in os.listdir(folder) if n.endswith(".csv")) if os.path.isdir(folder) else []
        span = ROWS * minutes * 60
        out[frame] = [n for n in names if datetime.strptime(n, "%Y-%m-%d").replace(
            tzinfo=timezone.utc).timestamp() + span <= now]
    folder, month = os.path.join(root, "emas"), datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m")
    out["EMAS"] = sorted(n[:-4] for n in os.listdir(folder)
                         if n.endswith(".csv") and n[:-4] < month) if os.path.isdir(folder) else []
    with open(os.path.join(root, "index.json"), "w") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    return out


def main():
    started, failed = time.time(), []
    for frame, minutes in FRAMES.items():
        got = {}
        for name, code in PAIRS.items():
            try:
                got[name] = fetch(code, minutes)
            except RuntimeError as e:
                failed.append(str(e))
                print("GAGAL", e, file=sys.stderr)
            time.sleep(1.2)
        if frame == "M5":
            gold(ROOT, got.get("XAUUSD", []))
        print(frame, "baris baru:", merge(ROOT, frame, got))
    # Kalau ada yang gagal, file jangan diumumkan selesai dulu: percobaan
    # berikutnya masih bisa melengkapinya.
    if not failed:
        index(ROOT, started)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
