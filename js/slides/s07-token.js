import { SlideLayout } from "../layout.js";
import { Bullets, Highlight, Caption } from "../kit.js";

export default () => SlideLayout({
  kicker: "Parte B · ler e validar o JWT",
  title: "O token decodificado da carla",
  content: `
    <div style="display:grid;grid-template-columns:1.25fr .95fr;gap:34px;height:100%">
      <div style="display:flex;flex-direction:column;gap:10px;min-height:0">
        <div class="apm-figure apm-figure-dark" style="flex:1;padding:8px">
          <img src="assets/fig_token_carla.png" alt="Access token de carla decodificado com os claims principais">
        </div>
        ${Caption({ children: "Claims selecionados do access token de carla (docente)." })}
      </div>
      <div class="apm-stack-26" style="justify-content:center">
        ${Bullets({ size: 24, items: [
          "<code>iss</code> é o broker, e o <code>kid</code> é do JWKS do broker",
          "<code>realm_access.roles</code> traz <strong>gestor</strong> só para a docente",
          "<code>matricula</code> e <code>identity_provider</code> vieram da origem",
          "<code>email_verified: false</code>: o broker não confia no e-mail (Trust Email off)",
        ] })}
        ${Highlight({ accent: "orange", children: "<strong>Decodificar não é validar:</strong> a assinatura ainda precisa ser conferida com o JWKS." })}
      </div>
    </div>`,
});
