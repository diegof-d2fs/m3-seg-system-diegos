"""Capturas do console administrativo do Keycloak para as evidências da Parte A.

Faz login no Admin Console de cada servidor e fotografa as telas que comprovam a
configuração (realms, usuários e atributos, clientes, mappers, identity provider, papéis,
fluxo de autenticação e eventos). As senhas de admin não aparecem nas capturas.
"""
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "configuracao"))
from navegador import carimbo

TRAB3 = Path(__file__).resolve().parents[1]
SAIDA = TRAB3 / "evidencias" / "console"
IDP = "http://idp.localhost:8081"
BROKER = "http://broker.localhost:8080"


class Console:
    def __init__(self, base, usuario, senha, prefixo):
        self.base = base
        self.prefixo = prefixo
        self._pw = sync_playwright().start()
        self.browser = self._pw.chromium.launch()
        self.ctx = self.browser.new_context(viewport={"width": 1480, "height": 900}, locale="en-US")
        self.page = self.ctx.new_page()
        self._login(usuario, senha)

    def _login(self, usuario, senha):
        p = self.page
        p.goto(f"{self.base}/admin/master/console/", wait_until="load")
        for _ in range(20):
            if p.locator("#username").count():
                p.fill("#username", usuario)
                p.fill("#password", senha)
                p.click("#kc-login")
                break
            time.sleep(0.5)
        p.wait_for_load_state("networkidle")

    def ir(self, rota, nome, espera=None, destaque=None):
        p = self.page
        # Bounce por about:blank força o SPA a reprocessar a rota (seleciona o realm pelo hash).
        p.goto("about:blank")
        p.goto(f"{self.base}/admin/master/console/#{rota}", wait_until="load")
        try:
            p.wait_for_load_state("networkidle", timeout=10000)
        except Exception:
            pass
        if espera:
            try:
                p.get_by_text(espera, exact=False).first.wait_for(timeout=10000)
            except Exception:
                pass
        time.sleep(1.5)
        SAIDA.mkdir(parents=True, exist_ok=True)
        destino = SAIDA / f"{self.prefixo}_{nome}.png"
        p.screenshot(path=str(destino))
        return destino

    def fechar(self):
        self.browser.close()
        self._pw.stop()


def _id_cliente(kc, realm, client_id):
    c = kc.client(realm, client_id)
    return c["id"] if c else None


def idp_console():
    import os
    from kc import idp_admin
    kc = idp_admin()
    c = Console(IDP, "admin", os.environ["IDP_ADMIN_PASSWORD"], "idp")
    c.ir("/univali/users", "a1_users", "Aluna")
    carla = kc.user("univali", "carla")
    c.ir(f"/univali/users/{carla['id']}/settings", "a1_carla", "Docente")
    c.ir(f"/univali/users/{carla['id']}/attributes", "a1_carla_atributos", "matricula")
    pb = _id_cliente(kc, "univali", "portal-broker")
    c.ir(f"/univali/clients/{pb}/clientScopes/dedicated", "a2_portal_broker_mappers", "matricula")
    c.ir("/univali/authentication/flows", "mfa_flows", "browser-mfa-docentes")
    c.ir("/univali/realm-settings/sessions", "tokens_sessions")
    c.fechar()


def broker_console():
    import os
    from kc import broker_admin
    kc = broker_admin()
    c = Console(BROKER, "admin", os.environ["BROKER_ADMIN_PASSWORD"], "broker")
    c.ir("/portal/roles", "a3_roles", "gestor")
    idp_univali = None
    c.ir("/portal/identity-providers/oidc/univali/settings", "a4_idp_config", "Entrar com a Universidade")
    c.ir("/portal/identity-providers/oidc/univali/mappers", "a5_idp_mappers", "docente-vira-gestor")
    ct = _id_cliente(kc, "portal", "cliente-teste")
    c.ir(f"/portal/clients/{ct}/clientScopes/dedicated", "a6_cliente_teste_mappers", "audiencia")
    c.ir("/portal/realm-settings/user-events", "eventos", "")
    c.fechar()


if __name__ == "__main__":
    alvo = sys.argv[1] if len(sys.argv) > 1 else "ambos"
    if alvo in ("idp", "ambos"):
        idp_console()
    if alvo in ("broker", "ambos"):
        broker_console()
    print("capturas do console em", SAIDA, carimbo())
