from dataclasses import dataclass

from requests import Response, Session
from requests.cookies import cookiejar_from_dict


@dataclass(frozen=True)
class APIProfile:
    name: str
    url: str
    token: str
    username: str

    @classmethod
    def from_dict(cls, obj: dict[str, str]) -> "APIProfile":
        return cls(
            name=obj["name"].strip("/"),
            url=obj["url"].strip("/"),
            token=obj["token"],
            username=obj["username"],
        )


class HTTPClient:
    def __init__(self, profile: APIProfile):
        self.profile = profile
        self.session = Session()
        self.session.cookies = cookiejar_from_dict({"GZCTF_Token": profile.token})

    def make_endpoint(self, rel_path: str) -> str:
        return self.profile.url + rel_path

    def get(self, rel_path: str, **kwargs) -> Response:
        r = self.session.get(url=self.make_endpoint(rel_path), **kwargs)
        r.raise_for_status()
        return r

    def post(self, rel_path: str, **kwargs) -> Response:
        r = self.session.post(url=self.make_endpoint(rel_path), **kwargs)
        r.raise_for_status()
        return r

    def put(self, rel_path: str, **kwargs) -> Response:
        r = self.session.put(url=self.make_endpoint(rel_path), **kwargs)
        r.raise_for_status()
        return r

    def delete(self, rel_path: str, **kwargs) -> Response:
        r = self.session.delete(url=self.make_endpoint(rel_path), **kwargs)
        r.raise_for_status()
        return r

    def close(self) -> None:
        self.session.close()


class APIGroup:
    def __init__(self, http: HTTPClient):
        self._http = http
