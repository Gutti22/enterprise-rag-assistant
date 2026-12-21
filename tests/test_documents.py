import unittest
from io import BytesIO
from app.documents import extract,MAX_BYTES

class DocumentTests(unittest.TestCase):
    def test_docx(self):
        from docx import Document
        doc=Document();doc.add_paragraph("Policy example");doc.add_table(rows=1,cols=1).cell(0,0).text="Table data"
        buf=BytesIO();doc.save(buf)
        parts=extract("example.docx",buf.getvalue())
        self.assertIn(("Paragraph 1","Policy example"),parts)
        self.assertIn(("Table 1, row 1","Table data"),parts)
    def test_xlsx(self):
        from openpyxl import Workbook
        book=Workbook();book.active.title="Policies";book.active.append(["Vacation",15])
        buf=BytesIO();book.save(buf)
        self.assertEqual(extract("sample.xlsx",buf.getvalue()),[("Policies, row 1","Vacation | 15")])
    def test_pdf(self):
        from pypdf import PdfWriter
        from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject
        w=PdfWriter();p=w.add_blank_page(300,300)
        font=DictionaryObject({NameObject("/Type"):NameObject("/Font"),NameObject("/Subtype"):NameObject("/Type1"),NameObject("/BaseFont"):NameObject("/Helvetica")})
        p[NameObject("/Resources")]=DictionaryObject({NameObject("/Font"):DictionaryObject({NameObject("/F1"):font})})
        stream=DecodedStreamObject();stream.set_data(b"BT /F1 12 Tf 30 100 Td (Policy example) Tj ET")
        p[NameObject("/Contents")]=w._add_object(stream)
        buf=BytesIO();w.write(buf)
        self.assertEqual(extract("sample.pdf",buf.getvalue()),[("Page 1","Policy example")])
    def test_empty_and_size(self):
        for data in [b"",b"x"*(MAX_BYTES+1)]:
            with self.assertRaises(ValueError): extract("sample.txt",data)
