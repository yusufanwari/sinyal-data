"""Menyusun candle M5 emas lama dari semua transaksi PAXGUSD di Kraken.

API candle Kraken hanya menyimpan 720 candle, tapi API transaksinya menyimpan
semuanya. Dijalankan sekali dengan tangan: python3 isi_emas.py 730
"""
import json
import sys
import time
import urllib.request

import kumpulkan

STEP = 300


def candles(trades, prev=None):
    """trades: [(harga, detik)] urut waktu -> {waktu: [o, h, l, c, jumlah]}, seperti candle Kraken."""
    out = {}
    for price, at in trades:
        t = int(at) // STEP * STEP
        c = out.get(t)
        if c is None:
            out[t] = [price, price, price, price, 1]
        else:
            if float(price) > float(c[1]):
                c[1] = price
            if float(price) < float(c[2]):
                c[2] = price
            c[3] = price
            c[4] += 1
    # Tanpa transaksi: candle datar di harga penutupan sebelumnya.
    if out:
        last = None
        for t in range(min(out), max(out) + STEP, STEP):
            if t in out:
                last = out[t][3]
            else:
                out[t] = [last, last, last, last, 0]
    return out


def page(since):
    url = f"https://api.kraken.com/0/public/Trades?pair=PAXGUSD&count=1000&since={since}"
    for attempt in range(8):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "candle-archive"})
            with urllib.request.urlopen(req, timeout=30) as r:
                body = json.load(r)
            if body.get("error"):
                raise ValueError(body["error"])
            rows = next(v for k, v in body["result"].items() if k != "last")
            return [(x[0], x[2]) for x in rows], int(body["result"]["last"])
        except (OSError, ValueError) as e:
            print("ulang", e, file=sys.stderr, flush=True)
            time.sleep(5 * (attempt + 1))
    raise SystemExit("Kraken tidak menjawab")


def main(days):
    end = int(time.time()) // STEP * STEP
    since, trades, done = int((end - days * 86400) * 1e9), [], 0
    start = None
    while True:
        rows, last = page(since)
        trades += [r for r in rows if r[1] < end]
        done += 1
        if done % 50 == 0:
            print(done, time.strftime("%Y-%m-%d", time.gmtime(last / 1e9)), len(trades), flush=True)
        if len(rows) < 1000 or last / 1e9 >= end or last == since:
            break
        since = last
        time.sleep(1.1)
    got = candles(trades)
    first = min(got)        # candle pertama mungkin terpotong
    rows = [(t, *got[t]) for t in sorted(got) if t > first]
    print("candle baru:", kumpulkan.gold(kumpulkan.ROOT, rows))


if __name__ == "__main__":
    main(int(sys.argv[1]))
