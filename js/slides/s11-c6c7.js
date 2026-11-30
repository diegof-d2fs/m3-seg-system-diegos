import { SlideLayout } from "../layout.js";
import { Card, Bullets, Highlight, Caption } from "../kit.js";

const compact = "padding:22px 26px";

export default () => SlideLayout({
  kicker: "Parte C · redirect e força bruta",
  title: "Redirect exato e bloqueio por falhas",
  content: `
    <div style="display:grid;grid-template-columns:1fr 1.1fr;gap:34px;height:100%">
      <div class="apm-stack" style="gap:20px;justify-content:center">
        ${Card({ accent: "turquoise", style: compact, title: "C6 · redirect URI", children: Bullets({ size: 22, items: [
          "URI não cadastrada (evil.localhost): <strong>recusada</strong>, status 400",
          "Curinga reabriria o risco de <strong>open redirect</strong> e roubo do code",
        ] }) })}
        ${Card({ accent: "orange", style: compact, title: "C7 · força bruta", children: Bullets({ size: 22, accent: "orange", items: [
          "Após 5 falhas, a conta é <strong>bloqueada</strong> temporariamente",
          "A senha certa também é recusada, com a <strong>mesma mensagem</strong>",
          "Mensagem genérica evita a <strong>enumeração</strong> de usuários",
        ] }) })}
        ${Highlight({ accent: "orange", children: "O bloqueio é defesa, mas também vetor de <strong>negação de serviço</strong>. A RFC 9700 desaconselha o ROPC." })}
      </div>
      <div style="display:flex;flex-direction:column;gap:10px;min-height:0">
        <div class="apm-figure apm-figure-dark" style="flex:1;padding:8px">
          <img src="assets/c7.png" alt="Experimento C7: bloqueio por força bruta e mensagem genérica">
        </div>
        ${Caption({ children: "C7: seis senhas erradas e, em seguida, a correta, todas com a mesma resposta." })}
      </div>
    </div>`,
});
