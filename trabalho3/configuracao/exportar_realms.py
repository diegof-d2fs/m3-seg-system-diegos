"""Exportação dos dois realms (Realm settings > Action > Partial export) com clientes,
papéis e grupos, e coleta dos eventos de usuário/admin (não repúdio, Seção 10).

Os segredos dos clientes exportados são substituídos por marcadores, como exige a entrega.
Gera:
  entrega/realms/univali-realm.json
  entrega/realms/portal-realm.json
  entrega/realms/realms-export.zip
  evidencias/eventos/eventos_usuario.json e eventos_admin.json (resumidos e mascarados)
"""
import json
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kc import idp_admin, broker_admin

TRAB3 = Path(__file__).resolve().parents[1]
SAIDA = TRAB3 / "entrega" / "realms"
EVENTOS = TRAB3 / "evidencias" / "eventos"


def _mascarar_segredos(obj):
    """Substitui client secrets por marcador no JSON exportado."""
    if isinstance(obj, dict):
        for k, v in list(obj.items()):
            if k == "secret" and isinstance(v, str) and len(v) > 8:
                obj[k] = "<SEGREDO_SUBSTITUIDO>"
            elif k == "clientSecret" and isinstance(v, str) and len(v) > 8:
                obj[k] = "<SEGREDO_SUBSTITUIDO>"
            else:
                _mascarar_segredos(v)
    elif isinstance(obj, list):
        for v in obj:
            _mascarar_segredos(v)
    return obj


def exportar(kc, realm):
    SAIDA.mkdir(parents=True, exist_ok=True)
    rep = kc.post(f"/{realm}/partial-export?exportClients=true&exportGroupsAndRoles=true")
    _mascarar_segredos(rep)
    destino = SAIDA / f"{realm}-realm.json"
    destino.write_text(json.dumps(rep, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[export] {realm}: {len(rep.get('clients', []))} clientes, "
          f"{len(rep.get('roles', {}).get('realm', []))} papéis de realm -> {destino.name}")
    return destino


def eventos(kc, realm):
    EVENTOS.mkdir(parents=True, exist_ok=True)
    user_ev = kc.get(f"/{realm}/events?max=200")
    admin_ev = kc.get(f"/{realm}/admin-events?max=200")
    resumo_u = [{"time": e.get("time"), "type": e.get("type"), "client": e.get("clientId"),
                 "user": e.get("userId"), "ip": e.get("ipAddress"),
                 "idp": (e.get("details") or {}).get("identity_provider")} for e in user_ev]
    resumo_a = [{"time": e.get("time"), "operation": e.get("operationType"),
                 "resource": e.get("resourcePath")} for e in admin_ev]
    (EVENTOS / f"eventos_usuario_{realm}.json").write_text(
        json.dumps(resumo_u, indent=1, ensure_ascii=False), encoding="utf-8")
    (EVENTOS / f"eventos_admin_{realm}.json").write_text(
        json.dumps(resumo_a[:60], indent=1, ensure_ascii=False), encoding="utf-8")
    tipos = {}
    for e in resumo_u:
        tipos[e["type"]] = tipos.get(e["type"], 0) + 1
    print(f"[eventos] {realm}: {len(resumo_u)} de usuário ({tipos}), {len(resumo_a)} de admin")


def empacotar():
    zpath = SAIDA / "realms-export.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for nome in ("univali-realm.json", "portal-realm.json"):
            z.write(SAIDA / nome, nome)
    print(f"[zip] {zpath}")


def main():
    idp, broker = idp_admin(), broker_admin()
    exportar(idp, "univali")
    exportar(broker, "portal")
    eventos(idp, "univali")
    eventos(broker, "portal")
    empacotar()


if __name__ == "__main__":
    main()
