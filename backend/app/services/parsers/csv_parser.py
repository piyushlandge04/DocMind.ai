import os
from typing import Any, List
import pandas as pd
from app.services.parsers.base import BaseDocumentParser, ParsedChunk, ParsedDocument


class CSVParser(BaseDocumentParser):
    """CSV parser extracting schema headers and chunking row-level records."""

    def parse_sync(self, file_path: str, **kwargs: Any) -> ParsedDocument:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"CSV file not found at: {file_path}")

        filename = os.path.basename(file_path)

        # Attempt UTF-8 with fallback to latin1
        try:
            df = pd.read_csv(file_path, encoding="utf-8")
        except UnicodeDecodeError:
            df = pd.read_csv(file_path, encoding="latin1")

        df = df.dropna(how="all").dropna(axis=1, how="all")
        columns = [str(c).strip() for c in df.columns]
        headers_str = ", ".join(columns)

        chunks: List[ParsedChunk] = []
        chunk_idx = 0
        batch_size = 15  # 15 rows per chunk

        for start_idx in range(0, len(df), batch_size):
            batch_df = df.iloc[start_idx : start_idx + batch_size]
            row_lines = []

            for row_idx, (_, row) in enumerate(batch_df.iterrows(), start=start_idx + 1):
                row_items = [f"{col}: {val}" for col, val in row.items() if pd.notna(val)]
                row_lines.append(f"Row {row_idx}: " + " | ".join(row_items))

            chunk_text = f"[CSV Schema: {headers_str}]\n" + "\n".join(row_lines)

            chunks.append(
                ParsedChunk(
                    content=chunk_text,
                    chunk_index=chunk_idx,
                    section_header=f"Rows {start_idx + 1}-{min(start_idx + batch_size, len(df))}",
                    metadata={
                        "start_row": start_idx + 1,
                        "end_row": min(start_idx + batch_size, len(df)),
                        "total_rows": len(df),
                        "columns": columns,
                    },
                )
            )
            chunk_idx += 1

        return ParsedDocument(
            filename=filename,
            file_type="csv",
            total_chunks=len(chunks),
            metadata={
                "total_rows": len(df),
                "columns": columns,
                "column_count": len(columns),
            },
            chunks=chunks,
        )
