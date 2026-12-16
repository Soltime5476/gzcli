import contextlib
from pathlib import Path
from typing import Iterable

from gzcli.api.core import APIGroup


class AssetsAPI(APIGroup):
    def upload_files(self, file_paths: Iterable[Path]) -> None:
        with contextlib.ExitStack() as stack:
            self._http.post(
                "/api/assets",
                files=[
                    ("files", stack.enter_context(f.open(mode="rb")))
                    for f in file_paths
                ],
            )
