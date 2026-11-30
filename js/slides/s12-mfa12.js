import { SlideLayout } from "../layout.js";
import { Bullets, Highlight, Caption, Tradeoff } from "../kit.js";

export default () => SlideLayout({
  kicker: "Desafio MFA · níveis 1 e 2",
  title: "OTP só para quem precisa",
  content: `
    <div style="display:grid;grid-template-columns:1fr 1.15fr;gap:34px;height:100%">
      <div class="apm-stack-26" style="justify-content:center">
        ${Bullets({ size: 24, items: [
          "<strong>Nível 1:</strong> carla configura o TOTP e passa a informá-lo após a senha",
          "<strong>Nível 2:</strong> fluxo condicional exige OTP apenas para o papel <strong>docentes</strong>",
          "A condição de papel precede o OTP; a ação obrigatória cuida da 1a configuração",
        ] })}
        ${Tradeoff({ left: "ana (discente): só senha", right: "carla (docente): senha + OTP" })}
        ${Highlight({ children: "A MFA acontece na <strong>origem</strong>, que detém a credencial e o segundo fator." })}
      </div>
      <div style="display:flex;flex-direction:column;gap:10px;min-height:0">
        <div class="apm-figure apm-figure-light" style="flex:1;padding:8px">
          <img src="assets/mfa_otp.png" alt="Provedor de origem pedindo o código OTP após a senha para a docente">
        </div>
        ${Caption({ children: "O IdP de origem pede o OTP à docente após a senha, no fluxo condicional por papel." })}
      </div>
    </div>`,
});
