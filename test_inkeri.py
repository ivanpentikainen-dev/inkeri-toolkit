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

    def test_alias(self):
        self.check('people','ID,name,birth\nX1,Ada Kallin,1810-01-01\nX2,Ada Kallinen,1810-01-01')
        result = audit(self.root, aliases={'kallin': 'kallinen'})
        self.assertEqual(result['duplicate_candidates'], [['X1','X2','same_birth']])
        self.assertEqual(result['unique_keys']['people'], 2)

    def test_cycle(self):
        self.check('links','row,A,relationship,B\n1,X1,parent,X2\n2,X2,parent,X1')
        out = self.root / 'out'
        codes = [x[0] for x in audit(self.root, output=out)['family_warnings']]
        self.assertIn('ancestry_cycle', codes)
        self.assertIn('parent_not_older', codes)
        self.assertFalse(out.exists())

    def test_export(self):
        self.check('links','row,A,Отношение,B,Достоверность\n1,X1,мать,X2,документально\n2,X2,отец,X1,возможно')
        out = self.root / 'out'
        self.assertEqual(audit(self.root, output=out)['parent_edges'], 1)
        ged = (out / 'tree.ged').read_text(encoding='utf-8')
        for line in ['1 WIFE @I1@', '1 CHIL @I2@','1 FAMC @F1@','1 FAMS @F1@','2 DATE 4 MAY 1839']:
            self.assertIn(line, ged)
        self.assertIn('"X1" -> "X2"', (out / 'tree.dot').read_text())
        with self.assertRaises(FileExistsError):
            audit(self.root, output=out)

    def test_conflicting_dates(self):
        self.check('people','ID,name,birth\nX1,Ada K,1810-01-01\nX2,Ada K,1830-01-01')
        self.assertFalse(audit(self.root)['duplicate_candidates'])

    def test_many_parents(self):
        self.check('people','ID\nX1\nX2\nX3\nX4')
        self.check('links','row,A,relationship,B\n1,X1,parent,X4\n2,X2,parent,X4\n3,X3,parent,X4')
        self.assertEqual(audit(self.root)['family_warnings'], [['multiple_parents','X4']])

    def test_partial_dates_and_spouse(self):
        import json
        self.check('people','ID,name,birth,death\nX1,A,~1810-02,None\nX2,B,1820?,')
        self.check('links','row,A,relationship,B,confidence\n1,X1,spouse,X2,documented\n2,X2,parent,X1,possible')
        out = self.root / 'out'
        report = audit(self.root, output=out)
        self.assertEqual(report['spouse_edges'], 1)
        self.assertEqual(report['parent_edges'], 0)
        self.assertEqual(report['unparsed_dates'], 2)
        ged = (out / 'tree.ged').read_text(encoding='utf-8')
        for line in ['1 MARR Y', '2 DATE ABT FEB 1810', '3 PHRASE 1820?']:
            self.assertIn(line, ged)
        data = json.loads((out / 'tree.json').read_text(encoding='utf-8'))
        self.assertEqual(data['evidence'][1]['level'], 'possible')
        self.assertEqual(data['people'][0]['death'], '')
        self.assertEqual(data['people'][0]['partners'], ['X2'])

    def test_coparents(self):
        self.check('people','ID\nX1\nX2\nX3')
        self.check('links','row,A,relationship,B\n1,X1,parent,X3\n2,X2,parent,X3')
        out = self.root / 'out'
        audit(self.root, output=out)
        self.assertNotIn('1 MARR', (out / 'tree.ged').read_text())
