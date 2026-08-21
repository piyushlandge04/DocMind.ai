def format_bytes(size: int) -> str:
    """Format byte size into human readable string (KB, MB, GB)."""
    if size <= 0:
        return "0 B"
    units = ["B", "KB", "MB", "GB", "TB"]
    unit_idx = 0
    val = float(size)
    while val >= 1024.0 and unit_idx < len(units) - 1:
        val /= 1024.0
        unit_idx += 1
    return f"{val:.1f} {units[unit_idx]}" if unit_idx > 0 else f"{int(val)} B"


def estimate_tokens(text: str) -> int:
    """Rough token count estimation (~4 characters per token)."""
    if not text:
        return 0
    return max(1, len(text) // 4)
