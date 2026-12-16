from gzcli.api.core import APIProfile, HTTPClient
from gzcli.api.routes.account import AccountAPI
from gzcli.api.routes.assets import AssetsAPI
from gzcli.api.routes.edit import EditAPI


class GZClient:
    def __init__(self, profile: APIProfile):
        self.profile = profile
        self._http = HTTPClient(profile)
        self.account = AccountAPI(self._http)
        self.assets = AssetsAPI(self._http)
        self.edit = EditAPI(self._http)

    def make_endpoint(self, rel_path: str) -> str:
        return self._http.make_endpoint(rel_path)

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> "GZClient":
        return self

    def __exit__(self, *args) -> None:
        self.close()
