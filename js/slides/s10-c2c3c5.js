import { SlideLayout } from "../layout.js";
import { Card, Bullets, Caption } from "../kit.js";

const compact = "padding:22px 26px";

export default () => SlideLayout({
  kicker: "Parte C · code, PKCE e revogação",
  title: "O que o Keycloak recusa e revoga",
  content: `
    <div style="display:grid;grid-template-columns:1fr 1.1fr;gap:34px;height:100%">
      <div class="apm-stack" style="gap:18px;justify-content:center">
        ${Card({ accent: "turquoise", style: compact, title: "C2 · reuso do code", children: Bullets({ size: 22, items: [
          "Reenviar o mesmo code: <code>invalid_grant</code>",
          "E o token já emitido é <strong>revogado</strong> (active false)",
        ] }) })}
        ${Card({ accent: "violet", style: compact, title: "C3 · PKCE", children: Bullets({ size: 22, accent: "violet", items: [
          "verifier errado: <code>PKCE verification failed</code>",
          "sem verifier: a troca também é recusada",
        ] }) })}
        ${Card({ accent: "pink", style: compact, title: "C5 · roubo e revogação", children: Bullets({ size: 22, accent: "pink", items: [
          "O token vale de qualquer sessão (bearer)",
          "Após o <strong>logout</strong>: introspecção false, userinfo 401, refresh invalid_grant",
        ] }) })}
      </div>
      <div style="display:flex;flex-direction:column;gap:10px;min-height:0">
        <div class="apm-figure apm-figure-dark" style="flex:1;padding:8px">
          <img src="assets/c5.png" alt="Experimento C5: token válido de outra sessão e revogado após o logout">
        </div>
        ${Caption({ children: "C5: o token funciona de outra sessão e deixa de valer após o logout back-channel." })}
      </div>
    </div>`,
});
