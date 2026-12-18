"""Read this project's local .env, while respecting terminal environment values."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_local_config(path=None):
    from dotenv import load_dotenv
    return load_dotenv(dotenv_path=path or ROOT / '.env',
                       override=False, interpolate=False)
