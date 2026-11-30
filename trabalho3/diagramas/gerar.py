"""Gera as figuras do trabalho (PNG e SVG) a partir de fontes versionadas.

- Diagramas Mermaid (sequência e DFD/fluxo) são renderizados com o mermaid.js via Playwright.
- O diagrama de arquitetura é um SVG próprio (fontes em arquitetura.svg).

Saída em diagramas/saida/*.png e *.svg (as PNG entram no relatório; os .mmd e .svg ficam
versionados como fonte).
"""
import base64
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parent
SAIDA = RAIZ / "saida"
MERMAID = "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"

PAGINA = """<!doctype html><html><head><meta charset="utf-8"><script src="{js}"></script>
<style>body{{margin:0;background:#fff}}#d{{padding:18px}}</style></head>
<body><div id="d" class="mermaid">{code}</div>
<script>
window.__pronto=false; window.__err="";
window.addEventListener('load', () => {{
  if (typeof mermaid === 'undefined') {{ window.__err = 'mermaid nao carregou'; return; }}
  mermaid.initialize({{startOnLoad:false, theme:'base', securityLevel:'loose',
    themeVariables:{{fontFamily:'Inter, Segoe UI, Arial', fontSize:'15px',
      primaryColor:'#eef6ff', primaryBorderColor:'#0b4a8f', primaryTextColor:'#0b2440',
      lineColor:'#355', secondaryColor:'#fff7e6', tertiaryColor:'#f4f7fb',
      actorBkg:'#eef6ff', actorBorder:'#0b4a8f', noteBkgColor:'#fff7e6', noteBorderColor:'#e3c76a'}}}});
  mermaid.run({{querySelector:'.mermaid'}}).then(()=>{{window.__pronto=true;}}).catch(e=>{{window.__err=String(e);}});
}});
</script></body></html>"""


def render_mermaid(nome, code, escala=2):
    SAIDA.mkdir(parents=True, exist_ok=True)
    (RAIZ / "fontes").mkdir(exist_ok=True)
    (RAIZ / "fontes" / f"{nome}.mmd").write_text(code, encoding="utf-8")
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1600, "height": 1000}, device_scale_factor=escala)
        pg.set_content(PAGINA.format(js=MERMAID, code=code), wait_until="load")
        pg.wait_for_function("window.__pronto === true || window.__err !== ''", timeout=30000)
        err = pg.evaluate("window.__err")
        svg = pg.eval_on_selector(".mermaid svg", "e => e.outerHTML")
        if err or "Syntax error" in svg or "aria-roledescription=\"error\"" in svg:
            b.close()
            raise SystemExit(f"[mermaid] erro de sintaxe em {nome}: {err or 'ver SVG'}")
        (SAIDA / f"{nome}.svg").write_text(svg, encoding="utf-8")
        el = pg.query_selector(".mermaid svg")
        el.screenshot(path=str(SAIDA / f"{nome}.png"))
        b.close()
    print(f"[mermaid] {nome} -> saida/{nome}.png e .svg")


def svg_para_png(nome, escala=2):
    """Rasteriza um SVG próprio (arquitetura) para PNG com o Chromium."""
    svg = (RAIZ / "fontes" / f"{nome}.svg").read_text(encoding="utf-8")
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(device_scale_factor=escala)
        pg.set_content(f'<body style="margin:0">{svg}</body>', wait_until="load")
        el = pg.query_selector("svg")
        box = el.bounding_box()
        pg.set_viewport_size({"width": int(box["width"]) + 2, "height": int(box["height"]) + 2})
        el.screenshot(path=str(SAIDA / f"{nome}.png"))
        b.close()
    (SAIDA / f"{nome}.svg").write_text(svg, encoding="utf-8")
    print(f"[svg] {nome} -> saida/{nome}.png")


if __name__ == "__main__":
    from fontes_mermaid import SEQUENCIA, DFD_FLUXO
    alvo = sys.argv[1] if len(sys.argv) > 1 else "todos"
    if alvo in ("sequencia", "todos"):
        render_mermaid("sequencia_b2", SEQUENCIA)
    if alvo in ("dfd", "todos"):
        render_mermaid("dfd_federacao", DFD_FLUXO)
    if alvo in ("arquitetura", "todos"):
        svg_para_png("arquitetura")
