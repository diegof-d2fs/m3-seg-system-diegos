import { SlideLayout } from "../layout.js";
import { Bullets, Highlight, Caption } from "../kit.js";

export default () => SlideLayout({
  kicker: "Parte C · C1 · decodificar não é validar",
  title: "Token adulterado e alg none recusados",
  content: `
    <div style="display:grid;grid-template-columns:1.3fr .9fr;gap:34px;height:100%">
      <div style="display:flex;flex-direction:column;gap:10px;min-height:0">
        <div class="apm-figure apm-figure-dark" style="flex:1;padding:8px">
          <img src="assets/c1.png" alt="Experimento C1: token adulterado e alg none recusados">
        </div>
        ${Caption({ children: "O decodificador exibe gestor forjado; userinfo responde 401 e a introspecção retorna active false." })}
      </div>
      <div class="apm-stack-26" style="justify-content:center">
        ${Bullets({ size: 24, accent: "orange", items: [
          "Payload adulterado para incluir o papel <strong>gestor</strong>",
          "Token forjado com <code>alg: none</code>, sem assinatura",
          "<strong>userinfo 401</strong> e <strong>introspecção active false</strong> nos dois casos",
        ] })}
        ${Highlight({ accent: "orange", children: "A defesa é a <strong>assinatura</strong> com a chave do JWKS e a <strong>lista fixa</strong> de algoritmos (RFC 8725). CWE-347 · OWASP A07/A01." })}
      </div>
    </div>`,
});
