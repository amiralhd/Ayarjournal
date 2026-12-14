"""Publish a short-lived same-origin fallback for public market feeds."""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.request import Request, urlopen

URLS = [
    'https://tradersarena.ir/data/market',
    'https://tradersarena.ir/data/industries-csv',
    'https://api.sarafiyaran.com/api/price/1',
    'https://call2.tgju.org/ajax.json',
] + ['https://cdn.tsetmc.com/api/ClosingPrice/GetClosingPriceInfo/' + code for code in (
    '34144395039913458', '58514988269776425', '46700660505281786', '25559236668122210')]


def fetch(url):
    try:
        request = Request(url, headers={'Accept': 'application/json', 'User-Agent': 'Mozilla/5.0 (Ayar market journal)'})
        with urlopen(request, timeout=15) as response:
            payload = response.read(8_000_001)
            if len(payload) > 8_000_000:
                raise ValueError('response too large')
        data = json.loads(payload)
        field = {'api.sarafiyaran.com': 'result', 'call2.tgju.org': 'current', 'cdn.tsetmc.com': 'closingPriceInfo'}.get(url.split('/')[2])
        if field and not (isinstance(data, dict) and data.get(field)):
            raise ValueError('missing feed data')
        if not isinstance(data, (list, dict)) or not data:
            raise ValueError('invalid feed data')
        return url, data
    except Exception as exc:
        print(f'::warning::{url}: {type(exc).__name__}', file=sys.stderr)
        return url, None


if __name__ == '__main__':
    with ThreadPoolExecutor(max_workers=8) as executor:
        feeds = {url: data for url, data in executor.map(fetch, URLS) if data is not None}
    with open(sys.argv[1], 'w', encoding='utf-8') as out:
        json.dump({'fetchedAt': datetime.now(timezone.utc).isoformat(), 'feeds': feeds}, out, allow_nan=False, separators=(',', ':'))
    print(f'Market fallback: {len(feeds)}/{len(URLS)} feeds')
