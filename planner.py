"""A small, deterministic replenishment exercise. No network or ERP access."""
import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path

SCHEMA = {
    'items': 'sku,on_hand,reserved,lead_days,buffer_days,pack,unit_cents',
    'kits': 'kit,component,units',
    'sales': 'order_line,sku,units,restocked',
    'incoming': 'reference,sku,qty,eta_days,confirmed',
}


def rows(folder, name):
    with (Path(folder) / (name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f, strict=True)
        if reader.fieldnames != SCHEMA[name].split(','):
            raise ValueError(f'Bad {name} header')
        for line, row in enumerate(reader, 2):
            if None in row or not all(v and v == v.strip() for v in row.values()):
                raise ValueError(f'Malformed row {line} in {name}')
            yield row


def natural(value, minimum=0):
    if not value.isascii() or not value.isdecimal() or int(value) < minimum:
        raise ValueError(f'Invalid quantity {value!r}')
    return int(value)


def claim(key, seen):
    if key in seen:
        raise ValueError(f'Duplicate key {key}')
    seen.add(key)


def plan(folder, history=30, review=7):
    if type(history) is not int or history < 1 or type(review) is not int or review < 0:
        raise ValueError('History must be positive and review nonnegative')
    items, kits = {}, defaultdict(dict)
    seen = set()
    for r in rows(folder, 'items'):
        sku = r.pop('sku')
        if not sku.isascii() or not sku.replace('-', '').isalnum() or not sku[0].isalnum():
            raise ValueError('Bad item key')
        claim(sku, seen)
        items[sku] = {k: natural(v, int(k == 'pack')) for k, v in r.items()}
    if not items:
        raise ValueError('Empty catalog')
    pairs = set()
    for r in rows(folder, 'kits'):
        key, part = r['kit'], r['component']
        if key in items or part not in items:
            raise ValueError('Ambiguous kit or unknown part')
        claim((key, part), pairs)
        kits[key][part] = natural(r['units'], 1)
    sold, line_ids = Counter(), set()
    for r in rows(folder, 'sales'):
        claim(r['order_line'], line_ids)
        sku = r['sku']
        if sku not in items and sku not in kits:
            raise ValueError('Unknown sales SKU')
        net = natural(r['units'], 1) - natural(r['restocked'])
        if net < 0:
            raise ValueError('More restocked than sold')
        for part, qty in kits.get(sku, {sku: 1}).items():
            sold[part] += net * qty
    shipments, references = defaultdict(list), set()
    for r in rows(folder, 'incoming'):
        claim(r['reference'], references)
        if r['sku'] not in items or r['confirmed'] not in ('yes', 'no'):
            raise ValueError('Unknown receipt or confirmation flag')
        shipments[r['sku']].append((natural(r['eta_days']), natural(r['qty'], 1),
                                     r['confirmed'] == 'yes'))
    result = []
    for sku, item in sorted(items.items()):
        free = item['on_hand'] - item['reserved']
        days = item['lead_days'] + review + item['buffer_days']
        # Integer division keeps rounding deterministic.
        target = (sold[sku] * days + history - 1) // history
        due = sum(q for eta, q, ok in shipments[sku] if ok and eta <= days)
        excluded = sum(q for _, q, _ in shipments[sku]) - due
        pack = item['pack']
        shortage = max(0, target - free - due)
        order = ((shortage + pack - 1) // pack) * pack
        if free < 0:
            status, order = 'CHECK_RESERVATIONS', 0
        elif not sold[sku]:
            status, order = 'NO_HISTORY', 0
        else:
            status = 'BUY' if order else 'COVERED'
        result.append(dict(sku=sku, net_units=sold[sku], days=days, target=target,
                           free=free, due=due, excluded=excluded, suggested=order,
                           cost_cents=order * item['unit_cents'], status=status))
    return result


def export(report):
    import io
    buf = io.StringIO(newline='')
    writer = csv.DictWriter(buf, fieldnames=report[0], lineterminator='\n')
    writer.writeheader()
    writer.writerows(report)
    return buf.getvalue()


if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--folder', type=Path, default=Path(__file__).parent)
    args.add_argument('--history', type=int, default=30)
    args.add_argument('--review', type=int, default=7)
    a = args.parse_args()
    print(export(plan(a.folder, a.history, a.review)), end='')
