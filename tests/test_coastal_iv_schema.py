import hashlib
import io
import unittest
import zipfile
from research.coastal_thermal.iv_schema import audit, workbook


def zipped(entries):
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w') as z:
        for name, content in entries:
            z.writestr(name, content)
    return b.getvalue()


def fixture(target='worksheets/sheet1.xml'):
    return zipped([
        ('xl/workbook.xml', '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="S" r:id="rId1"/></sheets></workbook>'),
        ('xl/_rels/workbook.xml.rels', '<Relationships><Relationship Id="rId1" Target="'+target+'"/></Relationships>'),
        ('xl/sharedStrings.xml', '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><si><t>Current (A)</t></si></sst>'),
        ('xl/worksheets/sheet1.xml', '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row><c r="A1" t="s"><v>0</v></c><c r="B1" t="inlineStr"><is><t>Voltage (V)</t></is></c></row><row><c r="A2"><v>1e-6</v></c><c r="B2"><f>1+1</f><v>2</v></c></row></sheetData></worksheet>')])


class IVSchemaTests(unittest.TestCase):
    def test_sheet_types_and_formula_boundary(self):
        r = workbook(fixture())['S']
        self.assertEqual(r['leading_rows'][0], [['A1','Current (A)'],['B1','Voltage (V)']])
        self.assertEqual(r['numeric_cells'], 1)
        self.assertEqual(r['formula_cells'], 1)
        self.assertIn('not accepted', r['leading_rows'][1][1][1])

    def test_archive_pin_and_selection(self):
        raw = zipped([('Data/Figure_6.xlsx', fixture()),('ignored.txt','ignore')])
        with self.assertRaises(ValueError):
            audit(raw)
        r = audit(raw, expected_sha=hashlib.sha256(raw).hexdigest())
        self.assertEqual(list(r['workbooks']), ['Data/Figure_6.xlsx'])

    def test_target_and_path(self):
        with self.assertRaises(ValueError):
            workbook(fixture('../outside.xml'))
        raw = zipped([('../unsafe','no')])
        with self.assertRaises(ValueError):
            audit(raw, expected_sha=hashlib.sha256(raw).hexdigest())
