"""`make serve`: the app over the database in `BEEMO_DB`, or the default one.

`PORT` picks the port and `BROWSER=no` keeps the browser closed. Two variables,
not an argument parser: the app is the front end, and this only starts it.
"""

import os
from collections.abc import Mapping

from beemo import paths
from beemo.db.connection import default_db_path
from beemo.web.app import serve

HOST = "127.0.0.1"


def main(env: Mapping[str, str]) -> None:
    """Start the app as `env` says."""
    port = int(env.get("PORT") or 8567)
    if paths.carry_over():
        print(f"moved the data folder to {paths.data_dir()}", flush=True)
    db_path = default_db_path()
    print(f"serving {db_path} on http://{HOST}:{port}/", flush=True)
    serve(db_path, host=HOST, port=port, open_browser=env.get("BROWSER") != "no")


if __name__ == "__main__":  # pragma: no cover - `make serve`
    main(os.environ)
