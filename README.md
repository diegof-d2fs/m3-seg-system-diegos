# Federação de Credenciais com Keycloak — Trabalho 3

Trabalho 3 de **Segurança de Sistemas Computacionais** (UNIVALI, Escola Politécnica, Ciência da Computação, 2026/2). Federação de credenciais entre dois Keycloak 26.8.2 com **OAuth 2.0 / OpenID Connect**: identity brokering, Authorization Code + PKCE, Device Grant, JWT, RBAC federado, ataques e defesas e o desafio de MFA.

**Equipe:** Diego Fonseca da Silva · Leonardo Pacheco B Dias · Gustavo Gonçalves Trindade · João Victor Rodrigues Santos
**Professor:** Ramicés dos Santos Silva

## Apresentação (GitHub Pages)

- **Slides:** https://diegof-d2fs.github.io/m3-seg-system-diegos/

Deck estático em HTML + CSS + JavaScript puro (ES modules), sem build e sem framework, publicado direto pelo GitHub Pages. Teclas: `←`/`→` navega, `S` abre o sumário, `F` tela cheia. As figuras abrem ampliadas ao clique. Deep link por `#slide-N`.

## Conteúdo do repositório

| Caminho | O que é |
| --- | --- |
| `index.html`, `css/`, `js/`, `assets/` | Apresentação (slides) |
| `relatorio/M3_Relatorio_Final_diego_e_equipe.pdf` | Relatório final em PDF |
| `trabalho3/docker-compose.yml` | Orquestração local dos dois Keycloaks (e do IdP alternativo, perfil opcional) |
| `trabalho3/comandos_curl.sh` | Comandos da equipe, bloco a bloco, com os segredos substituídos por marcadores |
| `trabalho3/ferramentas/oidc_lab.py` | PKCE, extração de campos JSON e manipulação controlada de JWT |
| `trabalho3/configuracao/` | Scripts que montam os realms pela API administrativa (Parte A, experimentos, MFA, exportação) |
| `trabalho3/automacao/` | Coleta das evidências de terminal e de navegador, com mascaramento de segredos |
| `trabalho3/diagramas/` | Fontes e saída dos diagramas (arquitetura, sequência e DFD) |
| `trabalho3/evidencias/` | Capturas e extratos de terminal, navegador, console e eventos |
| `trabalho3/entrega/realms/` | Exportação dos dois realms (clientes, papéis e grupos), com segredos mascarados |
| `trabalho3/LEIA-ME.md` | Guia rápido de execução local |
| `trabalho3/ROTEIRO_APRESENTACAO_15MIN.md` | Roteiro cronometrado da demonstração ao vivo |

Base do Trabalho 2: https://github.com/diegof-d2fs/m2-seg-system-diegos

## Reproduzir o laboratório

Pré-requisitos e passos detalhados estão em `trabalho3/LEIA-ME.md`. Em resumo, a partir de `trabalho3/`:

```bash
cp .env.example .env            # defina as senhas de admin
docker compose up -d            # sobe os dois Keycloaks
python configuracao/parte_a.py  # monta realms, clientes, mappers e federação (Parte A)
```

Os comandos das Partes B e C ficam em `comandos_curl.sh`, para copiar bloco a bloco no Git Bash.

## Segurança

Nenhum segredo de cliente, senha ou token real é versionado. As senhas ficam em `.env` (fora do Git), os segredos de cliente em um arquivo local, e as evidências trazem apenas os quatro primeiros caracteres de valores sensíveis. As técnicas do roteiro só podem ser usadas contra o ambiente local da própria equipe.

## Rodar os slides localmente

ES modules e `fetch` não funcionam via `file://`. Use um servidor estático na raiz:

```bash
python -m http.server 8000
# abra http://localhost:8000/
```

Settings → Pages → Deploy from a branch → `main` / `(root)`. O arquivo `.nojekyll` desliga o Jekyll.
