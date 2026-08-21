import json
import os
from typing import Any, Dict, List, Union
from app.services.parsers.base import BaseDocumentParser, ParsedChunk, ParsedDocument


class JSONParser(BaseDocumentParser):
    """JSON parser that flattens nested structures into searchable text while retaining schema paths."""

    def parse_sync(self, file_path: str, **kwargs: Any) -> ParsedDocument:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"JSON file not found at: {file_path}")

        filename = os.path.basename(file_path)

        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            data = json.load(f)

        chunks: List[ParsedChunk] = []

        if isinstance(data, list):
            # Array of objects: parse item-by-item
            for idx, item in enumerate(data):
                flattened = self._flatten_json(item)
                text_lines = [f"{k}: {v}" for k, v in flattened.items()]
                chunk_text = f"[Record #{idx + 1}]\n" + "\n".join(text_lines)

                chunks.append(
                    ParsedChunk(
                        content=chunk_text,
                        chunk_index=idx,
                        section_header=f"Record #{idx + 1}",
                        metadata={
                            "item_index": idx,
                            "field_count": len(flattened),
                            "keys": list(flattened.keys()),
                        },
                    )
                )
        elif isinstance(data, dict):
            # Single or nested dictionary
            # Check if top-level has distinct sections
            chunk_idx = 0
            for top_key, value in data.items():
                if isinstance(value, (dict, list)):
                    flattened = self._flatten_json(value, prefix=top_key)
                    text_lines = [f"{k}: {v}" for k, v in flattened.items()]
                    chunk_text = f"[Section: {top_key}]\n" + "\n".join(text_lines)
                else:
                    chunk_text = f"{top_key}: {value}"
                    flattened = {top_key: value}

                chunks.append(
                    ParsedChunk(
                        content=chunk_text,
                        chunk_index=chunk_idx,
                        section_header=f"Key: {top_key}",
                        metadata={
                            "top_level_key": top_key,
                            "keys": list(flattened.keys()),
                        },
                    )
                )
                chunk_idx += 1
        else:
            # Primitive JSON
            chunks.append(
                ParsedChunk(
                    content=str(data),
                    chunk_index=0,
                    section_header="Root",
                    metadata={"type": type(data).__name__},
                )
            )

        return ParsedDocument(
            filename=filename,
            file_type="json",
            total_chunks=len(chunks),
            metadata={
                "root_type": type(data).__name__,
                "item_count": len(data) if isinstance(data, (list, dict)) else 1,
            },
            chunks=chunks,
        )

    def _flatten_json(self, y: Any, prefix: str = "") -> Dict[str, Any]:
        """Recursively flattens a nested dict or list into dot-notated key-value pairs."""
        out: Dict[str, Any] = {}

        if isinstance(y, dict):
            for k, v in y.items():
                new_prefix = f"{prefix}.{k}" if prefix else str(k)
                out.update(self._flatten_json(v, prefix=new_prefix))
        elif isinstance(y, list):
            for i, v in enumerate(y):
                new_prefix = f"{prefix}[{i}]"
                out.update(self._flatten_json(v, prefix=new_prefix))
        else:
            out[prefix] = y

        return out
