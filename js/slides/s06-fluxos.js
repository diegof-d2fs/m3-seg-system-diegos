import { SlideLayout } from "../layout.js";
import { Bullets, Highlight } from "../kit.js";

export default () => SlideLayout({
  kicker: "Parte B · fluxos com curl",
  title: "Authorization Code com PKCE, à mão",
  content: `
    <div style="display:grid;grid-template-columns:1.35fr .9fr;gap:34px;height:100%">
      <div class="apm-figure apm-figure-light" style="padding:12px">
        <img src="assets/sequencia_b2.png" alt="Diagrama de sequência do login federado da Parte B">
      </div>
      <div class="apm-stack-26" style="justify-content:center">
        ${Bullets({ size: 23, items: [
          "<code>oidc_lab pkce</code> gera verifier e challenge S256",
          "Login no IdP de origem; o code volta à barra de endereços",
          "Troca do code por tokens com verifier e segredo do cliente",
          "<strong>Device Grant</strong> (RFC 8628): authorization_pending e depois os tokens",
        ] })}
        ${Highlight({ children: "O PKCE liga o code ao cliente: pelo navegador só trafega o <strong>hash</strong>, e o verifier nunca é exposto." })}
      </div>
    </div>`,
});
