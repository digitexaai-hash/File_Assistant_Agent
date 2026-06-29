import os
import csv
from typing import Dict, Any
from pypdf import PdfReader
import docx
import openpyxl

class FileParser:
    """Unified robust file parser supporting PDF, DOCX, TXT, CSV, and Excel formats without binary DLL dependencies."""

    @staticmethod
    def parse_file(file_path: str, filename: str) -> Dict[str, Any]:
        ext = os.path.splitext(filename)[1].lower()
        file_size = os.path.getsize(file_path)

        metadata = {
            "filename": filename,
            "file_type": ext.replace(".", "").upper(),
            "file_size_bytes": file_size,
            "char_count": 0,
            "summary_preview": ""
        }

        try:
            if ext == ".pdf":
                result = FileParser._parse_pdf(file_path)
            elif ext == ".docx":
                result = FileParser._parse_docx(file_path)
            elif ext == ".csv":
                result = FileParser._parse_csv(file_path)
            elif ext in [".xlsx", ".xls"]:
                result = FileParser._parse_excel(file_path)
            elif ext in [".txt", ".md", ".log", ".json"]:
                result = FileParser._parse_txt(file_path)
            else:
                raise ValueError(f"Unsupported file extension: {ext}")

            content_text = result["text"]
            metadata["char_count"] = len(content_text)
            metadata["summary_preview"] = content_text[:300].strip() + ("..." if len(content_text) > 300 else "")
            
            if "structured_info" in result:
                metadata["structured_info"] = result["structured_info"]

            return {
                "success": True,
                "metadata": metadata,
                "content": content_text
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to parse {filename}: {str(e)}",
                "metadata": metadata,
                "content": ""
            }

    @staticmethod
    def _parse_pdf(file_path: str) -> Dict[str, Any]:
        reader = PdfReader(file_path)
        text_parts = []
        for i, page in enumerate(reader.pages):
            page_text = page.extract_text() or ""
            if page_text.strip():
                text_parts.append(f"--- Page {i+1} ---\n{page_text}")
        
        full_text = "\n\n".join(text_parts) if text_parts else "[No extractable text found in PDF]"
        return {
            "text": full_text,
            "structured_info": {"pages": len(reader.pages)}
        }

    @staticmethod
    def _parse_docx(file_path: str) -> Dict[str, Any]:
        doc = docx.Document(file_path)
        text_parts = []
        
        for p in doc.paragraphs:
            if p.text.strip():
                text_parts.append(p.text)
                
        table_count = len(doc.tables)
        if table_count > 0:
            text_parts.append(f"\n--- Extracted Tables ({table_count}) ---")
            for t_idx, table in enumerate(doc.tables):
                text_parts.append(f"Table {t_idx+1}:")
                for row in table.rows:
                    row_data = [cell.text.strip() for cell in row.cells]
                    text_parts.append(" | ".join(row_data))

        full_text = "\n".join(text_parts) if text_parts else "[Document is empty]"
        return {
            "text": full_text,
            "structured_info": {"paragraphs": len(doc.paragraphs), "tables": table_count}
        }

    @staticmethod
    def _parse_txt(file_path: str) -> Dict[str, Any]:
        encodings = ["utf-8", "latin-1", "cp1252"]
        content = None
        for enc in encodings:
            try:
                with open(file_path, "r", encoding=enc) as f:
                    content = f.read()
                break
            except UnicodeDecodeError:
                continue

        if content is None:
            with open(file_path, "rb") as f:
                content = f.read().decode("utf-8", errors="ignore")

        return {"text": content}

    @staticmethod
    def _parse_csv(file_path: str) -> Dict[str, Any]:
        rows = []
        encodings = ["utf-8", "latin-1"]
        for enc in encodings:
            try:
                with open(file_path, "r", encoding=enc) as f:
                    reader = csv.reader(f)
                    for r in reader:
                        if r:
                            rows.append(r)
                break
            except Exception:
                continue

        if not rows:
            return {"text": "[CSV file is empty or unreadable]"}

        header = rows[0]
        data_rows = rows[1:]
        col_count = len(header)
        row_count = len(data_rows)

        text_parts = [
            f"--- CSV Dataset Summary ---",
            f"Total Rows: {row_count}, Columns: {col_count}",
            f"Headers: {', '.join(header)}",
            f"\n--- Sample Data Preview (First 15 Rows) ---"
        ]

        # Format markdown table
        text_parts.append("| " + " | ".join(header) + " |")
        text_parts.append("| " + " | ".join(["---"] * col_count) + " |")
        for row in data_rows[:15]:
            padded_row = row + [""] * (col_count - len(row))
            text_parts.append("| " + " | ".join(padded_row[:col_count]) + " |")

        return {
            "text": "\n".join(text_parts),
            "structured_info": {
                "rows": row_count,
                "columns": col_count,
                "column_names": header
            }
        }

    @staticmethod
    def _parse_excel(file_path: str) -> Dict[str, Any]:
        wb = openpyxl.load_workbook(file_path, data_only=True)
        sheet_names = wb.sheetnames
        text_parts = [f"--- Excel Workbook Summary ---\nSheet Names: {', '.join(sheet_names)}"]
        
        sheet_details = {}
        for sheet_name in sheet_names:
            sheet = wb[sheet_name]
            rows_data = []
            for row in sheet.iter_rows(values_only=True):
                if any(cell is not None for cell in row):
                    str_row = [str(cell) if cell is not None else "" for cell in row]
                    rows_data.append(str_row)

            row_count = len(rows_data)
            col_count = max([len(r) for r in rows_data]) if rows_data else 0
            sheet_details[sheet_name] = {"rows": row_count, "columns": col_count}

            text_parts.append(f"\n--- Sheet: '{sheet_name}' (Rows: {row_count}, Cols: {col_count}) ---")
            if rows_data:
                header = rows_data[0]
                text_parts.append("Headers: " + ", ".join(header))
                text_parts.append("\nSample Preview:")
                text_parts.append("| " + " | ".join(header) + " |")
                text_parts.append("| " + " | ".join(["---"] * len(header)) + " |")
                for r in rows_data[1:11]:
                    padded = r + [""] * (len(header) - len(r))
                    text_parts.append("| " + " | ".join(padded[:len(header)]) + " |")

        return {
            "text": "\n".join(text_parts),
            "structured_info": {"sheets": sheet_names, "sheet_details": sheet_details}
        }
