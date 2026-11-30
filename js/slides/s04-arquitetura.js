import { SlideLayout } from "../layout.js";
import { Bullets, Highlight } from "../kit.js";

export default () => SlideLayout({
  kicker: "Arquitetura · fronteiras de confiança",
  title: "Dois provedores, duas fronteiras",
  content: `
    <div style="display:grid;grid-template-columns:1fr 1.25fr;gap:40px;height:100%">
      <div class="apm-stack-26" style="justify-content:center">
        ${Bullets({ size: 25, items: [
          "<strong>idp-univali</strong> (:8081): IdP de origem, realm univali",
          "<strong>kc-portal</strong> (:8080): broker, realm portal",
          "<strong>cliente-teste</strong> e <strong>api-notas</strong>: clientes do broker",
          "<strong>TB1</strong> separa o parceiro da origem; <strong>TB2</strong> isola o domínio da Universidade",
        ] })}
        ${Highlight({ children: "O code volta a <strong>localhost:9999</strong>, onde nada escuta: o navegador mostra erro e a equipe copia o code da barra." })}
      </div>
      <div class="apm-figure apm-figure-light" style="padding:14px">
        <img src="assets/arquitetura.png" alt="Arquitetura do laboratório de federação com as fronteiras TB1 e TB2">
      </div>
    </div>`,
});
