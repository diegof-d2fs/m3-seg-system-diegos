import { SlideLayout } from "../layout.js";
import { Card, Bullets, Evidence } from "../kit.js";

const compact = "padding:20px 24px";

export default () => SlideLayout({
  kicker: "Parte B · usar e consultar o token",
  title: "Userinfo, introspecção e as perguntas",
  content: `
    <div style="display:grid;grid-template-columns:1fr 1.05fr;gap:34px;height:100%">
      <div style="display:flex;flex-direction:column;gap:18px;justify-content:center">
        ${Evidence({ title: "Introspecção pelo api-notas", accent: "turquoise", lines: [
          { k: "active", v: "true" },
          { k: "aud", v: '["api-notas","account"]' },
          { k: "username", v: "ana" },
          { k: "identity_provider", v: "univali" },
        ] })}
        ${Card({ accent: "violet", style: compact, title: "Por que a API precisa da audiência", children: Bullets({ size: 21, accent: "violet", items: [
          "A introspecção só responde <code>active: true</code> a quem está no <code>aud</code>",
          "O cliente que consulta precisa se autenticar",
        ] }) })}
      </div>
      <div class="apm-stack" style="gap:16px;justify-content:center">
        ${Card({ accent: "turquoise", style: compact, title: "B-Q1 · qual token a API aceita", children: "<span class='slide-body' style='font-size:21px'>O <strong>access token</strong>: é o único emitido para ela e com a audiência certa. O ID token é do cliente.</span>" })}
        ${Card({ accent: "pink", style: compact, title: "B-Q3 · quem assina", children: "<span class='slide-body' style='font-size:21px'>O <strong>broker</strong>. O iss e o kid são do realm portal, não da origem.</span>" })}
        ${Card({ accent: "orange", style: compact, title: "B-Q7 · validar local ou introspectar", children: "<span class='slide-body' style='font-size:21px'>Local é rápido mas não vê revogação; a introspecção reflete a revogação ao custo de uma chamada.</span>" })}
      </div>
    </div>`,
});
