import os
import shutil
import uuid
from pathlib import Path
from typing import Tuple
from fastapi import UploadFile
from app.config.settings import settings
from app.core.exceptions import BadRequestException
from app.utils.string import sanitize_filename


class StorageService:
    """Service responsible for safe file persistence on local filesystem / storage volume."""

    def __init__(self, upload_dir: str = settings.UPLOAD_DIR):
        self.upload_dir = Path(upload_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    async def save_upload_file(self, upload_file: UploadFile) -> Tuple[str, str, int]:
        """
        Safely saves an uploaded file to storage.

        Returns:
            Tuple[unique_filename, absolute_storage_path, file_size_bytes]

        Raises:
            BadRequestException: If file is empty or exceeds max file size.
        """
        raw_name = upload_file.filename or "uploaded_file"
        sanitized_name = sanitize_filename(raw_name)
        file_uuid = uuid.uuid4()
        unique_filename = f"{file_uuid}_{sanitized_name}"
        destination_path = self.upload_dir / unique_filename

        total_bytes = 0
        chunk_size = 1024 * 1024  # 1MB buffer chunks

        try:
            with open(destination_path, "wb") as buffer:
                while True:
                    chunk = await upload_file.read(chunk_size)
                    if not chunk:
                        break
                    total_bytes += len(chunk)
                    if total_bytes > settings.MAX_FILE_SIZE_BYTES:
                        # Clean up partial file before raising exception
                        buffer.close()
                        self.delete_file(str(destination_path))
                        raise BadRequestException(
                            f"File '{raw_name}' exceeds maximum allowed size of {settings.MAX_FILE_SIZE_BYTES // (1024 * 1024)}MB."
                        )
                    buffer.write(chunk)

            if total_bytes == 0:
                self.delete_file(str(destination_path))
                raise BadRequestException(f"Uploaded file '{raw_name}' is empty (0 bytes).")

            return unique_filename, str(destination_path.resolve()), total_bytes

        except Exception:
            # Guarantee no orphaned files on disk upon unexpected errors
            if destination_path.exists():
                self.delete_file(str(destination_path))
            raise

    def delete_file(self, file_path: str) -> bool:
        """Removes a file from storage if it exists."""
        try:
            path = Path(file_path)
            if path.exists() and path.is_file():
                path.unlink()
                return True
        except Exception:
            pass
        return False
