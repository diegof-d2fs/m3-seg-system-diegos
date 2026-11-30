# Roteiro de Apresentação ao Vivo (15 minutos) — Trabalho M3

- **00:00 – 03:30 (Diego Fonseca da Silva — Arquitetura e Parte A)**:
  - Apresentar a topologia (`idp-univali` :8081, `kc-portal` :8080; o mock :8082 está disponível, mas não foi federado) e fronteiras de confiança.
  - Mostrar nos consoles os usuários, `portal-broker`, `univali` IdP, mappers e explicar minimização LGPD (Art. 6º, III).
- **03:30 – 07:30 (Leonardo Pacheco B Dias — Parte B no Terminal)**:
  - Rodar `B1` (`.well-known` e `/certs`), gerar PKCE (`oidc_lab.py pkce`), autenticar no navegador anônimo como `carla`, trocar o `code` via `curl` e decodificar `AT` e `IDT` mostrando `gestor`, `matricula`, `identity_provider` e `email_verified: false`.
  - Executar `B4` (`/userinfo` e `/token/introspect` como `api-notas`).
- **07:30 – 11:30 (Gustavo Gonçalves Trindade — Parte C e STRIDE)**:
  - Demonstrar `C1` (`adulterar` e `forjar-none` -> `401` / `active: false`), `C2` (reuso de `code` revogando `AT`) e `C5` (`logout` back-channel invalidando introspecção e `userinfo`).
  - Resumir o DFD e as principais ameaças STRIDE testadas vs plausíveis.
- **11:30 – 15:00 (João Victor Rodrigues Santos — Desafio MFA Níveis 1–3)**:
  - Mostrar `ana` (apenas senha) vs `carla` (senha + TOTP via fluxo condicional `browser-mfa-docentes`).
  - Mostrar no token do broker a propagação `acr_origem` (`1` vs `2`).
  - Explicar que os valores de `acr_origem` são específicos do laboratório e não comprovam conformidade com AAL do NIST.
