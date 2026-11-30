import { SlideLayout } from "../layout.js";
import { Chip } from "../kit.js";

export default () => SlideLayout({
  bare: true,
  content: `
    <div class="capa-brand">UNIVALI · Escola Politécnica<br>Ciência da Computação<br>Segurança de Sistemas Computacionais · 2026/2</div>
    <div class="capa-wrap">
      <div class="apm-eyebrow"><span class="kicker-mark">‹</span>Trabalho 3 · Federação de Credenciais</div>
      <h1 class="slide-title-lg" style="max-width:1560px">Federação de Credenciais com Keycloak</h1>
      <p class="slide-subtitle" style="max-width:1300px">OAuth 2.0 e OpenID Connect: identity brokering, PKCE, JWT e MFA</p>
      <div class="capa-grad-bar"></div>
      <div class="capa-names">Diego Fonseca da Silva
Leonardo Pacheco B Dias
Gustavo Gonçalves Trindade
João Victor Rodrigues Santos</div>
      <div class="capa-chips">
        ${Chip({ accent: "turquoise", children: "Dois Keycloaks federados" })}
        ${Chip({ accent: "violet", children: "Fluxos à mão com curl" })}
        ${Chip({ accent: "pink", children: "Ataques, defesas e MFA" })}
      </div>
      <p class="slide-caption">Prof. Ramicés dos Santos Silva · Itajaí (SC), novembro de 2026</p>
    </div>`,
});
