import os
from typing import Dict, Type
from app.core.exceptions import BadRequestException
from app.services.parsers.base import BaseDocumentParser, ParsedDocument
from app.services.parsers.csv_parser import CSVParser
from app.services.parsers.docx_parser import DOCXParser
from app.services.parsers.excel_parser import ExcelParser
from app.services.parsers.json_parser import JSONParser
from app.services.parsers.markdown_parser import MarkdownParser
from app.services.parsers.pdf_parser import PDFParser
from app.services.parsers.pptx_parser import PPTXParser
from app.services.parsers.txt_parser import TXTParser


class ParserFactory:
    """
    Factory Pattern for dynamically resolving and instantiating
    the appropriate document parser based on file extension or FileType enum.
    """

    _PARSER_REGISTRY: Dict[str, Type[BaseDocumentParser]] = {
        # PDF
        "pdf": PDFParser,
        ".pdf": PDFParser,
        # Word
        "docx": DOCXParser,
        ".docx": DOCXParser,
        # Excel
        "xlsx": ExcelParser,
        ".xlsx": ExcelParser,
        "xls": ExcelParser,
        ".xls": ExcelParser,
        # CSV
        "csv": CSVParser,
        ".csv": CSVParser,
        # JSON
        "json": JSONParser,
        ".json": JSONParser,
        # PowerPoint
        "pptx": PPTXParser,
        ".pptx": PPTXParser,
        # Markdown
        "md": MarkdownParser,
        ".md": MarkdownParser,
        "markdown": MarkdownParser,
        ".markdown": MarkdownParser,
        # Plain text
        "txt": TXTParser,
        ".txt": TXTParser,
    }

    _INSTANCES: Dict[str, BaseDocumentParser] = {}

    @classmethod
    def get_parser(cls, file_type_or_path: str) -> BaseDocumentParser:
        """
        Resolves the parser instance for a given file type or file path.

        Args:
            file_type_or_path: String representation of file extension or full filepath.

        Returns:
            An instance of BaseDocumentParser.

        Raises:
            BadRequestException: If the format is not supported.
        """
        # Extract extension if full path/filename passed
        if "." in file_type_or_path:
            ext = file_type_or_path.rsplit(".", 1)[-1].lower()
        else:
            ext = file_type_or_path.lower().lstrip(".")

        if ext not in cls._PARSER_REGISTRY:
            supported = ", ".join(sorted(set(k for k in cls._PARSER_REGISTRY.keys() if not k.startswith("."))))
            raise BadRequestException(
                f"No parser available for file format '{ext}'. Supported formats: {supported}"
            )

        parser_cls = cls._PARSER_REGISTRY[ext]
        parser_name = parser_cls.__name__

        if parser_name not in cls._INSTANCES:
            cls._INSTANCES[parser_name] = parser_cls()

        return cls._INSTANCES[parser_name]

    @classmethod
    def parse_file_sync(cls, file_path: str, **kwargs) -> ParsedDocument:
        """Convenience method to synchronously parse any supported file path directly."""
        parser = cls.get_parser(file_path)
        return parser.parse_sync(file_path, **kwargs)

    @classmethod
    async def parse_file_async(cls, file_path: str, **kwargs) -> ParsedDocument:
        """Convenience method to asynchronously parse any supported file path in a worker thread."""
        parser = cls.get_parser(file_path)
        return await parser.parse(file_path, **kwargs)
