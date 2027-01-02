"""The app's name on disk: its settings, its data folder, and the old ones.

The app was called music-tools. A setting is still read under its old name when
the new one is not set, so an `.env` written then keeps working, and
`carry_over` moves the old data folder to the new name once.
`python -m beemo.paths` runs it, for `make beat-this`.
"""

import os
from pathlib import Path

NEW_PREFIX = "BEEMO_"
OLD_PREFIX = "MUSIC_TOOLS_"


def setting(name: str) -> str | None:
    """`name` (`BEEMO_…`) from the environment, else its old `MUSIC_TOOLS_…` name."""
    old = OLD_PREFIX + name.removeprefix(NEW_PREFIX)
    return os.environ.get(name) or os.environ.get(old) or None


def data_dir() -> Path:
    """Where the database, the render cache and beat-this live by default."""
    return Path.home() / ".local" / "share" / "beemo"


def _old_data_dir() -> Path:
    return Path.home() / ".local" / "share" / "music-tools"


def carry_over() -> bool:
    """Move the old data folder to the new name, leaving a link; True if it did.

    Only when the new folder is missing and the old one is a real folder: one
    rename, so nothing in it is copied or changed.
    """
    old, new = _old_data_dir(), data_dir()
    if new.exists() or new.is_symlink() or old.is_symlink() or not old.is_dir():
        return False
    old.rename(new)
    old.symlink_to(new, target_is_directory=True)
    return True


if __name__ == "__main__":  # pragma: no cover - `make beat-this`
    if carry_over():
        print(f"moved {_old_data_dir()} to {data_dir()}")
