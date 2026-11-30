"""Executa blocos do comandos_curl.sh no bash (Git Bash) e guarda a evidência.

Cada bloco é executado como foi digitado, com as variáveis do bloco 0 no ambiente.
A saída bruta (com tokens completos) fica fora do repositório; a evidência versionada
recebe a saída mascarada, em texto e em imagem com data e hora da execução.
"""
import html
import os
import shutil
import subprocess
from pathlib import Path

from mascara import mascarar
from navegador import carimbo

TRABALHO3 = Path(__file__).resolve().parents[1]
# No Windows, "bash" sem caminho abre o bash do WSL (System32); usa-se o do Git Bash.
BASH = os.environ.get("BASH_EXE") or shutil.which("bash") or "bash"

TELA = """<!doctype html><html><head><meta charset="utf-8"><style>
body{{margin:0;background:#1b1f24}}
.t{{width:{w}px;background:#0d1117;border:1px solid #30363d;font:15px/1.45 Consolas,'Cascadia Mono',monospace;color:#d1d7e0}}
.h{{background:#21262d;color:#9da7b3;padding:7px 12px;font:13px 'Segoe UI',Arial;display:flex;justify-content:space-between}}
pre{{margin:0;padding:12px 14px;white-space:pre-wrap;word-break:break-all}}
.p{{color:#7ee787}} .c{{color:#e6edf3;font-weight:600}} .k{{color:#8b949e}}
</style></head><body><div class="t"><div class="h"><span>MINGW64 (Git Bash) · ~/trabalho3</span><span>{quando}</span></div><pre>{corpo}</pre></div></body></html>"""


class Terminal:
    def __init__(self, pasta_evidencia, pasta_bruta, navegador, ambiente):
        self.ev = Path(pasta_evidencia)
        self.bruto = Path(pasta_bruta)
        self.ev.mkdir(parents=True, exist_ok=True)
        self.bruto.mkdir(parents=True, exist_ok=True)
        self.nav = navegador
        self.env = {**os.environ, **ambiente}
        self.registros = []

    def rodar(self, nome, comandos, mostrar=None, largura=1180):
        """comandos: lista de linhas bash. Cada linha é ecoada como no prompt."""
        quando = carimbo()
        script = "set -o pipefail 2>/dev/null\n"
        for c in comandos:
            if c.startswith("@"):
                # linha interna: guarda estado entre blocos (o shell interativo manteria as variáveis)
                script += c[1:] + "\n"
            else:
                script += f"printf '\\x1e%s\\n' {sh_quote(c)}\n{c}\n"
        r = subprocess.run([BASH, "-c", script], cwd=self.bruto, env=self.env,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        saida = r.stdout + (r.stderr if r.stderr.strip() else "")
        (self.bruto / f"{nome}.txt").write_text(saida, encoding="utf-8")
        blocos = []
        for parte in saida.split("\x1e")[1:]:
            cmd, _, out = parte.partition("\n")
            blocos.append((cmd, out.rstrip("\n")))
        texto = f"# {quando}\n" + "\n".join(f"$ {c}\n{o}" if o else f"$ {c}" for c, o in blocos)
        texto = mascarar(texto)
        (self.ev / f"{nome}.txt").write_text(texto + "\n", encoding="utf-8")
        self.registros.append({"nome": nome, "quando": quando, "blocos": blocos})
        if self.nav:
            self.imagem(nome, blocos if mostrar is None else [blocos[i] for i in mostrar], quando, largura)
        return blocos

    def imagem(self, nome, blocos, quando, largura=1180):
        corpo = []
        for c, o in blocos:
            corpo.append(f'<span class="p">$</span> <span class="c">{html.escape(mascarar(c))}</span>')
            if o:
                corpo.append(html.escape(mascarar(o)))
        pg = self.nav.browser.new_page(viewport={"width": largura + 2, "height": 200})
        pg.set_content(TELA.format(w=largura, quando=quando, corpo="\n".join(corpo)))
        pg.locator(".t").screenshot(path=str(self.ev / f"{nome}.png"))
        pg.close()


def sh_quote(s):
    return "'" + s.replace("'", "'\"'\"'") + "'"
