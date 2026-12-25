from pathlib import Path
import tempfile


def save_preview(text: str) -> Path:
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".txt", delete=False) as file:
        file.write(text)
        path = Path(file.name)
    return path
