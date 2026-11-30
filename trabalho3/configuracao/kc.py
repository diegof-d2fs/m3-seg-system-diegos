"""Cliente mínimo da API administrativa do Keycloak (somente biblioteca padrão)."""
import json
import os
import socket
import urllib.error
import urllib.parse
import urllib.request

# Navegador e curl resolvem *.localhost sozinhos (RFC 6761), mas o resolvedor do Windows
# usado pelo Python não. Em vez de editar o arquivo hosts, o nome é resolvido aqui.
_resolver = socket.getaddrinfo


def _getaddrinfo(host, *args, **kwargs):
    if isinstance(host, str) and host.endswith(".localhost"):
        host = "127.0.0.1"
    return _resolver(host, *args, **kwargs)


socket.getaddrinfo = _getaddrinfo

IDP = os.environ.get("IDP_URL", "http://idp.localhost:8081")
BROKER = os.environ.get("BROKER_URL", "http://broker.localhost:8080")


class Keycloak:
    def __init__(self, base, user, password):
        self.base = base.rstrip("/")
        self.username = user
        self.password = password
        self.token = None
        self.login()

    def login(self):
        data = urllib.parse.urlencode({"client_id": "admin-cli", "grant_type": "password",
                                       "username": self.username, "password": self.password}).encode()
        with urllib.request.urlopen(f"{self.base}/realms/master/protocol/openid-connect/token", data) as r:
            self.token = json.load(r)["access_token"]

    def call(self, method, path, body=None, raw=False, retry=True):
        data = json.dumps(body).encode() if body is not None else None
        # Preserva / ? & = mas codifica espaços e outros caracteres de alias (ex.: subfluxos).
        path = urllib.parse.quote(path, safe="/?&=")
        req = urllib.request.Request(f"{self.base}/admin/realms{path}", data=data, method=method)
        req.add_header("Authorization", "Bearer " + self.token)
        if data is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req) as r:
                txt = r.read().decode()
                if raw:
                    return r.status, txt, dict(r.headers)
                return json.loads(txt) if txt else None
        except urllib.error.HTTPError as e:
            if e.code == 401 and retry:
                self.login()
                return self.call(method, path, body, raw, retry=False)
            raise RuntimeError(f"{method} {path} -> {e.code}: {e.read().decode()[:400]}") from None

    get = lambda self, p: self.call("GET", p)
    post = lambda self, p, b=None: self.call("POST", p, b)
    put = lambda self, p, b=None: self.call("PUT", p, b)
    delete = lambda self, p: self.call("DELETE", p)

    def client(self, realm, client_id):
        found = self.get(f"/{realm}/clients?clientId={client_id}")
        return found[0] if found else None

    def secret(self, realm, client_id):
        c = self.client(realm, client_id)
        return self.get(f"/{realm}/clients/{c['id']}/client-secret")["value"]

    def user(self, realm, username):
        found = self.get(f"/{realm}/users?exact=true&username={username}")
        return found[0] if found else None


def idp_admin():
    return Keycloak(IDP, os.environ.get("IDP_ADMIN_USER", "admin"), os.environ["IDP_ADMIN_PASSWORD"])


def broker_admin():
    return Keycloak(BROKER, os.environ.get("BROKER_ADMIN_USER", "admin"), os.environ["BROKER_ADMIN_PASSWORD"])
