import os
from typing import Any, List
import openpyxl
import pandas as pd
from app.services.parsers.base import BaseDocumentParser, ParsedChunk, ParsedDocument


class ExcelParser(BaseDocumentParser):
    """Excel parser supporting XLSX (openpyxl) and XLS (xlrd) with sheet names and row-level metadata."""

    def parse_sync(self, file_path: str, **kwargs: Any) -> ParsedDocument:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Excel file not found at: {file_path}")

        filename = os.path.basename(file_path)
        ext = filename.rsplit(".", 1)[-1].lower()

        chunks: List[ParsedChunk] = []
        chunk_idx = 0
        total_rows_all_sheets = 0
        sheet_names: List[str] = []

        if ext == "xlsx":
            # Native openpyxl reader
            wb = openpyxl.load_workbook(file_path, data_only=True, read_only=True)
            sheet_names = wb.sheetnames

            for sheet_name in sheet_names:
                ws = wb[sheet_name]
                rows_iter = ws.iter_rows(values_only=True)

                try:
                    header_row = next(rows_iter)
                except StopIteration:
                    continue

                if not header_row:
                    continue

                headers = [str(cell).strip() if cell is not None else f"Column_{i+1}" for i, cell in enumerate(header_row)]
                headers_str = ", ".join(headers)

                batch_lines = []
                batch_start_row = 1
                row_counter = 0

                for row_idx, row in enumerate(rows_iter, start=2):
                    if all(cell is None for cell in row):
                        continue  # skip completely blank rows

                    row_counter += 1
                    total_rows_all_sheets += 1
                    row_items = [f"{headers[i] if i < len(headers) else f'Col_{i}'}: {cell}" for i, cell in enumerate(row) if cell is not None]
                    batch_lines.append(f"Row {row_idx}: " + " | ".join(row_items))

                    if len(batch_lines) >= 10:
                        chunk_text = f"[Sheet: {sheet_name} | Schema: {headers_str}]\n" + "\n".join(batch_lines)
                        chunks.append(
                            ParsedChunk(
                                content=chunk_text,
                                chunk_index=chunk_idx,
                                section_header=f"Sheet: {sheet_name}",
                                metadata={
                                    "sheet_name": sheet_name,
                                    "start_row": batch_start_row,
                                    "end_row": row_idx,
                                    "columns": headers,
                                },
                            )
                        )
                        chunk_idx += 1
                        batch_lines = []
                        batch_start_row = row_idx + 1

                # Flush remaining lines in sheet
                if batch_lines:
                    chunk_text = f"[Sheet: {sheet_name} | Schema: {headers_str}]\n" + "\n".join(batch_lines)
                    chunks.append(
                        ParsedChunk(
                            content=chunk_text,
                            chunk_index=chunk_idx,
                            section_header=f"Sheet: {sheet_name}",
                            metadata={
                                "sheet_name": sheet_name,
                                "start_row": batch_start_row,
                                "end_row": batch_start_row + len(batch_lines) - 1,
                                "columns": headers,
                            },
                        )
                    )
                    chunk_idx += 1

            wb.close()
        else:
            # Fallback to pandas with xlrd for legacy .xls files
            excel_file = pd.ExcelFile(file_path, engine="xlrd")
            sheet_names = excel_file.sheet_names

            for sheet_name in sheet_names:
                df = excel_file.parse(sheet_name)
                df = df.dropna(how="all").dropna(axis=1, how="all")
                total_rows_all_sheets += len(df)
                if df.empty:
                    continue

                columns = [str(c).strip() for c in df.columns]
                headers_str = ", ".join(columns)

                batch_size = 10
                for start_idx in range(0, len(df), batch_size):
                    batch_df = df.iloc[start_idx : start_idx + batch_size]
                    row_lines = []
                    for row_idx, (_, row) in enumerate(batch_df.iterrows(), start=start_idx + 1):
                        row_items = [f"{col}: {val}" for col, val in row.items() if pd.notna(val)]
                        row_lines.append(f"Row {row_idx}: " + " | ".join(row_items))

                    chunk_text = f"[Sheet: {sheet_name} | Schema: {headers_str}]\n" + "\n".join(row_lines)
                    chunks.append(
                        ParsedChunk(
                            content=chunk_text,
                            chunk_index=chunk_idx,
                            section_header=f"Sheet: {sheet_name}",
                            metadata={
                                "sheet_name": sheet_name,
                                "start_row": start_idx + 1,
                                "end_row": min(start_idx + batch_size, len(df)),
                                "columns": columns,
                            },
                        )
                    )
                    chunk_idx += 1

        return ParsedDocument(
            filename=filename,
            file_type=ext,
            total_chunks=len(chunks),
            total_pages=len(sheet_names),
            metadata={
                "sheet_names": sheet_names,
                "sheet_count": len(sheet_names),
                "total_rows": total_rows_all_sheets,
            },
            chunks=chunks,
        )
