import { SlideLayout } from "../layout.js";
import { Table, Highlight } from "../kit.js";

export default () => SlideLayout({
  kicker: "Fecho · ponte com a M2",
  title: "Modelo STRIDE do fluxo federado",
  content: `
    <div class="apm-stack-26" style="justify-content:center">
      ${Table({
        head: ["Categoria", "Ameaça no fluxo federado", "Elemento", "Situação"],
        rows: [
          ["S · Spoofing", "Reusar um code interceptado", "code", "Testada: C2 e C3"],
          ["T · Tampering", "Adulterar o payload do token", "access token", "Testada: C1"],
          ["R · Repudiation", "Negar ações sem registro", "eventos", "Eventos ajudam a rastrear"],
          ["I · Info Disclosure", "Federar mais dados que o necessário", "claims", "Plausível: minimização na Parte A"],
          ["D · Denial of Service", "Bloquear contas alheias", "login", "Testada: C7"],
          ["E · Elevation", "Forjar token sem assinatura", "access token", "Testada: C1 (alg none)"],
        ],
      })}
      ${Highlight({ children: "Autenticidade e integridade no JWT (C1); confidencialidade e LGPD nos claims; disponibilidade no bloqueio (C7); rastreabilidade nos eventos." })}
    </div>`,
});
