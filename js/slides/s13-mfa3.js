import { SlideLayout } from "../layout.js";
import { Bullets, Highlight, Evidence, Metric } from "../kit.js";

export default () => SlideLayout({
  kicker: "Desafio MFA · nível 3",
  title: "A garantia chega ao token?",
  content: `
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:34px;height:100%">
      <div class="apm-stack-26" style="justify-content:center">
        ${Bullets({ size: 23, items: [
          "Sem ajuste, o <code>acr</code> do broker fica em <strong>1</strong> mesmo com MFA",
          "Mapeamento de LoA na origem: o OTP leva a <strong>acr 2</strong>",
          "O broker importa o acr da origem e o repassa como <code>acr_origem</code>",
        ] })}
        ${Evidence({ title: "access_token do broker", accent: "turquoise", lines: [
          { k: "ana  acr_origem", v: "1 (só senha)" },
          { k: "carla acr_origem", v: "2 (senha + OTP)" },
          { k: "acr (broker)", v: "1 (identidade reemitida)" },
        ] })}
      </div>
      <div class="apm-stack" style="justify-content:center;gap:26px">
        <div class="apm-grid-2">
          ${Metric({ value: "pwd", label: "ana · fator único", accent: "violet" })}
          ${Metric({ value: "pwd+otp", label: "carla · dois fatores", accent: "turquoise" })}
        </div>
        ${Highlight({ children: "O recurso distingue login com e sem MFA pelo <strong>acr_origem</strong>. Os valores locais não comprovam conformidade com os níveis <strong>AAL</strong> do NIST." })}
        <p class="slide-caption">A MFA nasce na origem; o sinal precisa ser transportado de forma explícita até o token que o recurso consome.</p>
      </div>
    </div>`,
});
