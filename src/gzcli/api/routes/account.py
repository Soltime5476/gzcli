from gzcli.api.core import APIGroup


class AccountAPI(APIGroup):
    def logout(self) -> None:
        """
        API wrapper for `/api/account/logout`
        docs: https://gzctf.gzti.me/scalar.html#tag/account/POST/api/account/logout
        """
        self._http.post("/api/account/logout")
