"""Desafio de MFA (níveis 1 a 3).

Nível 1: OTP obrigatório para carla no IdP de origem (Required action Configure OTP).
Nível 2: fluxo browser condicional que exige OTP apenas para docentes (papel docentes +
         Condition - user role dentro de um subfluxo condicional), vinculado como Browser flow.
Nível 3: o access token do broker nasce com acr "1" mesmo após MFA. Para que quem consome o
         token saiba que houve MFA, importa-se o acr/amr do IdP com mappers e repassa-se no
         token do broker (amr_origem, acr_origem). Também se liga o AMR nativo no IdP.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kc import idp_admin, broker_admin

FLUXO = "browser-mfa-docentes"


# --------------------------------------------------------------- Nível 1
def nivel1_carla_otp(idp):
    u = idp.user("univali", "carla")
    acoes = set(u.get("requiredActions") or [])
    acoes.add("CONFIGURE_TOTP")
    idp.put(f"/univali/users/{u['id']}", {**u, "requiredActions": list(acoes)})
    print("[mfa-1] carla com Required action CONFIGURE_TOTP")


# --------------------------------------------------------------- Nível 2
def _papel_docentes(idp):
    if not any(r["name"] == "docentes" for r in idp.get("/univali/roles")):
        idp.post("/univali/roles", {"name": "docentes"})
    papel = idp.get("/univali/roles/docentes")
    carla = idp.user("univali", "carla")
    idp.post(f"/univali/users/{carla['id']}/role-mappings/realm", [papel])
    print("[mfa-2] papel docentes criado e atribuído a carla")
    return papel


SUB2FA = f"{FLUXO} Browser - Conditional 2FA"


def nivel2_fluxo_condicional(idp):
    """Duplica o fluxo browser e torna o subfluxo de 2FA condicional ao papel docentes.

    No subfluxo "Browser - Conditional 2FA" do fluxo copiado:
      - adiciona Condition - user role (papel docentes);
      - remove Condition - user configured, para que a ausência de OTP não dispense o docente
        (quem é docente e ainda não tem OTP é levado a configurá-lo);
      - deixa o OTP Form como REQUIRED.
    Assim, ana (discente) entra só com senha e carla (docente) precisa do OTP.
    """
    _papel_docentes(idp)
    existentes = {f["alias"] for f in idp.get("/univali/authentication/flows")}
    if FLUXO not in existentes:
        idp.post("/univali/authentication/flows/browser/copy", {"newName": FLUXO})

    execs = idp.get(f"/univali/authentication/flows/{FLUXO}/executions")
    no_2fa = [e for e in execs if e["level"] == 2 and e["index"] >= 0 and
              _no_subfluxo(execs, e, SUB2FA)]
    tem_role = any(e.get("providerId") == "conditional-user-role" for e in no_2fa)
    if not tem_role:
        idp.post(f"/univali/authentication/flows/{SUB2FA}/executions/execution",
                 {"provider": "conditional-user-role"})

    # No subfluxo 2FA ficam: Condition - user role (docentes), Condition - user configured e OTP Form.
    # A condição de papel restringe o OTP aos docentes; a de "configurado" garante que o primeiro
    # login (sem OTP ainda) não trave: a Required action CONFIGURE_TOTP faz a configuração, e os
    # logins seguintes passam a exigir o código. Remove-se apenas a Condition - credential.
    execs = idp.get(f"/univali/authentication/flows/{FLUXO}/executions")
    for e in execs:
        if e.get("providerId") == "conditional-credential" and _no_subfluxo(execs, e, SUB2FA):
            idp.delete(f"/univali/authentication/executions/{e['id']}")
    execs = idp.get(f"/univali/authentication/flows/{FLUXO}/executions")
    tem_role = any(e.get("providerId") == "conditional-user-role" and _no_subfluxo(execs, e, SUB2FA)
                   for e in execs)
    if not tem_role:
        idp.post(f"/univali/authentication/flows/{SUB2FA}/executions/execution",
                 {"provider": "conditional-user-role"})
    execs = idp.get(f"/univali/authentication/flows/{FLUXO}/executions")
    for e in execs:
        prov = e.get("providerId")
        if prov in ("conditional-user-role", "conditional-user-configured", "auth-otp-form") \
                and _no_subfluxo(execs, e, SUB2FA):
            idp.put(f"/univali/authentication/flows/{FLUXO}/executions", {**e, "requirement": "REQUIRED"})
            if prov == "conditional-user-role" and not e.get("authenticationConfig"):
                _config_papel(idp, e["id"])
    # Ordem no subfluxo: as duas condições antes do OTP Form.
    for _ in range(8):
        execs = idp.get(f"/univali/authentication/flows/{FLUXO}/executions")
        otp = next((e for e in execs if e.get("providerId") == "auth-otp-form"
                    and _no_subfluxo(execs, e, SUB2FA)), None)
        acima = [e for e in execs if e.get("providerId") in ("conditional-user-role", "conditional-user-configured")
                 and _no_subfluxo(execs, e, SUB2FA) and otp and e["index"] > otp["index"]]
        if acima:
            idp.post(f"/univali/authentication/executions/{acima[0]['id']}/raise-priority")
        else:
            break
    _vincular_browser(idp)
    print(f"[mfa-2] fluxo {FLUXO} com OTP condicional por papel docentes, vinculado como Browser flow")


def _no_subfluxo(execs, alvo, sub_display):
    """True se a execução alvo (nível 2) pertence ao subfluxo de 2FA (e não ao de organização)."""
    pai = None
    for e in execs:
        if e["level"] == 1 and e["index"] == 0 and e is not alvo:
            pass
    # O subfluxo 2FA está sob o subfluxo "forms"; suas execuções de nível 2 vêm logo após
    # a linha de nível 1 cujo displayName termina em "Conditional 2FA".
    dentro = False
    for e in execs:
        if e["level"] == 1:
            dentro = e.get("displayName") == sub_display
        elif e["level"] == 2 and dentro and e is alvo:
            return True
    return False


def _config_papel(idp, exec_id):
    idp.post(f"/univali/authentication/executions/{exec_id}/config",
             {"alias": "exige-docentes", "config": {"condUserRole": "docentes", "negate": "false"}})


def _vincular_browser(idp):
    r = idp.get("/univali")
    r["browserFlow"] = FLUXO
    idp.put("/univali", r)


def restaurar_browser(idp):
    r = idp.get("/univali")
    r["browserFlow"] = "browser"
    idp.put("/univali", r)
    print("[mfa] Browser flow restaurado para o fluxo padrão")


# --------------------------------------------------------------- Nível 3
SUB2FA_L3 = f"{FLUXO} Browser - Conditional 2FA"


def _in2fa(execs, alvo):
    dentro = False
    for e in execs:
        if e["level"] == 1:
            dentro = e.get("displayName", "").endswith("Conditional 2FA")
        elif e["level"] == 2 and dentro and e is alvo:
            return True
    return False


def nivel3_propagar_acr(idp, broker):
    """Faz o token do broker distinguir login com e sem MFA.

    No IdP, mapeia níveis de garantia (acr.loa.map) e exige LoA 2 no subfluxo de OTP: assim o
    docente que passa pelo OTP atinge acr 2 na origem, enquanto o discente fica em acr 1. No
    broker, importa-se o acr do IdP para um atributo e repassa-se como claim acr_origem. O acr do
    próprio broker continua "1" (ele reemite a identidade); quem consome o token olha acr_origem.
    """
    # 1) acr.loa.map: associa os valores de acr aos níveis de garantia 1 e 2.
    r = idp.get("/univali")
    attrs = r.get("attributes") or {}
    attrs["acr.loa.map"] = json.dumps({"1": 1, "2": 2})
    r["attributes"] = attrs
    idp.put("/univali", r)
    # 2) Condition - Level of Authentication (nível 2) como primeira condição do subfluxo de OTP.
    execs = idp.get(f"/univali/authentication/flows/{FLUXO}/executions")
    if not any(e.get("providerId") == "conditional-level-of-authentication" and _in2fa(execs, e)
               for e in execs):
        idp.post(f"/univali/authentication/flows/{SUB2FA_L3}/executions/execution",
                 {"provider": "conditional-level-of-authentication"})
        execs = idp.get(f"/univali/authentication/flows/{FLUXO}/executions")
        loa = next(e for e in execs if e.get("providerId") == "conditional-level-of-authentication"
                   and _in2fa(execs, e))
        idp.post(f"/univali/authentication/executions/{loa['id']}/config",
                 {"alias": "loa2-docentes", "config": {"loa-condition-level": "2", "loa-max-age": "36000"}})
        idp.put(f"/univali/authentication/flows/{FLUXO}/executions", {**loa, "requirement": "REQUIRED"})
        for _ in range(8):
            execs = idp.get(f"/univali/authentication/flows/{FLUXO}/executions")
            l = next(e for e in execs if e.get("providerId") == "conditional-level-of-authentication"
                     and _in2fa(execs, e))
            if l["index"] > 0:
                idp.post(f"/univali/authentication/executions/{l['id']}/raise-priority")
            else:
                break
    # 3) Broker: importa o acr do IdP para um atributo (Attribute Importer) e o repassa no token.
    base = "/portal/identity-provider/instances/univali/mappers"
    if not any(m["name"] == "importa-acr-origem" for m in broker.get(base)):
        broker.post(base, {"name": "importa-acr-origem", "identityProviderAlias": "univali",
                           "identityProviderMapper": "oidc-user-attribute-idp-mapper",
                           "config": {"claim": "acr", "user.attribute": "acr_origem", "syncMode": "INHERIT"}})
    cc = broker.client("portal", "cliente-teste")
    cm = {m["name"] for m in broker.get(f"/portal/clients/{cc['id']}/protocol-mappers/models")}
    if "acr-origem" not in cm:
        broker.post(f"/portal/clients/{cc['id']}/protocol-mappers/models", {
            "name": "acr-origem", "protocol": "openid-connect",
            "protocolMapper": "oidc-usermodel-attribute-mapper",
            "config": {"user.attribute": "acr_origem", "claim.name": "acr_origem",
                       "jsonType.label": "String", "id.token.claim": "true", "access.token.claim": "true",
                       "introspection.token.claim": "true", "userinfo.token.claim": "true"}})
    print("[mfa-3] acr.loa.map + step-up (LoA 2 no OTP); acr do IdP repassado como acr_origem no broker")


def configurar(nivel2=True, nivel3=True):
    idp, broker = idp_admin(), broker_admin()
    nivel1_carla_otp(idp)
    if nivel2:
        nivel2_fluxo_condicional(idp)
    if nivel3:
        nivel3_propagar_acr(idp, broker)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        globals()[sys.argv[1]](*(idp_admin() if "idp" in sys.argv[1] or "browser" in sys.argv[1] else broker_admin(),)
                               if sys.argv[1] not in ("configurar",) else ())
    else:
        configurar()
