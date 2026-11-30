"""Mascaramento exigido pelo roteiro: segredos, senhas, codes e tokens completos
não vão para o Git nem para o relatório; apenas os 4 primeiros caracteres ficam visíveis."""
import os
import re

JWT = re.compile(r"eyJ[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]*\.[A-Za-z0-9_-]*")
CAMPOS = re.compile(r"((?:code|device_code|code_verifier|client_secret|password|refresh_token|"
                    r"access_token|id_token|token|session_code)=)([^&\s\"']+)")
JSON_CAMPOS = re.compile(r'("(?:access_token|refresh_token|id_token|device_code|code|token)"\s*:\s*")([^"]+)(")')


def _curto(valor):
    return valor[:4] + "…" if len(valor) > 4 else valor


def _segredos():
    nomes = ("SEGREDO", "SEGREDO_API", "SEGREDO_PORTAL_BROKER", "SENHA_ANA", "SENHA_BRUNO",
             "SENHA_CARLA", "IDP_ADMIN_PASSWORD", "BROKER_ADMIN_PASSWORD", "VERIFIER")
    return [os.environ[n] for n in nomes if os.environ.get(n) and len(os.environ[n]) >= 6]


def mascarar(texto):
    if not texto:
        return texto
    t = JWT.sub(lambda m: _curto(m.group(0)) + "[JWT]", texto)
    t = JSON_CAMPOS.sub(lambda m: m.group(1) + (m.group(2) if m.group(2).startswith("(") else _curto(m.group(2))) + m.group(3), t)
    t = re.sub(r"(\b[A-Z_]*CODE[A-Z0-9_]*=')([^'$][^']*)(')", lambda m: m.group(1) + _curto(m.group(2)) + m.group(3), t)
    t = CAMPOS.sub(lambda m: m.group(1) + (m.group(2) if m.group(2).startswith("$") else _curto(m.group(2))), t)
    for s in _segredos():
        t = t.replace(s, _curto(s))
    return t
