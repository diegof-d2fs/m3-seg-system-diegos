// Metadados de navegação. NÃO importa slides/index.js (evita import circular).

/** Rótulos dos blocos. Slides consecutivos com a mesma `section` formam um bloco. */
export const SECTION_LABELS = {
  abertura: "Abertura",
  contexto: "Cenário e arquitetura",
  construcao: "Construção da federação",
  fluxos: "Fluxos com curl",
  ataques: "Ataques e defesas",
  mfa: "Desafio MFA",
  fecho: "Fecho",
};

/** Itens do slide "O que veremos". target = número do primeiro slide do bloco. */
export const JOURNEY = [
  { label: "Cenário e arquitetura", sub: "Dois Keycloaks, broker e IdP de origem", accent: "turquoise", target: 3 },
  { label: "Construção da federação", sub: "Realms, mappers, RBAC e LGPD (Parte A)", accent: "violet", target: 5 },
  { label: "Fluxos com curl", sub: "Authorization Code, PKCE e tokens (Parte B)", accent: "pink", target: 6 },
  { label: "Ataques e defesas", sub: "Token, code, audiência, revogação, força bruta (Parte C)", accent: "orange", target: 9 },
  { label: "Desafio MFA", sub: "OTP condicional e garantia no token", accent: "turquoise", target: 12 },
  { label: "Fecho", sub: "STRIDE, conceitos e conclusão", accent: "violet", target: 14 },
];

export const SHORT_ROUTE_HIDDEN = [];
