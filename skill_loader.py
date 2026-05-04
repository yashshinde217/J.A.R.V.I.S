"""
J.A.R.V.I.S. Skill Loader - skill_loader.py
Phase 3: The Library
Dynamically loads, registers, and hot-reloads skill modules from /skills directory.
"""

import os
import sys
import time
import importlib
import importlib.util
import logging
import threading
from pathlib import Path
from typing import Dict, Optional
from base_skill import JarvisSkill

logger = logging.getLogger("JARVIS.SkillLoader")

SKILLS_DIR = Path(__file__).parent / "skills"
POLL_INTERVAL = 3  # seconds between hot-reload checks


class SkillRegistry:
    """
    Central registry for all loaded skill instances.
    Thread-safe reads; loader thread owns writes.
    """

    def __init__(self):
        self._skills: Dict[str, JarvisSkill] = {}
        self._mtimes: Dict[str, float] = {}   # filename → last mtime
        self._lock = threading.RLock()

    # ── Public API ────────────────────────────────────────────────────────────

    def get(self, name: str) -> Optional[JarvisSkill]:
        with self._lock:
            return self._skills.get(name)

    def all(self) -> Dict[str, JarvisSkill]:
        with self._lock:
            return dict(self._skills)

    def names(self) -> list:
        with self._lock:
            return list(self._skills.keys())

    def manifests(self) -> list:
        """Returns list of dicts describing every loaded skill — injected into Brain prompt."""
        with self._lock:
            return [s.to_manifest() for s in self._skills.values()]

    def execute(self, name: str, **kwargs):
        """Runs a skill by name. Raises KeyError if not found."""
        skill = self.get(name)
        if skill is None:
            raise KeyError(f"Skill '{name}' not found. Available: {self.names()}")
        logger.info(f"[SkillLoader] ▶ Executing skill: {name}")
        return skill.execute(**kwargs)

    # ── Internal ──────────────────────────────────────────────────────────────

    def _register(self, skill: JarvisSkill, filepath: str):
        with self._lock:
            self._skills[skill.name] = skill
            logger.info(f"[SkillLoader] ✅ Registered skill: '{skill.name}' ({Path(filepath).name})")

    def _unregister_file(self, filepath: str):
        """Removes all skills that came from a deleted file."""
        filename = Path(filepath).name
        with self._lock:
            to_remove = [
                name for name, skill in self._skills.items()
                if getattr(skill, "_source_file", "") == filename
            ]
            for name in to_remove:
                del self._skills[name]
                logger.warning(f"[SkillLoader] 🗑️ Unregistered skill: '{name}' (file removed)")


# ── Module loading ─────────────────────────────────────────────────────────────

def _load_file(filepath: Path, registry: SkillRegistry):
    """Imports a single .py file and registers any JarvisSkill subclasses inside it."""
    module_name = f"jarvis_skill_{filepath.stem}"
    try:
        # Ensure the parent dir (where base_skill.py lives) is on sys.path
        parent_dir = str(filepath.parent.parent)
        if parent_dir not in sys.path:
            sys.path.insert(0, parent_dir)

        spec = importlib.util.spec_from_file_location(module_name, filepath)
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)

        found = 0
        for attr_name in dir(module):
            obj = getattr(module, attr_name)
            if (
                isinstance(obj, type)
                and issubclass(obj, JarvisSkill)
                and obj is not JarvisSkill
            ):
                instance = obj()
                instance._source_file = filepath.name   # tag for unregister
                registry._register(instance, str(filepath))
                found += 1

        if found == 0:
            logger.warning(f"[SkillLoader] ⚠️ No JarvisSkill subclass found in {filepath.name}")

    except Exception as e:
        import traceback
        logger.error(f"[SkillLoader] ❌ Failed to load {filepath.name}: {e}")
        logger.error(f"[SkillLoader] Traceback: {traceback.format_exc()}")


# ── Initial scan ───────────────────────────────────────────────────────────────

def scan_skills(registry: SkillRegistry):
    """Loads all .py files in /skills that haven't been loaded yet."""
    if not SKILLS_DIR.exists():
        SKILLS_DIR.mkdir(parents=True)
        logger.info(f"[SkillLoader] Created skills directory: {SKILLS_DIR}")
        return

    for filepath in sorted(SKILLS_DIR.glob("*.py")):
        if filepath.name.startswith("_"):
            continue  # skip __init__.py etc.
        mtime = filepath.stat().st_mtime
        if registry._mtimes.get(filepath.name) != mtime:
            registry._mtimes[filepath.name] = mtime
            _load_file(filepath, registry)


# ── Hot-reload watchdog ────────────────────────────────────────────────────────

def _watchdog(registry: SkillRegistry):
    """
    Background thread. Polls /skills every POLL_INTERVAL seconds.
    - New file    → load and register
    - Changed file → reload (unregister old + load new)
    - Deleted file → unregister
    """
    logger.info(f"[SkillLoader] 👁️ Watchdog started (polling every {POLL_INTERVAL}s)")
    known: Dict[str, float] = dict(registry._mtimes)  # filename → mtime snapshot

    while True:
        time.sleep(POLL_INTERVAL)
        try:
            current_files = {
                f.name: f.stat().st_mtime
                for f in SKILLS_DIR.glob("*.py")
                if not f.name.startswith("_")
            }

            # New or modified
            for fname, mtime in current_files.items():
                if known.get(fname) != mtime:
                    filepath = SKILLS_DIR / fname
                    if fname in known:
                        logger.info(f"[SkillLoader] 🔄 Hot-reloading changed skill: {fname}")
                        registry._unregister_file(str(filepath))
                        # Force reimport by removing cached module
                        mod_key = f"jarvis_skill_{filepath.stem}"
                        sys.modules.pop(mod_key, None)
                    else:
                        logger.info(f"[SkillLoader] 🆕 New skill detected: {fname}")
                    registry._mtimes[fname] = mtime
                    known[fname] = mtime
                    _load_file(filepath, registry)

            # Deleted
            for fname in list(known):
                if fname not in current_files:
                    logger.warning(f"[SkillLoader] 🗑️ Skill file removed: {fname}")
                    registry._unregister_file(fname)
                    known.pop(fname, None)
                    registry._mtimes.pop(fname, None)

        except Exception as e:
            logger.error(f"[SkillLoader] Watchdog error: {e}")


# ── Public initialiser ─────────────────────────────────────────────────────────

def init_skill_loader() -> SkillRegistry:
    """
    Call once at server startup.
    Returns the live SkillRegistry — pass it to brain.py and server.py.
    """
    registry = SkillRegistry()
    scan_skills(registry)

    watcher = threading.Thread(target=_watchdog, args=(registry,), daemon=True)
    watcher.start()

    logger.info(f"[SkillLoader] 🧩 Loaded {len(registry.names())} skill(s): {registry.names()}")
    return registry


# ── CLI diagnostic ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    reg = init_skill_loader()
    print(f"\nLoaded skills: {reg.names()}")
    for m in reg.manifests():
        print(f"  • {m['name']}: {m['description']}")
    print("\nWatching for changes — drop a .py file into /skills to test hot-reload (Ctrl+C to stop)")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Stopped.")
