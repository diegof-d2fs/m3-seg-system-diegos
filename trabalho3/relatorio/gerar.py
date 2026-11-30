# -*- coding: utf-8 -*-
"""Gera o relatório do Trabalho 3 em DOCX, no padrão ABNT dos trabalhos anteriores.

Reaproveita as convenções do relatório da M2: Times New Roman 12, margens 3/2/3/2,
capa, resumo, quadro de participação, listas de figuras e quadros, sumário com campos,
quadros com fonte e figuras legendadas. O conteúdo vem de texto.py.
"""
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION_START
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image

import texto as T

ALTURA_MAX = 19.5  # cm; figuras mais altas que isto são limitadas pela altura (cabem na página)

RAIZ = Path(__file__).resolve().parents[1]
DIAG = RAIZ / "diagramas" / "saida"
EVID = RAIZ / "evidencias"
FONT = "Times New Roman"
WIDTH = 16
REPO = "https://github.com/diegof-d2fs/m3-seg-system-diegos"


def xml(tag, **attrs):
    el = OxmlElement(tag)
    for k, v in attrs.items():
        el.set(qn("w:" + k), str(v))
    return el


def font(obj, name, size=None, bold=None):
    obj.font.name = name
    obj.font.color.rgb = RGBColor.from_string("000000")
    if size is not None:
        obj.font.size = Pt(size)
    if bold is not None:
        obj.font.bold = bold
    rpr = obj._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = xml("w:rFonts")
        rpr.insert(0, rfonts)
    for a in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        rfonts.attrib.pop(qn("w:" + a), None)
    for a in ("ascii", "hAnsi", "eastAsia", "cs"):
        rfonts.set(qn("w:" + a), name)


def runs(p, content, *, bold=False):
    for piece in re.split(r"(\*\*[^*]+\*\*|et al\.|In:|\[S\. l\.\])", str(content)):
        if not piece:
            continue
        r = p.add_run(piece[2:-2] if piece.startswith("**") else piece)
        if bold or piece.startswith("**"):
            r.bold = True
        if piece in ("et al.", "In:", "[S. l.]"):
            r.italic = True


def field(p, instr, cached):
    b = p.add_run()._r
    b.append(xml("w:fldChar", fldCharType="begin"))
    it = xml("w:instrText")
    it.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    it.text = " " + instr + " "
    b.append(it)
    b.append(xml("w:fldChar", fldCharType="separate"))
    p.add_run(str(cached))
    p.add_run()._r.append(xml("w:fldChar", fldCharType="end"))


class Report:
    def __init__(self):
        self.doc = Document()
        cp = self.doc.core_properties
        cp.title = "Federação de credenciais com Keycloak"
        cp.author = "; ".join(T.AUTHORS)
        cp.subject = "Segurança de Sistemas Computacionais | UNIVALI"
        self.quadros = []
        self.figures = []
        self.toc = []
        self.qn = 0
        self.fn = 0
        self.bn = 0
        self.set_styles()
        self.geom(self.doc.sections[0])

    def geom(self, s):
        s.page_width, s.page_height = Cm(21), Cm(29.7)
        s.left_margin, s.right_margin = Cm(3), Cm(2)
        s.top_margin, s.bottom_margin = Cm(3), Cm(2)
        s.header_distance, s.footer_distance = Cm(1.9), Cm(1.1)

    def style(self, name, size, align, space, line, indent=0, base="Normal", bold=False):
        styles = self.doc.styles
        s = styles[name] if name in styles else styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        if name != "Normal":
            s.base_style = styles[base]
        font(s, FONT, size, bold)
        pf = s.paragraph_format
        pf.alignment = align
        pf.space_before = Pt(space[0])
        pf.space_after = Pt(space[1])
        pf.line_spacing = Pt(line)
        pf.first_line_indent = Cm(indent)
        pf.widow_control = True
        return s

    def set_styles(self):
        a = WD_ALIGN_PARAGRAPH
        self.style("Normal", 12, a.JUSTIFY, (0, 0), 20.7, 1.25)
        self.style("Heading 1", 14, a.LEFT, (0, 10), 18, bold=True)
        self.style("Heading 2", 12.5, a.LEFT, (14, 6), 16, bold=True)
        self.style("Heading 3", 12, a.LEFT, (10, 4), 14.4, bold=True)
        self.style("Capa", 14, a.CENTER, (0, 0), 16.1)
        self.style("Title", 14, a.CENTER, (0, 0), 16.1, bold=True)
        self.style("Legenda M3", 11, a.LEFT, (6, 2), 13)
        self.style("Fonte M3", 10, a.LEFT, (2, 8), 11.5)
        self.style("Celula M3", 10.5, a.LEFT, (0, 0), 12.1)
        self.style("Indice M3", 11, a.LEFT, (0, 0), 12.6)
        self.style("Ref M3", 12, a.LEFT, (0, 12), 13.8)
        self.style("Pergunta M3", 12, a.JUSTIFY, (0, 3), 20.7, 1.25)
        for n in ("Heading 1", "Heading 2", "Heading 3", "Legenda M3"):
            self.doc.styles[n].paragraph_format.keep_with_next = True
        # Remove bordas herdadas do modelo padrão do Word, inclusive as linhas azuis do título.
        for style in self.doc.styles:
            ppr = style.element.find(qn("w:pPr"))
            if ppr is not None:
                for border in ppr.findall(qn("w:pBdr")):
                    ppr.remove(border)
        self.doc.styles["Indice M3"].paragraph_format.tab_stops.add_tab_stop(
            Cm(15.92), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)

    # ---------------------------------------------------------------- blocos
    def p(self, text, style="Normal"):
        pp = self.doc.add_paragraph(style=style)
        runs(pp, text)
        return pp

    def paras(self, text):
        for blk in re.split(r"\n\s*\n", text.strip()):
            if blk.strip():
                self.p(" ".join(blk.split()))

    def bookmark(self, p, key):
        self.bn += 1
        p._p.insert(1 if p._p.pPr is not None else 0, xml("w:bookmarkStart", id=self.bn, name=key))
        p._p.append(xml("w:bookmarkEnd", id=self.bn))

    def heading(self, text, level=1, *, key=None, listed=False, page=False, center=False):
        p = self.p(text, "Title" if center else f"Heading {level}")
        p.paragraph_format.page_break_before = page
        if center:
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(14)
        if key:
            self.bookmark(p, key)
        if listed:
            self.toc.append((key, text, level))
        return p

    def chapter(self, num, title, *, page=True):
        return self.heading(f"{num} {title}", key=f"cap{num}", listed=True, page=page)

    def sub(self, num, title):
        return self.heading(f"{num} {title}", 2, key=f"s{num.replace('.', '_')}", listed=True)

    def table(self, headers, rows, widths, *, center=(), source=None, compact=False):
        t = self.doc.add_table(rows=1, cols=len(headers))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        pr = t._tbl.tblPr
        borders = xml("w:tblBorders")
        for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
            borders.append(xml("w:" + side, val="single", sz="6", color="777777"))
        pr.append(borders)
        pad = xml("w:tblCellMar")
        for side, val in (("top", 54 if compact else 72), ("bottom", 54 if compact else 72),
                          ("left", 40 if compact else 72), ("right", 40 if compact else 72)):
            pad.append(xml("w:" + side, w=val, type="dxa"))
        pr.append(pad)
        rows = list(rows)
        for i, vals in enumerate([headers] + rows):
            row = t.rows[0] if i == 0 else t.add_row()
            trpr = row._tr.get_or_add_trPr()
            trpr.append(xml("w:cantSplit"))
            if i == 0:
                trpr.append(xml("w:tblHeader", val="1"))
            for j, (c, v, w) in enumerate(zip(row.cells, vals, widths)):
                c.width = Cm(w * WIDTH / sum(widths))
                c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                para = c.paragraphs[0]
                para.style = "Celula M3"
                if j in center:
                    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                if i == 0:
                    c._tc.get_or_add_tcPr().append(xml("w:shd", fill="E7E6E6"))
                runs(para, v, bold=i == 0)
        for col, w in zip(t.columns, widths):
            col.width = Cm(w * WIDTH / sum(widths))
        if source:
            self.p("Fonte: " + source, "Fonte M3")
        return t

    def quadro(self, title, headers, rows, widths, *, source="elaboração própria.", **kw):
        self.qn += 1
        key = f"qua{self.qn}"
        label = f"Quadro {self.qn} – {title}"
        p = self.p(label, "Legenda M3")
        self.bookmark(p, key)
        self.quadros.append((key, label, 1))
        self.table(headers, rows, widths, source=source, **kw)

    def figura(self, title, path, source="elaboração própria.", width=WIDTH):
        if not Path(path).exists():
            self.p(f"[figura ausente: {path}]", "Fonte M3")
            return
        self.fn += 1
        key = f"fig{self.fn}"
        label = f"Figura {self.fn} – {title}"
        p = self.p(label, "Legenda M3")
        self.bookmark(p, key)
        self.figures.append((key, label, 1))
        pic = self.doc.add_paragraph(style="Fonte M3")
        pic.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pic.paragraph_format.space_before = Pt(0)
        pic.paragraph_format.space_after = Pt(1)
        pic.paragraph_format.line_spacing = 1.0  # evita que o espaçamento exato recorte a imagem
        pic.paragraph_format.keep_with_next = True
        w, h = Image.open(path).size
        if width * h / w > ALTURA_MAX:
            pic.add_run().add_picture(str(path), height=Cm(ALTURA_MAX))
        else:
            pic.add_run().add_picture(str(path), width=Cm(width))
        self.p("Fonte: " + source, "Fonte M3")

    def codigo(self, text):
        p = self.p(text, "Fonte M3")
        font(p.runs[0] if p.runs else p.add_run(text), "Consolas", 9.5)
        return p

    # ---------------------------------------------------------------- capa
    def front(self):
        p = self.p("UNIVERSIDADE DO VALE DO ITAJAÍ\nESCOLA POLITÉCNICA\nCURSO DE CIÊNCIA DA COMPUTAÇÃO", "Capa")
        p.runs[0].bold = True
        p.paragraph_format.space_after = Pt(16)
        p = self.p("Segurança de Sistemas Computacionais", "Capa")
        p.paragraph_format.space_after = Pt(62)
        p = self.p("\n".join(T.AUTHORS), "Capa")
        p.paragraph_format.space_after = Pt(78)
        p = self.p("FEDERAÇÃO DE CREDENCIAIS COM KEYCLOAK (OAUTH 2.0 / OPENID CONNECT)", "Title")
        p.paragraph_format.space_after = Pt(12)
        p = self.p("TRABALHO 3", "Capa")
        p.paragraph_format.space_after = Pt(8)
        p = self.p("Relatório técnico do laboratório de identity brokering, PKCE, JWT e MFA", "Capa")
        p.paragraph_format.space_after = Pt(84)
        p = self.p("Professor Ramicés dos Santos Silva", "Capa")
        p.paragraph_format.space_after = Pt(92)
        p = self.p("Itajaí (SC)", "Capa")
        p.paragraph_format.space_after = Pt(8)
        self.p("Novembro de 2026", "Capa")

        self.heading("RESUMO", page=True, center=True)
        rp = self.p(T.RESUMO.strip())
        rp.paragraph_format.first_line_indent = Pt(0)
        kp = self.p("**Palavras-chave:** " + T.PALAVRAS)
        kp.paragraph_format.first_line_indent = Pt(0)
        kp.paragraph_format.space_before = Pt(11)

        self.heading("QUADRO DE PARTICIPAÇÃO", page=True, center=True)
        self.table(("Integrante", "Parte liderada", "Contribuição"),
                   [(a, b, c) for a, b, c in T.PARTICIPACAO], (4.2, 2.6, 9.2))
        self.p("A distribuição acima orienta a liderança de cada parte. Todos os integrantes participaram "
               "da montagem e sabem explicar o laboratório inteiro.")

        self.anchors = {}
        for key, title, quebra in (("figures", "LISTA DE FIGURAS", True),
                                   ("quadros", "LISTA DE QUADROS", False),
                                   ("toc", "SUMÁRIO", True)):
            self.heading(title, page=quebra, center=True)
            self.anchors[key] = self.p("", style="Indice M3")

    def index(self):
        for name, entries in (("figures", self.figures), ("quadros", self.quadros), ("toc", self.toc)):
            anchor = self.anchors[name]
            for key, label, level in entries:
                p = anchor.insert_paragraph_before(style="Indice M3")
                if level > 1:
                    p.paragraph_format.left_indent = Cm(.6)
                runs(p, label)
                p.add_run("\t")
                field(p, f"PAGEREF {key} \\h", "")
            anchor._p.getparent().remove(anchor._p)
        self.doc.settings.element.append(xml("w:updateFields", val="true"))

    # ---------------------------------------------------------------- corpo
    def build(self, out):
        self.front()

        self.chapter(1, "INTRODUÇÃO", page=True)
        self.paras(T.INTRO)

        self.chapter(2, "FUNDAMENTAÇÃO TEÓRICA")
        for head, body in T.THEORY:
            self.heading(head, 2)
            self.paras(body)

        self.chapter(3, "AMBIENTE")
        self.paras(T.AMBIENTE)
        self.figura("Arquitetura do laboratório e fronteiras de confiança", DIAG / "arquitetura.png")
        self.quadro("Claims federados e justificativa pela necessidade (LGPD)",
                    ("Claim", "Decisão", "Justificativa"),
                    T.CLAIMS_LGPD and [(a, b, c) for a, b, c in T.CLAIMS_LGPD], (3.3, 2.6, 10.1),
                    source="elaboração própria, com base em Brasil (2018).")

        self.chapter(4, "PARTE A: CONSTRUÇÃO DA FEDERAÇÃO")
        self.paras(T.PARTE_A)
        self.figura("Mapeadores do provedor federado no broker", EVID / "console" / "broker_a5_idp_mappers.png",
                    source="captura do console administrativo do Keycloak.", width=13)

        self.chapter(5, "PARTE B: FLUXOS COM CURL")
        self.paras(T.PARTE_B)
        self.figura("Diagrama de sequência do login federado (Parte B)", DIAG / "sequencia_b2.png")
        self.quadro("Requisições observadas no navegador durante o B2",
                    ("Nº", "Método", "Rota", "Sentido", "O que acontece"),
                    [(a, b, c, d, e) for a, b, c, d, e in T.REQUISICOES_B2], (1, 1.6, 4.2, 3, 6.2),
                    center=(0,), source="aba de rede do navegador (DevTools), execução local.")
        self.figura("Access token de carla decodificado, com papel gestor e matricula",
                    EVID / "terminal" / "fig_token_carla.png",
                    source="saída de oidc_lab.py decodificar, claims selecionados; kid abreviado.", width=15)
        self.figura("Userinfo e introspecção do token (B4)",
                    EVID / "terminal" / "b4_userinfo_introspeccao.png",
                    source="saída do terminal, valores sensíveis mascarados.", width=14.5)
        self.heading("5.1 Perguntas obrigatórias da Parte B", 2, key="s5_1", listed=True)
        for pid, titulo, resp in T.PERGUNTAS_B:
            self.p(f"**{pid} – {titulo}**", "Pergunta M3")
            self.paras(resp)

        self.chapter(6, "PARTE C: ATAQUES E DEFESAS")
        self.paras(T.PARTE_C_INTRO)
        figuras_c = {"C1": (EVID / "terminal" / "c1_decodificar_nao_e_validar.png",
                            "Token adulterado e alg none recusados; introspecção active false (C1)"),
                     "C5": (EVID / "terminal" / "c5_roubo_revogacao.png",
                            "Token válido de outra sessão e revogado após o logout (C5)")}
        for i, (cid, titulo, classe, stride, obj, resp, defesa, afrouxa, residual) in enumerate(T.PARTE_C, 1):
            self.heading(f"6.{i} {cid} – {titulo}", 2, key=f"s6_{i}", listed=(i == 1))
            self.p(f"**Objetivo.** {obj}")
            self.p(f"**Resposta obtida.** {resp}")
            self.p(f"**Mecanismo de defesa.** {defesa}")
            self.p(f"**Ao afrouxar a defesa.** {afrouxa}")
            self.p(f"**Classificação.** {classe}. STRIDE e propriedade: {stride}.")
            self.p(f"**Risco residual.** {residual}")
            if cid in figuras_c:
                path, leg = figuras_c[cid]
                self.figura(leg, path, source="saída do terminal, valores sensíveis mascarados.", width=14.5)

        self.chapter(7, "DESAFIO: IMPLEMENTAÇÃO DE MFA")
        self.paras(T.MFA)
        self.figura("Provedor de origem pede o OTP após a senha para a docente (nível 1 e 2)",
                    EVID / "navegador" / "mfa_carla_03_pede_otp.png",
                    source="janela anônima, captura com data e hora.", width=12.5)
        self.figura("Token de carla após MFA: acr do broker 1 e acr_origem 2",
                    EVID / "terminal" / "mfa_carla_troca.png",
                    source="saída do terminal, valores sensíveis mascarados.", width=14.5)

        self.chapter(8, "CONCEITOS DA DISCIPLINA E MODELO STRIDE")
        self.p("O Quadro " + str(self.qn + 1) + " relaciona cada conceito das Unidades 1 a 4 com o ponto do "
               "laboratório em que ele aparece. O Quadro " + str(self.qn + 2) + " apresenta o modelo de ameaças "
               "do fluxo federado, com uma ameaça por categoria STRIDE, indicando quais foram testadas na Parte C "
               "e quais permanecem plausíveis.")
        self.p("No DFD, TB1 identifica o domínio do parceiro e TB2 o domínio da Universidade, como na Figura 1. O curl simula os papéis de cliente e servidor de recursos.")
        self.figura("DFD do login federado e fronteiras de confiança", DIAG / "dfd_federacao.png")
        self.quadro("Conceitos da disciplina no laboratório", ("Conceito (unidade)", "Onde aparece"),
                    [(a, b) for a, b in T.CONCEITOS], (5.6, 10.4))
        self.quadro("Modelo de ameaças STRIDE do fluxo federado",
                    ("Categoria", "Agente", "Ação", "Elemento", "Fraqueza", "Impacto", "Situação"),
                    [(a, b, c, d, e, f, g) for a, b, c, d, e, f, g in T.STRIDE_MODELO],
                    (2.1, 1.7, 2.6, 1.9, 2.3, 2.1, 3.3), compact=True,
                    source="elaboração própria, no formato do Trabalho 2.")

        self.chapter(9, "CONCLUSÃO")
        self.paras(T.CONCLUSAO)

        self.heading("DECLARAÇÃO DE USO DE FERRAMENTAS DE IA", page=False, center=True, key="ia", listed=True)
        self.paras(T.IA)

        self.heading("REFERÊNCIAS", page=True, center=True, key="refs", listed=True)
        for ref in T.BIB:
            p = self.p(ref, "Ref M3")
            p.paragraph_format.keep_together = True

        self.heading("APÊNDICE A – ARTEFATOS E REPRODUÇÃO", page=True, center=True, key="apa", listed=True)
        self.paras(
            "O repositório " + REPO + " contém a pasta trabalho3/ com o docker-compose usado, o arquivo de "
            "comandos da equipe com os segredos substituídos por marcadores, a ferramenta oidc_lab.py, os scripts "
            "de configuração e de coleta de evidências, os diagramas e as capturas. A exportação dos dois realms, "
            "com clientes, papéis e grupos e com os segredos mascarados, está em entrega/realms. As evidências "
            "de terminal e de navegador, com data e hora, estão em trabalho3/evidencias.")
        self.codigo("docker images --digests | grep keycloak")
        self.codigo("quay.io/keycloak/keycloak  26.8.2  sha256:7e66a96e4739...eaba38b3")

        self.index()
        self.doc.save(out)
        print("relatório salvo em", out)
        print(f"figuras: {self.fn}, quadros: {self.qn}")


if __name__ == "__main__":
    Report().build(str(RAIZ / "relatorio" / "M3_Relatorio_Final_diego_e_equipe.docx"))
