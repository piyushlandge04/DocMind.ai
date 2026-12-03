import logging
import os
from typing import Any, Dict, List
import pandas as pd
from app.core.exceptions import AppException

logger = logging.getLogger("rag_chatbot.structured_analysis.schema")


class SchemaInspector:
    """Safely inspects tabular file structure (sheets, columns, dtypes, sample rows)."""

    @classmethod
    def inspect_file(cls, storage_path: str, filename: str) -> Dict[str, Any]:
        """
        Extracts structural schema metadata from Excel or CSV files.
        """
        if not os.path.exists(storage_path):
            raise AppException(f"Tabular file not found at '{storage_path}'.")

        ext = storage_path.lower().split(".")[-1]
        schema_info: Dict[str, Any] = {
            "filename": filename,
            "file_type": ext,
            "sheets": {},
        }

        try:
            if ext in ("xlsx", "xls"):
                excel_engine = "xlrd" if ext == "xls" else "openpyxl"
                excel_file = pd.ExcelFile(storage_path, engine=excel_engine)
                for sheet in excel_file.sheet_names:
                    df = pd.read_excel(excel_file, sheet_name=sheet, nrows=5)
                    schema_info["sheets"][sheet] = {
                        "columns": list(df.columns),
                        "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
                        "sample_rows": df.head(3).to_dict(orient="records"),
                    }
            elif ext == "csv":
                df = pd.read_csv(storage_path, nrows=5)
                schema_info["sheets"]["default"] = {
                    "columns": list(df.columns),
                    "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
                    "sample_rows": df.head(3).to_dict(orient="records"),
                }
            return schema_info

        except Exception as exc:
            logger.error(f"Error inspecting schema for '{filename}': {exc}", exc_info=True)
            raise AppException(f"Failed to inspect tabular schema for '{filename}': {str(exc)}")

    @classmethod
    def format_schema_for_prompt(cls, schemas: List[Dict[str, Any]]) -> str:
        """Formats discovered schemas into readable markdown for LLM query planning."""
        lines = []
        for s in schemas:
            lines.append(f"### File: {s['filename']} ({s['file_type']})")
            for sheet_name, sheet_data in s["sheets"].items():
                col_types = [f"{col} ({dtype})" for col, dtype in sheet_data["dtypes"].items()]
                lines.append(f"- Sheet '{sheet_name}': Columns -> {', '.join(col_types)}")
        return "\n".join(lines)
