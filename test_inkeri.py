import shutil
import tempfile
import unittest
from pathlib import Path
from inkeri import audit


class Checks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copytree(Path(__file__).parent / 'example', self.root, dirs_exist_ok=True)

    def check(self, table, text):
        (self.root / (table + '.csv')).write_text(text, encoding='utf-8-sig')
        return [i['code'] for i in audit(self.root)['issues']]

    def test_example(self):
        self.assertEqual(audit(self.root)['issues'], [])

    def test_dates(self):
        self.assertIn('death_before_birth', self.check('people',
            'ID,Рождение,Смерть\nX1,01.01.1900,1899-12-31\nX2,~1900,'))
        self.assertEqual(audit(self.root)['unparsed_dates'], 1)

    def test_keys(self):
        self.assertEqual(self.check('events','Ref,v\nA,1\n A,2\n,3\nB'),
                         ['duplicate_key', 'empty_key', 'wrong_column_count'])

    def test_links(self):
        self.assertEqual(self.check('links','row,A,B\n1,X1,X1\n2,XX,'),
                         ['self_link', 'unknown_A', 'unknown_B'])

    def test_header(self):
        with self.assertRaises(ValueError):
            self.check('links','row,A,A')

    def test_mixed(self):
        self.check('links','row,A,B\n1,Example person,X9')
        report = audit(self.root, r'X[0-9]+')
        self.assertEqual(report['non_id_fields'], [{'line': 2, 'side': 'A'}])
        self.assertEqual([i['code'] for i in report['issues']], ['unknown_B'])
