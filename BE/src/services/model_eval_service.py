from __future__ import annotations

import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

FIGURE_SPECS: tuple[tuple[str, str, str], ...] = (
    ("label_distribution", "label_distribution.png", "Phân bố nhãn (dataset training)"),
)

ALLOWED_FILENAMES = {spec[1] for spec in FIGURE_SPECS}


def _project_root() -> Path:
    return Path(__file__).resolve().parents[3]


def figures_dir() -> Path:
    return _project_root() / "docs" / "figures"


def default_dataset_name() -> str:
    return "data_synthetic_4000.csv"


def _mtime_iso(path: Path) -> str | None:
    if not path.is_file():
        return None
    ts = path.stat().st_mtime
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()


def list_figure_metadata(api_prefix: str = "/api") -> list[dict]:
    fig_dir = figures_dir()
    items: list[dict] = []
    for figure_id, filename, title in FIGURE_SPECS:
        path = fig_dir / filename
        items.append(
            {
                "id": figure_id,
                "title": title,
                "filename": filename,
                "url": f"{api_prefix}/model/figures/{filename}",
                "available": path.is_file(),
                "updated_at": _mtime_iso(path),
            }
        )
    return items


def resolve_figure_path(filename: str) -> Path | None:
    if filename not in ALLOWED_FILENAMES:
        return None
    path = figures_dir() / filename
    return path if path.is_file() else None


def regenerate_figures() -> tuple[bool, str]:
    root = _project_root()
    script = root / "docs" / "visualize_model_eval.py"
    if not script.is_file():
        return False, f"Script not found: {script}"

    try:
        completed = subprocess.run(
            [sys.executable, str(script)],
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=300,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return False, "Matplotlib figure generation timed out after 5 minutes."
    except Exception as exc:
        return False, f"Failed to run visualize script: {exc}"

    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "Unknown error").strip()
        return False, detail[:500]

    missing = [name for name in ALLOWED_FILENAMES if not (figures_dir() / name).is_file()]
    if missing:
        return False, f"Figures missing after generation: {', '.join(sorted(missing))}"

    return True, "Matplotlib figures regenerated."
