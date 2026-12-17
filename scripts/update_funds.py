"""Publish public fund NAV and unadjusted TSETMC close, preserving seed rows."""
import concurrent.futures
import datetime as dt
import json
import sys
import urllib.request
from pathlib import Path

FUNDS = {'ayar': ('11586','34144395039913458'), 'ganj': ('10615','58514988269776425'),
         'tala': ('11509','46700660505281786'), 'kahraba': ('11856','25559236668122210')}

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0','Accept':'application/json','Referer':'https://www.fipiran.com/'}), timeout=14) as response:
        return json.load(response)

def positive(x):
    try:
        x = float(str(x).replace(',', ''))
        return round(x) if 1 <= x <= 10**12 else None
    except (TypeError, ValueError):
        return None

def nav_rows(data):
    if isinstance(data, dict):
        data = data.get('items', data.get('data', []))
    for row in data:
        date = str(row.get('date', ''))[:10]
        try: dt.date.fromisoformat(date)
        except ValueError: continue
        cancel = positive(row.get('cancelNav'))
        if cancel: yield date, {'cancel': cancel, 'stat': positive(row.get('statisticalNav'))}

def pull(item, seed):
    key, (reg, code) = item
    old = seed.get(key, {})
    nav, closes = dict(old.get('nav', {})), dict(old.get('closes', {}))
    updated = []
    try:
        rows = dict(nav_rows(get(f'https://www.fipiran.com/services/chart/getfundchart?regno={reg}&groupId=0&showAll=false')))
        if rows: nav.update(rows); updated.append('NAV')
    except Exception as e: print(key, 'NAV:', e)
    market = old.get('market', {})
    root = 'https://cdn.tsetmc.com/api/ClosingPrice/'
    try:
        rows = get(f'{root}GetClosingPriceDailyList/{code}/150')['closingPriceDaily']
        for r in rows:
            day = dt.datetime.strptime(str(r['dEven']), '%Y%m%d').date().isoformat()
            if p := positive(r['pClosing']): closes[day] = p
        updated.append('close')
    except Exception as e: print(key, 'close:', e)
    try:
        r = get(f'{root}GetClosingPriceInfo/{code}')['closingPriceInfo']
        date = dt.datetime.strptime(str(r['dEven']), '%Y%m%d').date().isoformat()
        if date >= market.get('date','') and positive(r['pClosing']):
            market = {'date':date,'close':positive(r['pClosing']),'last':positive(r.get('pDrCotVal')),'turnover':positive(r.get('qTotCap')) or (int(r['qTotCap']) if isinstance(r.get('qTotCap'),(int,float)) and 0<r['qTotCap']<10**17 else None)}
            closes[date] = market['close']
            updated.append('quote')
    except Exception as e: print(key, 'quote:', e)
    print(key, ', '.join(updated) or 'seed only')
    return key, {'nav': dict(sorted(nav.items())[-160:]), 'closes':dict(sorted(closes.items())[-160:]), 'market':market}

def main():
    file = Path(sys.argv[1])
    seed = json.loads(file.read_text()).get('funds', {}) if file.exists() else {}
    with concurrent.futures.ThreadPoolExecutor() as pool:
        result = dict(pool.map(lambda item: pull(item, seed), FUNDS.items()))
    file.write_text(json.dumps({'funds':result}, separators=(',',':')))

if __name__ == '__main__': main()
