"""Navegador controlado pelo Playwright para as telas de login do laboratório.

O roteiro usa o navegador apenas para a tela de login. Este módulo abre uma janela
anônima (contexto novo), percorre as telas do broker e do IdP de origem, grava as
requisições como a aba Network do DevTools com "Preserve log" e salva uma captura de
cada tela. O code que chega em http://localhost:9999/callback é lido da URL, como faria
a equipe na barra de endereço.
"""
import base64
import datetime as dt
import hashlib
import hmac
import html
import json
import re
import struct
import time
from pathlib import Path

from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

from mascara import mascarar

CALLBACK = "http://localhost:9999/callback"


def totp(segredo_b32, instante=None, passo=30, digitos=6):
    """RFC 6238 com HMAC-SHA1, 30 s e 6 dígitos (política OTP padrão do Keycloak)."""
    chave = base64.b32decode(segredo_b32.replace(" ", "").upper() + "=" * (-len(segredo_b32.replace(" ", "")) % 8))
    contador = int((instante or time.time()) // passo)
    h = hmac.new(chave, struct.pack(">Q", contador), hashlib.sha1).digest()
    o = h[-1] & 0x0F
    return str((struct.unpack(">I", h[o:o + 4])[0] & 0x7FFFFFFF) % 10 ** digitos).zfill(digitos)


def agora():
    return dt.datetime.now().astimezone()


def carimbo(t=None):
    t = t or agora()
    return t.strftime("%d/%m/%Y %H:%M:%S") + " (UTC" + t.strftime("%z")[:3] + ")"


MOLDURA = """<!doctype html><html><head><meta charset="utf-8"><style>
body{{margin:0;background:#dfe3e8;font:14px 'Segoe UI',Arial,sans-serif}}
.win{{margin:0;border:1px solid #9aa4b1;background:#fff}}
.bar{{display:flex;align-items:center;gap:10px;background:#eef1f4;padding:8px 12px;border-bottom:1px solid #c7ced6}}
.dots span{{display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:5px;background:#c9ced6}}
.url{{flex:1;background:#fff;border:1px solid #c7ced6;border-radius:14px;padding:5px 14px;font:13px Consolas,monospace;color:#1f2933;word-break:break-all}}
.tag{{font-size:12px;color:#334;background:#fff7d6;border:1px solid #e3c76a;border-radius:6px;padding:3px 8px;white-space:nowrap}}
img{{display:block;width:100%}}
</style></head><body><div class="win"><div class="bar"><div class="dots"><span></span><span></span><span></span></div>
<div class="url">{url}</div><div class="tag">{rotulo} · {quando}</div></div><img src="data:image/png;base64,{img}"></div></body></html>"""


class Navegador:
    def __init__(self, pasta, largura=1280, altura=800):
        self.pasta = Path(pasta)
        self.pasta.mkdir(parents=True, exist_ok=True)
        self.largura, self.altura = largura, altura
        self.passos_otp = {}  # usuario -> última janela TOTP consumida (evita replay entre sessões)
        self._pw = sync_playwright().start()
        self.browser = self._pw.chromium.launch()

    def fechar(self):
        self.browser.close()
        self._pw.stop()

    def emoldurar(self, png_bytes, url, nome, rotulo="Navegador anônimo"):
        """Desenha a barra de endereço (URL real, segredos mascarados) e o horário da captura."""
        pg = self.browser.new_page(viewport={"width": self.largura, "height": 200})
        pg.set_content(MOLDURA.format(url=html.escape(mascarar(url)), rotulo=html.escape(rotulo),
                                      quando=carimbo(), img=base64.b64encode(png_bytes).decode()))
        destino = self.pasta / f"{nome}.png"
        pg.locator(".win").screenshot(path=str(destino))
        pg.close()
        return destino

    def callback(self, url, nome):
        """Tela de retorno: nada escuta em localhost:9999, o navegador mostra erro de conexão
        e o code fica na barra de endereço."""
        from urllib.parse import urlsplit, parse_qsl
        linhas = "".join(f"<tr><td>{html.escape(k)}</td><td>{html.escape(mascarar(k + '=' + v).split('=', 1)[1])}</td></tr>"
                         for k, v in parse_qsl(urlsplit(url).query))
        pg = self.browser.new_page(viewport={"width": self.largura, "height": 520})
        pg.set_content(f"""<html><body style="margin:0;font:15px 'Segoe UI',Arial;color:#202124">
          <div style="padding:60px 120px"><div style="font-size:44px;color:#9aa0a6">&#9785;</div>
          <h2 style="font-weight:400;font-size:26px;margin:18px 0 8px">This site can't be reached</h2>
          <p><b>localhost</b> refused to connect.</p><p style="color:#5f6368;font-size:13px">ERR_CONNECTION_REFUSED</p>
          <p style="margin-top:28px;color:#5f6368">Parâmetros recebidos na URL de retorno (redirect_uri):</p>
          <table style="font:14px Consolas,monospace;border-collapse:collapse">{linhas}</table></div></body></html>""")
        for td in pg.locator("td").all():
            td.evaluate("e=>e.style.padding='3px 18px 3px 0'")
        png = pg.screenshot(full_page=True)
        pg.close()
        return self.emoldurar(png, url, nome)

    def sessao(self, nome, **kwargs):
        return Sessao(self, nome, **kwargs)


class Sessao:
    """Uma janela anônima: contexto novo, sem cookies de execuções anteriores."""

    def __init__(self, nav, nome, otp_segredos=None, vincular=None, retorno=CALLBACK):
        self.nav = nav
        self.nome = nome
        self.retorno = retorno  # endereço de retorno observado (C6 usa o do atacante)
        self.ctx = nav.browser.new_context(viewport={"width": nav.largura, "height": nav.altura},
                                           locale="en-US")
        self.page = self.ctx.new_page()
        self.requisicoes = []
        self.callback = None
        self.n = 0
        self.otp_segredos = otp_segredos if otp_segredos is not None else {}
        self.vincular = vincular
        self.page.on("request", self._req)
        self.page.on("response", self._resp)

    def _req(self, r):
        if r.url.startswith(self.retorno) and self.callback is None:
            self.callback = r.url
        if r.resource_type in ("document",) or r.method == "POST":
            self.requisicoes.append({"t": time.time(), "metodo": r.method, "url": r.url,
                                     "status": None, "location": None})

    def _resp(self, r):
        for item in reversed(self.requisicoes):
            if item["url"] == r.url and item["status"] is None:
                item["status"] = r.status
                item["location"] = r.headers.get("location")
                break

    def foto(self, rotulo, url=None):
        self.n += 1
        png = self.page.screenshot()
        return self.nav.emoldurar(png, url or self.page.url, f"{self.nome}_{self.n:02d}_{rotulo}")

    def abrir(self, url, rotulo="inicio"):
        try:
            self.page.goto(url, wait_until="load")
        except Exception:
            pass
        self.foto(rotulo)

    def login_federado(self, usuario, senha, idp_botao="#social-univali", max_passos=10,
                       aprovar_consentimento=True, otp_errado=False):
        """Percorre as telas até o callback (ou a tela final do fluxo de dispositivo)."""
        p = self.page
        if p.locator(idp_botao).count():
            p.click(idp_botao)
            p.wait_for_load_state("load")
        for _ in range(max_passos):
            if self.callback:
                break
            texto = p.inner_text("body") if p.url.startswith("http") else ""
            if p.locator("#kc-totp-secret-key").count() or p.locator("#totp").count():
                self.foto("configurar_otp")
                if p.locator("#mode-manual").count():
                    p.click("#mode-manual")
                    p.wait_for_load_state("load")
                segredo = p.inner_text("#kc-totp-secret-key").strip()
                self.otp_segredos[usuario] = segredo
                self.foto("otp_chave_manual")
                p.fill("#totp", totp(segredo))
                if p.locator("#userLabel").count():
                    p.fill("#userLabel", "autenticador-" + usuario)
                p.click("#saveTOTPBtn")
                p.wait_for_load_state("load")
                continue
            if p.locator("#otp").count():
                self.foto("pede_otp")
                if otp_errado:
                    codigo = "000000"
                else:
                    # Um código TOTP só vale uma vez por janela de 30 s. Se o passo atual já foi
                    # consumido (ex.: na configuração logo antes), espera a próxima janela.
                    passos = self.nav.passos_otp
                    agora_s = time.time()
                    if int(agora_s // 30) == passos.get(usuario, -1):
                        time.sleep(30 - (agora_s % 30) + 0.5)
                    passos[usuario] = int(time.time() // 30)
                    codigo = totp(self.otp_segredos[usuario])
                p.fill("#otp", codigo)
                p.click("#kc-login")
                p.wait_for_load_state("load")
                otp_errado = False
                continue
            if p.locator("#username").count() and p.locator("#password").count():
                self.foto("login_" + ("idp" if "8081" in p.url else "pagina"))
                p.fill("#username", usuario)
                p.fill("#password", senha)
                p.click("#kc-login")
                p.wait_for_load_state("load")
                continue
            if p.locator("#password").count() and not p.locator("#username").count():
                self.foto("reautenticar")
                p.fill("#password", senha)
                p.click("#kc-login")
                p.wait_for_load_state("load")
                continue
            if "Account already exists" in texto or p.locator("#linkAccount").count():
                self.foto("conta_ja_existe")
                if self.vincular == "parar" or not p.locator("#linkAccount").count():
                    break
                p.click("#linkAccount")
                p.wait_for_load_state("load")
                continue
            if p.locator("input[name=accept], #kc-login[name=accept]").count() or "Grant Access" in texto \
                    or "Do you grant these access privileges" in texto:
                self.foto("consentimento")
                if not aprovar_consentimento:
                    break
                p.click("#kc-login")
                p.wait_for_load_state("load")
                continue
            if p.locator("#kc-update-profile-form, #kc-register-form").count():
                self.foto("revisar_perfil")
                p.click("input[type=submit], button[type=submit]")
                p.wait_for_load_state("load")
                continue
            self.foto("tela")
            break
        if self.callback:
            try:
                p.wait_for_load_state("load", timeout=3000)
            except PWTimeout:
                pass
            self.n += 1
            self.nav.callback(self.callback, f"{self.nome}_{self.n:02d}_callback_com_code")
        return self.callback

    def code(self):
        if not self.callback:
            return None
        m = re.search(r"[?&]code=([^&]+)", self.callback)
        return m.group(1) if m else None

    def salvar_requisicoes(self):
        destino = self.nav.pasta / f"{self.nome}_requisicoes.json"
        destino.write_text(json.dumps([{**r, "url": mascarar(r["url"]),
                                        "location": mascarar(r["location"] or "")}
                                       for r in self.requisicoes], indent=1, ensure_ascii=False),
                           encoding="utf-8")
        return destino

    def fechar(self):
        self.salvar_requisicoes()
        self.ctx.close()
