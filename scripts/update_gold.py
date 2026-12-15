"""Fetch and normalize the two public gold quotes for the static Pages site."""
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import Request, urlopen

URL = 'https://www.tala.ir/ajax/price?format=json'
TEHRAN = timezone(timedelta(hours=3, minutes=30))
IDS = {'geram18': 'gold_18k', 'geram24': 'gold_24k'}


def normalize(payload, now):
    quotes = {}
    for key, source in IDS.items():
        row = payload['gold'][source]
        price = row['v'].replace(',', '')  # Source displays tomans per gram.
        if not re.fullmatch(r'[1-9][0-9]{0,13}', price):
            raise ValueError(f'Invalid price for {source}')
        at = datetime.fromtimestamp(row['m'], TEHRAN)
        if not 2000 <= at.year or at > now + timedelta(minutes=5):
            raise ValueError(f'Invalid timestamp for {source}')
        quotes[key] = {'p': str(int(price) * 10), 'at': at.isoformat(timespec='seconds')}
    return {'provider': 'tala', 'fetchedAt': now.isoformat(timespec='seconds'), 'quotes': quotes}


def main(output):
    req = Request(URL, headers={'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'})
    with urlopen(req, timeout=20) as response:
        data = normalize(json.load(response), datetime.now(timezone.utc))
    if output.exists():
        old = json.loads(output.read_text(encoding='utf-8'))
        if any(data['quotes'][key]['at'] < old['quotes'][key]['at'] for key in IDS):
            raise ValueError('Upstream quote is older than the bundled snapshot')
    tmp = output.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
    tmp.replace(output)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
