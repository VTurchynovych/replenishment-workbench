import shutil
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from planner import plan, export, SCHEMA

ROOT = Path(__file__).parent


class PlannerTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for key in SCHEMA:
            shutil.copyfile(ROOT / (key + '.csv'), self.root / (key + '.csv'))

    def item(self, sku, **opts):
        return next(r for r in plan(self.root, **opts) if r['sku'] == sku)

    def test_reference(self):
        self.assertEqual(export(plan(self.root)), (ROOT / 'expected.csv').read_text(encoding='utf-8'))

    def test_shared_component(self):
        r = self.item('MOSS')
        self.assertEqual(r['net_units'], 15 + 10 * 2 + 5)
        self.assertEqual((r['target'], r['due'], r['excluded'], r['suggested']), (22, 4, 12, 12))

    def test_longer_review_includes_late_delivery(self):
        r = self.item('MOSS', review=10)
        self.assertEqual((r['days'], r['due'], r['suggested']), (19, 16, 6))

    def test_unconfirmed(self):
        self.assertEqual(self.item('TRAY')['excluded'], 8)
        self.assertEqual(self.item('TRAY')['suggested'], 4)

    def test_holds(self):
        for sku, status in [('FIBRE', 'NO_HISTORY'), ('MIST', 'CHECK_RESERVATIONS')]:
            self.assertEqual((self.item(sku)['suggested'], self.item(sku)['status']), (0, status))

    def test_plan_invariants(self):
        packs = dict(MOSS=6, PUMICE=5, SCOOP=6, TRAY=4)
        for review in range(32):
            for r in plan(self.root, review=review):
                if r['status'] != 'BUY':
                    continue
                total = r['suggested'] + r['free'] + r['due']
                pack = packs[r['sku']]
                self.assertEqual(r['suggested'] % pack, 0)
                self.assertLessEqual(r['target'], total)
                self.assertGreater(r['target'], total - pack)

    def test_bad_rows(self):
        for table, bad in [('sales', 'LINE-A,MOSS,2,0'), ('sales', 'NEW,MOSS,1,2'),
                           ('items', 'KIT,1,0,1,1,0,8'), ('kits', 'BAG,UNKNOWN,2'),
                           ('kits', 'CARE,MOSS,2'), ('sales', 'X,ABC,2,0'),
                           ('incoming', 'IN-A,TRAY,1,1,yes'), ('incoming','X,TRAY,1,0,?')]:
            with self.subTest(bad=bad):
                path = self.root / (table + '.csv')
                before = path.read_text()
                path.write_text(before.rstrip() + '\n' + bad + '\n')
                with self.assertRaises(ValueError):
                    plan(self.root)
                path.write_text(before)

    def test_windows(self):
        with self.assertRaises(ValueError):
            plan(self.root, history=0)
        with self.assertRaises(ValueError):
            plan(self.root, review=-1)


if __name__ == '__main__':
    unittest.main()
