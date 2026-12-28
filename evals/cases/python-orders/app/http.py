import requests
from requests.adapters import HTTPAdapter


class _Adapter(HTTPAdapter):
    def send(self, request, **kwargs):
        if kwargs.get("timeout") is None:
            kwargs["timeout"] = (1, 3)
        return super().send(request, **kwargs)


session = requests.Session()
session.mount("https://", _Adapter())
session.mount("http://", _Adapter())
