"""
path_utils.py
Utilities to make this project work nicely inside an Obsidian vault.

Design goals:
- Prefer OUTPUT_CONFIG paths from config.py (single source of truth).
- If OUTPUT_CONFIG is missing/empty, auto-detect Obsidian vault root by finding ".obsidian" folder upward.
- Provide sensible defaults matching a common vault structure:
    <vault>/公众号/00灵感池
    <vault>/公众号/10草稿
    <vault>/公众号/20待发布/审稿
    <vault>/公众号/20待发布
    <vault>/公众号/30已发布
- Never hardcode a user's absolute path.
"""

from __future__ import annotations
import os
from pathlib import Path
from typing import Dict, Optional

DEFAULT_RELATIVE = {
    "inspiration_pool": Path("公众号") / "00灵感池",
    "drafts": Path("公众号") / "10草稿",
    "review": Path("公众号") / "20待发布" / "审稿",
    "to_publish": Path("公众号") / "20待发布",
    "published": Path("公众号") / "30已发布",
}

def find_obsidian_vault_root(start: Optional[str] = None) -> Optional[Path]:
    """Walk up from start (or cwd) to find an Obsidian vault root (contains .obsidian)."""
    p = Path(start or os.getcwd()).resolve()
    for candidate in [p, *p.parents]:
        if (candidate / ".obsidian").exists():
            return candidate
    return None

def _ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path

def resolve_output_dirs(output_config: Dict, project_root: Optional[str] = None) -> Dict[str, str]:
    """
    Resolve output directories.

    Priority:
    1) Use OUTPUT_CONFIG[key] if present (create dir if missing).
    2) If not present, but inside an Obsidian vault, use defaults under vault root.
    3) Otherwise fallback to project_root/<key> (or ./<key>) directories.
    """
    project_root_path = Path(project_root).resolve() if project_root else Path(os.getcwd()).resolve()
    vault_root = find_obsidian_vault_root(str(project_root_path))
    resolved: Dict[str, str] = {}

    for key, rel in DEFAULT_RELATIVE.items():
        cfg_val = (output_config or {}).get(key) or (output_config or {}).get(key.replace("_", ""))  # small tolerance
        if cfg_val:
            p = Path(cfg_val).expanduser()
            if not p.is_absolute():
                p = (project_root_path / p).resolve()
            resolved[key] = str(_ensure_dir(p))
            continue

        if vault_root:
            p = (vault_root / rel).resolve()
            resolved[key] = str(_ensure_dir(p))
            continue

        # final fallback: project local directory
        p = (project_root_path / key).resolve()
        resolved[key] = str(_ensure_dir(p))

    return resolved
