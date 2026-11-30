import capa from "./s01-capa.js?v=1";
import sumario from "./s02-sumario.js?v=1";
import cenario from "./s03-cenario.js?v=1";
import arquitetura from "./s04-arquitetura.js?v=1";
import partea from "./s05-partea.js?v=1";
import fluxos from "./s06-fluxos.js?v=1";
import token from "./s07-token.js?v=1";
import introspeccao from "./s08-introspeccao.js?v=1";
import c1 from "./s09-c1.js?v=1";
import c2c3c5 from "./s10-c2c3c5.js?v=1";
import c6c7 from "./s11-c6c7.js?v=1";
import mfa12 from "./s12-mfa12.js?v=1";
import mfa3 from "./s13-mfa3.js?v=1";
import stride from "./s14-stride.js?v=1";
import obrigado from "./s15-obrigado.js?v=1";

/** @typedef {{ id:number, title:string, render:() => string, section:string, optional?:boolean }} SlideDef */

const ORDER = [
  { title: "Capa", render: capa, section: "abertura" },
  { title: "O que veremos", render: sumario, section: "abertura" },
  { title: "Cenário da federação", render: cenario, section: "contexto" },
  { title: "Arquitetura do laboratório", render: arquitetura, section: "contexto" },
  { title: "Parte A · Construção da federação", render: partea, section: "construcao" },
  { title: "Parte B · Authorization Code + PKCE", render: fluxos, section: "fluxos" },
  { title: "Token decodificado e RBAC", render: token, section: "fluxos" },
  { title: "Userinfo, introspecção e perguntas", render: introspeccao, section: "fluxos" },
  { title: "C1 · Decodificar não é validar", render: c1, section: "ataques" },
  { title: "C2, C3 e C5 · code, PKCE e revogação", render: c2c3c5, section: "ataques" },
  { title: "C6 e C7 · redirect e força bruta", render: c6c7, section: "ataques" },
  { title: "MFA · níveis 1 e 2", render: mfa12, section: "mfa" },
  { title: "MFA · nível 3 e o token", render: mfa3, section: "mfa" },
  { title: "STRIDE e conceitos da disciplina", render: stride, section: "fecho" },
  { title: "Conclusão e obrigado", render: obrigado, section: "fecho" },
];

/** @type {SlideDef[]} */
export const SLIDES = ORDER.map((s, i) => ({ ...s, id: i + 1 }));
