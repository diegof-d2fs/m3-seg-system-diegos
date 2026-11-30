import { SlideLayout } from "../layout.js";
import { Card, Bullets, Highlight, Chip } from "../kit.js";

export default () => SlideLayout({
  kicker: "Cenário · identidade federada",
  title: "Autenticar sem guardar a senha",
  content: `
    <div class="apm-stack-26">
      <div class="apm-grid-3">
        ${Card({ accent: "turquoise", title: "A Universidade", children: Bullets({ items: [
          "Mantém o cadastro oficial de alunos e docentes",
          "É o <strong>IdP de origem</strong>: onde a credencial nasce",
          "Verifica senha e, no desafio, o <strong>OTP</strong>",
        ] }) })}
        ${Card({ accent: "violet", title: "O parceiro", children: Bullets({ accent: "violet", items: [
          "Oferece um Portal Acadêmico",
          "Instala o próprio Keycloak como <strong>broker</strong>",
          "Confia na origem e <strong>reemite</strong> os tokens",
        ] }) })}
        ${Card({ accent: "pink", title: "O laboratório", children: Bullets({ accent: "pink", items: [
          "Só os dois provedores, sem aplicação",
          "O <strong>curl</strong> é o cliente OIDC e, na introspecção, o recurso",
          "O navegador só abre a tela de login",
        ] }) })}
      </div>
      <div style="display:flex;gap:16px;flex-wrap:wrap">
        ${Chip({ accent: "turquoise", children: "O mesmo modelo do gov.br e da CAFe" })}
        ${Chip({ accent: "violet", children: "Identificação, autenticação, autorização, federação" })}
        ${Chip({ accent: "pink", children: "Keycloak 26.8.2 em contêineres" })}
      </div>
      ${Highlight({ children: "A confiança é transitiva, mas a <strong>identidade é reemitida</strong>: o token que o cliente recebe é assinado pelo broker, não pela origem." })}
    </div>`,
});
