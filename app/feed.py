"""Přibalí poslední data sběrače do appky, aby fungovala i bez připojení."""
from pathlib import Path
z = Path(__file__).resolve().parent
(z / "www/feed.js").write_text("const FEED=" + (z.parent / "data/app.json").read_text("utf8") + ";", "utf8")
