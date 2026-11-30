"""Ajustes temporários exigidos pela Parte C e pelo desafio.

Cada função afrouxa ou restaura uma configuração como o roteiro pede
(C4 desativa e restaura o mapper de audiência; C7 cria o cliente teste-senha e liga
a detecção de força bruta). São usadas pela coleta e podem ser chamadas à mão.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kc import idp_admin, broker_admin


def mapper_audiencia(ativo):
    """C4: liga/desliga o mapper audiencia-api-notas do cliente-teste."""
    kc = broker_admin()
    c = kc.client("portal", "cliente-teste")
    mappers = kc.get(f"/portal/clients/{c['id']}/protocol-mappers/models")
    alvo = next((m for m in mappers if m["name"] == "audiencia-api-notas"), None)
    if ativo and not alvo:
        kc.post(f"/portal/clients/{c['id']}/protocol-mappers/models", {
            "name": "audiencia-api-notas", "protocol": "openid-connect",
            "protocolMapper": "oidc-audience-mapper",
            "config": {"included.client.audience": "api-notas", "access.token.claim": "true",
                       "id.token.claim": "false", "introspection.token.claim": "true"}})
    elif not ativo and alvo:
        kc.delete(f"/portal/clients/{c['id']}/protocol-mappers/models/{alvo['id']}")
    print(f"[c4] mapper audiencia-api-notas {'ativo' if ativo else 'removido'}")


def brute_force(ativo):
    """C7: bloqueio temporário após 5 falhas no realm univali."""
    kc = idp_admin()
    r = kc.get("/univali")
    r.update({"bruteForceProtected": ativo, "permanentLockout": False,
              "failureFactor": 5, "maxFailureWaitSeconds": 900, "waitIncrementSeconds": 60,
              "quickLoginCheckMilliSeconds": 1000, "minimumQuickLoginWaitSeconds": 60,
              "maxDeltaTimeSeconds": 43200})
    kc.put("/univali", r)
    print(f"[c7] brute force detection {'ligada' if ativo else 'desligada'}")


def cliente_teste_senha(ativo):
    """C7: cliente público teste-senha (ROPC, apenas direct access grants)."""
    kc = idp_admin()
    existente = kc.client("univali", "teste-senha")
    rep = {"clientId": "teste-senha", "protocol": "openid-connect", "publicClient": True,
           "standardFlowEnabled": False, "directAccessGrantsEnabled": True,
           "implicitFlowEnabled": False, "serviceAccountsEnabled": False, "enabled": ativo}
    if existente:
        kc.put(f"/univali/clients/{existente['id']}", {**existente, **rep})
    elif ativo:
        kc.post("/univali/clients", rep)
    print(f"[c7] cliente teste-senha {'habilitado' if ativo else 'desabilitado'}")


def redirect_curinga(ativo):
    """C6: troca temporariamente a redirect URI exata do cliente-teste por um curinga."""
    kc = broker_admin()
    c = kc.client("portal", "cliente-teste")
    c["redirectUris"] = ["*"] if ativo else ["http://localhost:9999/callback"]
    kc.put(f"/portal/clients/{c['id']}", c)
    print(f"[c6] redirect URIs do cliente-teste: {c['redirectUris']}")


def tempo_access_token(segundos):
    """C5: Access Token Lifespan do realm portal (Realm settings > Tokens)."""
    kc = broker_admin()
    r = kc.get("/portal")
    r["accessTokenLifespan"] = int(segundos)
    kc.put("/portal", r)
    print(f"[c5] accessTokenLifespan do portal = {segundos} s")


def limpar_bloqueio(username="bruno"):
    kc = idp_admin()
    u = kc.user("univali", username)
    kc.delete(f"/univali/attack-detection/brute-force/users/{u['id']}")
    print(f"[c7] bloqueio de {username} removido")


if __name__ == "__main__":
    globals()[sys.argv[1]](*[a == "True" if a in ("True", "False") else a for a in sys.argv[2:]])
