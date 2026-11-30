"""Gera diagramas SVG e PNG autocontidos para relatório e apresentação."""
from pathlib import Path
import html
import math
import fitz

OUT = Path(__file__).parent / "saida"

def svg_start(w, h):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
            '<defs><marker id="a" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#17445a"/></marker></defs>',
            f'<rect width="{w}" height="{h}" fill="white"/>']

def text(x,y,s,size=20,weight="normal",anchor="middle"):
    return f'<text x="{x}" y="{y}" font-family="Arial,sans-serif" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" fill="#17364a">{html.escape(s)}</text>'

def rect(x,y,w,h,fill="#eef6ff",stroke="#315c75",dash=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="2" {dash}/>'

def arrow(x1,y1,x2,y2):
    angle=math.atan2(y2-y1,x2-x1)
    p1=(x2-13*math.cos(angle)+6*math.sin(angle),y2-13*math.sin(angle)-6*math.cos(angle))
    p2=(x2-13*math.cos(angle)-6*math.sin(angle),y2-13*math.sin(angle)+6*math.cos(angle))
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#17445a" stroke-width="2.2"/><polygon points="{x2},{y2} {p1[0]},{p1[1]} {p2[0]},{p2[1]}" fill="#17445a"/>'

def save(name,items):
    path=OUT / (name+'.svg')
    path.write_text(''.join(items)+'</svg>',encoding='utf-8')
    doc=fitz.open(stream=path.read_bytes(),filetype='svg')
    doc[0].get_pixmap(matrix=fitz.Matrix(2,2),alpha=False).save(str(OUT/(name+'.png')))

# A API é um papel simulado pelo curl. A requisição de introspecção vai ao broker.
def sequencia():
    a=svg_start(2000,1250)
    xs=[150,650,1190,1720]
    labels=['Usuário / navegador','Terminal (curl)','Broker kc-portal','IdP idp-univali']
    for x,label in zip(xs,labels):
        a.extend([rect(x-135,25,270,62,'#eeebff','#9471df'),text(x,64,label,22),
                  f'<line x1="{x}" y1="87" x2="{x}" y2="1180" stroke="#9471df" stroke-width="2"/>'])
    steps=[(1,1,'Gerar code_verifier e code_challenge S256'),
           (0,2,'GET /auth (client_id, redirect_uri, state, code_challenge)'),
           (2,0,'Tela: Entrar com a Universidade'),
           (0,3,'GET /auth (broker como cliente portal-broker)'),
           (0,3,'POST login-actions: senha e, se exigido, OTP'),
           (3,0,'Redirect com code para /broker/univali/endpoint'),
           (0,2,'Navegador entrega o code do IdP'),
           (2,3,'Back-channel: troca code por tokens e valida assinatura'),
           (2,2,'Primeiro login: cria ou vincula conta; aplica mappers'),
           (2,0,'Redirect ao callback localhost:9999 com code do broker'),
           (0,1,'Equipe copia o code da barra de endereços'),
           (1,2,'POST /token (code, code_verifier e segredo do cliente)'),
           (2,1,'Access token, ID token e refresh token emitidos pelo broker'),
           (1,2,'GET /userinfo com Bearer access token'),
           (1,2,'POST /token/introspect: curl usa credenciais de api-notas'),
           (2,1,'Resposta: active, aud, roles e claims')]
    for i,(src,dst,label) in enumerate(steps):
        y=130+i*65
        x1,x2=xs[src],xs[dst]
        if src==dst:
            a.append(f'<path d="M{x1} {y} c100 -35 100 35 0 0" fill="none" stroke="#303030" stroke-width="2"/>')
            a.append(arrow(x1+14,y+4,x1,y))
            a.append(text(x1+85,y-22,label,20,'normal','start'))
        else:
            a.append(arrow(x1,y,x2,y))
            a.append(text((x1+x2)/2,y-12,label,20))
        a.append(f'<circle cx="{x1}" cy="{y}" r="17" fill="#303030"/>')
        a.append(f'<text x="{x1}" y="{y+7}" font-family="Arial" font-size="20" text-anchor="middle" fill="white">{i+1}</text>')
    a.append(text(1000,1220,'api-notas é um registro de cliente; o curl simula o servidor de recursos.',20))
    save('sequencia_b2',a)

def dfd():
    a=svg_start(1500,850)
    a.extend([rect(440,75,505,610,'#f7fbff','#b68b17','stroke-dasharray="9 7"'),
              rect(1010,75,450,610,'#f7fbff','#b68b17','stroke-dasharray="9 7"'),
              text(690,110,'TB1 · Domínio do parceiro',24,'bold'),text(1235,110,'TB2 · Domínio da Universidade',24,'bold')])
    boxes=[(30,150,315,90,'E1 Usuário e navegador','senha / OTP'),(30,420,315,90,'E2 Terminal / curl','cliente e papel de API'),
           (535,190,315,115,'P1 Broker · portal','contas, mappers e tokens'),(1080,190,315,115,'P2 IdP · univali','autenticação na origem'),
           (520,455,340,72,'D1 Contas federadas','papéis e vínculos'),(520,550,340,72,'D2 Sessões e eventos','broker'),
           (1065,455,340,72,'D3 Usuários e credenciais','origem'),(1065,550,340,72,'D4 Sessões','origem')]
    for x,y,w,h,l1,l2 in boxes:
        a.extend([rect(x,y,w,h,'#eef6ff' if l1.startswith(('E','P')) else '#fff7e6'),text(x+w/2,y+34,l1,21,'bold'),text(x+w/2,y+62,l2,18)])
    a.append('<path d="M345 170 C 600 25, 975 25, 1120 190" fill="none" stroke="#17445a" stroke-width="2.2"/>')
    a.append(arrow(1109,177,1120,190))
    a.append(text(740,40,'Login na origem: senha e OTP quando exigido',18))
    for x1,y1,x2,y2,lab,lx,ly in [(345,175,535,205,'F1 /auth',440,162),(535,265,345,215,'F2 redirect',440,250),
          (345,430,535,285,'F3 /token + PKCE',420,350),(535,295,345,455,'F4 tokens',445,410),
          (850,225,1080,225,'F5 federação OIDC',965,210),(1080,275,850,275,'F6 code e tokens',965,302),
          (345,490,535,320,'F7 userinfo / introspecção',420,550),
          (690,305,690,455,'',0,0),(745,305,745,550,'',0,0),(1235,305,1235,455,'',0,0),(1300,305,1300,550,'',0,0)]:
        a.append(arrow(x1,y1,x2,y2))
        if lab:a.append(text(lx,ly,lab,17))
    a.append(text(750,750,'api-notas é um registro de cliente; o curl executa o papel do servidor de recursos.',21))
    save('dfd_federacao',a)

if __name__=='__main__':
    sequencia()
    dfd()
