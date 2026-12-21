"""Extract human-readable source locations; no invented page numbers for DOCX/XLSX."""
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import re

MAX_BYTES = 10 * 1024 * 1024
MAX_CHUNKS = 500

def extract(name: str, data: bytes) -> list[tuple[str,str]]:
    if len(data) > MAX_BYTES: raise ValueError("File exceeds 10 MB")
    ext = Path(name).suffix.lower()
    if ext in {".docx",".xlsx"}:
        with ZipFile(BytesIO(data)) as archive:
            if sum(x.file_size for x in archive.infolist()) > 50*1024*1024:
                raise ValueError("Decompressed file is too large")
    locations = []
    if ext == ".pdf":
        from pypdf import PdfReader
        reader = PdfReader(BytesIO(data))
        if len(reader.pages)>200: raise ValueError("Maximum 200 PDF pages")
        locations = [(f"Page {i}", p.extract_text() or "") for i,p in enumerate(reader.pages,1)]
    elif ext == ".docx":
        from docx import Document
        doc = Document(BytesIO(data))
        locations = [(f"Paragraph {i}",p.text) for i,p in enumerate(doc.paragraphs,1)]
        for num,table in enumerate(doc.tables,1):
            locations += [(f"Table {num}, row {i}", " | ".join(c.text for c in row.cells)) for i,row in enumerate(table.rows,1)]
    elif ext == ".xlsx":
        from openpyxl import load_workbook
        book = load_workbook(BytesIO(data),read_only=True,data_only=True)
        try:
            for sheet in book:
                if sheet.max_row and sheet.max_row>5000: raise ValueError("Maximum 5,000 rows per sheet")
                for i,row in enumerate(sheet.iter_rows(values_only=True),1):
                    if i>5000: raise ValueError("Maximum 5,000 rows per sheet")
                    text = " | ".join(str(c) if c is not None else "" for c in row)
                    if text.strip(" |"): locations.append((f"{sheet.title}, row {i}",text))
        finally: book.close()
    elif ext in {".txt",".md",".csv"}:
        locations = [(f"Section {i}",p) for i,p in enumerate(re.split(r"\n\s*\n",data.decode("utf-8-sig")),1)]
    else: raise ValueError("Supported formats: PDF, DOCX, XLSX, TXT, MD, CSV")
    result=[]
    for location, text in locations:
        words=text.split()
        for start in range(0,len(words),150):
            part=" ".join(words[start:start+180])
            if part: result.append((location,part))
            if len(result)>MAX_CHUNKS: raise ValueError("Document has too many chunks")
    if not result: raise ValueError("No extractable text; scanned PDFs require OCR")
    return result
