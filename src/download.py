"""
Download XRP (or any) USDT perpetual klines from OKX public API. No key, no account.

  python src/download.py --symbol XRP-USDT-SWAP --bar 1H  --out data/xrp_1h.csv
  python src/download.py --symbol XRP-USDT-SWAP --bar 4H  --out data/xrp_4h.csv
  python src/download.py --symbol XRP-USDT-SWAP --funding --out data/xrp_funding.csv

Klines are paginated backwards with `after`; OKX serves 100 per request.
Funding-rate history is only served for roughly the last 90 days, which is why the
backtest charges funding at a flat 0.01% per 8h (see README).
"""
import argparse, json, os, time, urllib.request

BASE = 'https://www.okx.com'


def get(path, params, tries=5):
    q = '&'.join(f'{k}={v}' for k, v in params.items())
    url = f'{BASE}{path}?{q}'
    for t in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'research-script/1.0'})
            with urllib.request.urlopen(req, timeout=25) as r:
                d = json.loads(r.read().decode())
            if d.get('code') != '0':
                raise RuntimeError(f"code={d.get('code')} msg={d.get('msg')}")
            return d['data']
        except Exception:
            if t == tries - 1:
                raise
            time.sleep(1.5 * (t + 1))


def klines(symbol, bar, out):
    rows, after, pages = {}, None, 0
    while True:
        p = {'instId': symbol, 'bar': bar, 'limit': '100'}
        if after:
            p['after'] = str(after)
        d = get('/api/v5/market/history-candles', p)
        if not d:
            break
        for r in d:
            rows[int(r[0])] = r
        oldest = min(int(r[0]) for r in d)
        if after is not None and oldest >= after:
            break
        after = oldest
        pages += 1
        if pages % 50 == 0:
            print(f'  {pages} pages, {len(rows)} bars', flush=True)
        time.sleep(0.12)
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    with open(out, 'w') as f:
        for k in sorted(rows):
            f.write(','.join(rows[k]) + '\n')
    print(f'{symbol} {bar}: {len(rows)} bars -> {out}')


def funding(symbol, out):
    rows, after = {}, None
    while True:
        p = {'instId': symbol, 'limit': '100'}
        if after:
            p['after'] = str(after)
        d = get('/api/v5/public/funding-rate-history', p)
        if not d:
            break
        for r in d:
            rows[int(r['fundingTime'])] = r
        oldest = min(int(r['fundingTime']) for r in d)
        if after is not None and oldest >= after:
            break
        after = oldest
        time.sleep(0.12)
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    with open(out, 'w') as f:
        f.write('fundingTime,fundingRate,realizedRate\n')
        for k in sorted(rows):
            f.write(f"{rows[k]['fundingTime']},{rows[k]['fundingRate']},{rows[k]['realizedRate']}\n")
    print(f'{symbol} funding: {len(rows)} records -> {out}')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--symbol', default='XRP-USDT-SWAP')
    ap.add_argument('--bar', default='1H')
    ap.add_argument('--funding', action='store_true')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    funding(a.symbol, a.out) if a.funding else klines(a.symbol, a.bar, a.out)
