"""Parte A do roteiro (A1 a A6): configura o IdP de origem e o broker.

Equivale aos passos do console administrativo descritos no roteiro, executados pela
API administrativa para que a configuração possa ser repetida do zero. As senhas dos
usuários de teste vêm de variáveis de ambiente e os segredos dos clientes, gerados pelo
Keycloak, são gravados no arquivo indicado por SEGREDOS_SAIDA (fora do repositório).

Uso (Git Bash, com o .env carregado):
    set -a; . ./.env; set +a
    python configuracao/parte_a.py
"""
import os
import sys

from kc import IDP, BROKER, idp_admin, broker_admin

REDIRECT_BROKER = f"{BROKER}/realms/portal/broker/univali/endpoint"
REDIRECT_CLIENTE = "http://localhost:9999/callback"

USUARIOS = [
    # username, nome, sobrenome, matricula, vinculo, variável com a senha
    ("ana", "Ana", "Aluna", "2026001", "discente", "SENHA_ANA"),
    ("bruno", "Bruno", "Bolsista", "2026002", "discente", "SENHA_BRUNO"),
    ("carla", "Carla", "Docente", "9000001", "docente", "SENHA_CARLA"),
]


def passo(txt):
    print(f"[ok] {txt}")


def realm(kc, nome, exibicao):
    if not any(r["realm"] == nome for r in kc.get("")):
        kc.post("", {"realm": nome, "enabled": True, "displayName": exibicao})
    # Unmanaged attributes = Enabled (Realm settings > General)
    perfil = kc.get(f"/{nome}/users/profile")
    perfil["unmanagedAttributePolicy"] = "ENABLED"
    kc.put(f"/{nome}/users/profile", perfil)
    # Eventos de usuário e de administração (Seção 10, não repúdio)
    kc.put(f"/{nome}/events/config", {
        "eventsEnabled": True, "eventsExpiration": 7 * 24 * 3600,
        "adminEventsEnabled": True, "adminEventsDetailsEnabled": True,
        "eventsListeners": ["jboss-logging"]})


def mapper_atributo(nome, introspeccao=True):
    return {"name": nome, "protocol": "openid-connect", "protocolMapper": "oidc-usermodel-attribute-mapper",
            "config": {"user.attribute": nome, "claim.name": nome, "jsonType.label": "String",
                       "id.token.claim": "true", "access.token.claim": "true",
                       "userinfo.token.claim": "true",
                       "introspection.token.claim": "true" if introspeccao else "false"}}


def cliente(kc, realm_nome, rep):
    corpo = {k: v for k, v in rep.items() if k != "_mappers"}
    existente = kc.client(realm_nome, rep["clientId"])
    if existente:
        kc.put(f"/{realm_nome}/clients/{existente['id']}", {**existente, **corpo})
    else:
        kc.post(f"/{realm_nome}/clients", corpo)
    c = kc.client(realm_nome, rep["clientId"])
    atuais = {m["name"] for m in kc.get(f"/{realm_nome}/clients/{c['id']}/protocol-mappers/models")}
    for m in rep.get("_mappers", []):
        if m["name"] not in atuais:
            kc.post(f"/{realm_nome}/clients/{c['id']}/protocol-mappers/models", m)
    return c


def a1_a2(kc):
    realm(kc, "univali", "Universidade (IdP de origem)")
    passo("A1 realm univali, unmanaged attributes e eventos")
    for user, nome, sobrenome, mat, vinc, var in USUARIOS:
        senha = os.environ.get(var)
        if not senha:
            sys.exit(f"defina {var} no ambiente")
        rep = {"username": user, "firstName": nome, "lastName": sobrenome,
               "email": f"{user}@univali.lab", "emailVerified": True, "enabled": True,
               "attributes": {"matricula": [mat], "vinculo": [vinc]}}
        u = kc.user("univali", user)
        if u:
            kc.put(f"/univali/users/{u['id']}", rep)
        else:
            kc.post("/univali/users", rep)
            u = kc.user("univali", user)
        kc.put(f"/univali/users/{u['id']}/reset-password",
               {"type": "password", "value": senha, "temporary": False})
        passo(f"A1 usuário {user} ({vinc}, matrícula {mat})")

    rep = {"clientId": "portal-broker", "name": "Portal Parceiro (broker)", "protocol": "openid-connect",
           "publicClient": False, "clientAuthenticatorType": "client-secret",
           "standardFlowEnabled": True, "directAccessGrantsEnabled": False,
           "implicitFlowEnabled": False, "serviceAccountsEnabled": False,
           "redirectUris": [REDIRECT_BROKER], "webOrigins": [],
           "attributes": {"pkce.code.challenge.method": "S256",
                          "oauth2.device.authorization.grant.enabled": "false"},
           "_mappers": [mapper_atributo("matricula"), mapper_atributo("vinculo")]}
    cliente(kc, "univali", rep)
    passo("A2 cliente portal-broker (confidencial, standard flow, PKCE S256, URI exata) e mappers")
    return kc.secret("univali", "portal-broker")


def a3(kc):
    realm(kc, "portal", "Portal Parceiro (broker)")
    for papel in ("usuario", "gestor"):
        if not any(r["name"] == papel for r in kc.get("/portal/roles")):
            kc.post("/portal/roles", {"name": papel})
    padrao = kc.get("/portal/roles/default-roles-portal")
    usuario = kc.get("/portal/roles/usuario")
    kc.post(f"/portal/roles-by-id/{padrao['id']}/composites", [usuario])
    passo("A3 realm portal, papéis usuario/gestor e usuario como papel padrão")


def a4_a5(kc, segredo_portal_broker):
    # A4: o console preenche os endpoints a partir do discovery; aqui o mesmo import é feito pela API.
    descoberta = kc.post("/portal/identity-provider/import-config", {
        "providerId": "oidc",
        "fromUrl": f"{IDP}/realms/univali/.well-known/openid-configuration"})
    config = {**descoberta,
              "clientId": "portal-broker", "clientSecret": segredo_portal_broker,
              "clientAuthMethod": "client_secret_post",
              "pkceEnabled": "true", "pkceMethod": "S256",
              "validateSignature": "true", "useJwksUrl": "true",
              "defaultScope": "openid profile email", "syncMode": "FORCE"}
    rep = {"alias": "univali", "displayName": "Entrar com a Universidade", "providerId": "oidc",
           "enabled": True, "trustEmail": False, "storeToken": False,
           "firstBrokerLoginFlowAlias": "first broker login", "config": config}
    if any(i["alias"] == "univali" for i in kc.get("/portal/identity-provider/instances")):
        kc.put("/portal/identity-provider/instances/univali", rep)
    else:
        kc.post("/portal/identity-provider/instances", rep)
    passo(f"A4 identity provider univali (issuer {descoberta.get('issuer')})")

    mappers = [
        {"name": "importa-matricula", "identityProviderMapper": "oidc-user-attribute-idp-mapper",
         "config": {"claim": "matricula", "user.attribute": "matricula", "syncMode": "INHERIT"}},
        {"name": "importa-vinculo", "identityProviderMapper": "oidc-user-attribute-idp-mapper",
         "config": {"claim": "vinculo", "user.attribute": "vinculo", "syncMode": "INHERIT"}},
        {"name": "docente-vira-gestor", "identityProviderMapper": "oidc-role-idp-mapper",
         "config": {"claim": "vinculo", "claim.value": "docente", "role": "gestor", "syncMode": "INHERIT"}},
    ]
    atuais = {m["name"] for m in kc.get("/portal/identity-provider/instances/univali/mappers")}
    for m in mappers:
        if m["name"] not in atuais:
            kc.post("/portal/identity-provider/instances/univali/mappers",
                    {**m, "identityProviderAlias": "univali"})
    passo("A5 mappers importa-matricula, importa-vinculo e docente-vira-gestor")


def a6(kc):
    audiencia = {"name": "audiencia-api-notas", "protocol": "openid-connect",
                 "protocolMapper": "oidc-audience-mapper",
                 "config": {"included.client.audience": "api-notas", "access.token.claim": "true",
                            "id.token.claim": "false", "introspection.token.claim": "true"}}
    origem = {"name": "origem-da-credencial", "protocol": "openid-connect",
              "protocolMapper": "oidc-usersessionmodel-note-mapper",
              "config": {"user.session.note": "identity_provider", "claim.name": "identity_provider",
                         "jsonType.label": "String", "id.token.claim": "true",
                         "access.token.claim": "true", "introspection.token.claim": "true"}}
    cliente(kc, "portal", {
        "clientId": "cliente-teste", "protocol": "openid-connect", "publicClient": False,
        "clientAuthenticatorType": "client-secret", "standardFlowEnabled": True,
        "directAccessGrantsEnabled": False, "implicitFlowEnabled": False,
        "serviceAccountsEnabled": False, "redirectUris": [REDIRECT_CLIENTE], "webOrigins": [],
        "attributes": {"pkce.code.challenge.method": "S256",
                       "oauth2.device.authorization.grant.enabled": "true"},
        "_mappers": [mapper_atributo("matricula"), audiencia, origem]})
    cliente(kc, "portal", {
        "clientId": "api-notas", "protocol": "openid-connect", "publicClient": False,
        "clientAuthenticatorType": "client-secret", "standardFlowEnabled": False,
        "directAccessGrantsEnabled": False, "implicitFlowEnabled": False,
        "serviceAccountsEnabled": False, "redirectUris": [],
        "attributes": {"oauth2.device.authorization.grant.enabled": "false"}})
    passo("A6 clientes cliente-teste (standard + device, PKCE, 3 mappers) e api-notas (sem fluxos)")
    return kc.secret("portal", "cliente-teste"), kc.secret("portal", "api-notas")


def main():
    idp, broker = idp_admin(), broker_admin()
    s_pb = a1_a2(idp)
    a3(broker)
    a4_a5(broker, s_pb)
    s_ct, s_api = a6(broker)
    saida = os.environ.get("SEGREDOS_SAIDA")
    if saida:
        with open(saida, "w", encoding="utf-8") as f:
            f.write(f"SEGREDO='{s_ct}'\nSEGREDO_API='{s_api}'\nSEGREDO_PORTAL_BROKER='{s_pb}'\n")
        passo(f"segredos gravados em {saida} (fora do Git)")
    print(f"segredos: cliente-teste {s_ct[:4]}…, api-notas {s_api[:4]}…, portal-broker {s_pb[:4]}…")


if __name__ == "__main__":
    main()
