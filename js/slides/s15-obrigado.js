import { SlideLayout } from "../layout.js";
import { Chip } from "../kit.js";

export default () => SlideLayout({
  bare: true,
  content: `
    <div style="position:absolute;inset:0;padding:110px 120px;display:grid;grid-template-columns:1.2fr .8fr;gap:60px;align-items:center">
      <div style="display:flex;flex-direction:column;gap:28px">
        <div class="apm-eyebrow"><span class="kicker-mark">‹</span>Conclusão</div>
        <h1 style="font-size:132px;line-height:.95;letter-spacing:-.05em;margin:0;font-weight:700">Obrigado.</h1>
        <p class="apm-quote" style="max-width:940px">Em uma federação, a identidade é reemitida pelo broker, e cada decisão de confiança, audiência e tempo de vida tem efeito direto sobre o acesso.</p>
        <div style="display:flex;gap:16px;flex-wrap:wrap">
          ${Chip({ accent: "turquoise", children: "Federação construída e validada" })}
          ${Chip({ accent: "violet", children: "7 ataques e defesas" })}
          ${Chip({ accent: "pink", children: "MFA com garantia no token" })}
        </div>
      </div>
      <div style="display:flex;flex-direction:column;gap:22px">
        <div class="apm-card" style="box-shadow:inset 0 4px 0 0 var(--apm-turquoise)">
          <h3 class="apm-card-title">Equipe</h3>
          <p class="capa-names" style="font-size:26px">Diego Fonseca da Silva
Leonardo Pacheco B Dias
Gustavo Gonçalves Trindade
João Victor Rodrigues Santos</p>
        </div>
        <div class="apm-card" style="box-shadow:inset 0 4px 0 0 var(--apm-violet)">
          <h3 class="apm-card-title">Materiais</h3>
          <p class="slide-body" style="font-size:22px;color:var(--apm-fg-2)">
            Relatório, realms exportados, scripts e evidências no repositório.<br>
            <span class="slide-caption">github.com/diegof-d2fs/m3-seg-system-diegos</span>
          </p>
        </div>
      </div>
    </div>`,
});
