# -*- coding: utf-8 -*-
"""Renderiza uma figura compacta com os claims essenciais do access token de carla,
no estilo de terminal, para o relatório (evita o despejo completo de 50 linhas do token).
"""
import html
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parents[1]
TOKENS = RAIZ / "evidencias" / "tokens"
SAIDA = RAIZ / "evidencias" / "terminal"

TELA = """<!doctype html><html><head><meta charset="utf-8"><style>
body{{margin:0;background:#1b1f24}}
.t{{width:960px;background:#0d1117;border:1px solid #30363d;font:15px/1.5 Consolas,monospace;color:#d1d7e0}}
.h{{background:#21262d;color:#9da7b3;padding:7px 12px;font:13px 'Segoe UI',Arial}}
pre{{margin:0;padding:14px 16px;white-space:pre-wrap}}
.k{{color:#79c0ff}} .v{{color:#7ee787}} .c{{color:#8b949e}}
</style></head><body><div class="t"><div class="h">{titulo}</div><pre>{corpo}</pre></div></body></html>"""


def linha(k, v, destaque=False):
    cor = "v" if not destaque else "v"
    return f'  <span class="k">"{html.escape(k)}"</span>: <span class="{cor}">{html.escape(v)}</span>'


def figura_token():
    d = json.loads((TOKENS / "carla_access_token.json").read_text(encoding="utf-8"))
    p = d["payload"]
    cab = d["cabecalho"]
    corpo = ['<span class="c"># cabecalho</span>',
             linha("alg", cab["alg"]), linha("kid", cab["kid"][:12] + "..."),
             '<span class="c"># payload (claims selecionados)</span>',
             linha("iss", p["iss"]),
             linha("aud", json.dumps(p["aud"])),
             linha("azp", p["azp"]),
             linha("acr", p["acr"]),
             linha("realm_access.roles", json.dumps(p["realm_access"]["roles"])),
             linha("matricula", p["matricula"]),
             linha("identity_provider", p["identity_provider"]),
             linha("email_verified", json.dumps(p["email_verified"])),
             linha("preferred_username", p["preferred_username"]),
             '<span class="c"># decodificar NAO e validar: a assinatura nao foi verificada</span>']
    html_doc = TELA.format(titulo="$ python ferramentas/oidc_lab.py decodificar \"$AT\"  (carla)",
                           corpo="\n".join(corpo))
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 980, "height": 200}, device_scale_factor=2)
        pg.set_content(html_doc)
        pg.locator(".t").screenshot(path=str(SAIDA / "fig_token_carla.png"))
        b.close()
    print("fig_token_carla.png gerada")


if __name__ == "__main__":
    figura_token()
