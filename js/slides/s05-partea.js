import { SlideLayout } from "../layout.js";
import { Card, Bullets, Highlight, Caption } from "../kit.js";

const compact = "padding:22px 26px";

export default () => SlideLayout({
  kicker: "Parte A · construção da federação",
  title: "Confiança, mappers e RBAC federado",
  content: `
    <div style="display:grid;grid-template-columns:1.05fr 1fr;gap:34px;height:100%">
      <div class="apm-stack" style="gap:20px;justify-content:center">
        ${Card({ accent: "turquoise", style: compact, title: "Na origem", children: Bullets({ size: 22, items: [
          "Realm <strong>univali</strong>; ana, bruno e carla com <code>matricula</code> e <code>vinculo</code>",
          "Cliente <strong>portal-broker</strong> confidencial, PKCE S256, URI exata",
        ] }) })}
        ${Card({ accent: "violet", style: compact, title: "No broker", children: Bullets({ size: 22, accent: "violet", items: [
          "Realm <strong>portal</strong>; papéis usuario e gestor",
          "IdP federado por discovery; <code>docente-vira-gestor</code> converte vínculo em papel",
          "<strong>Audiência</strong> api-notas e claim identity_provider no cliente-teste",
        ] }) })}
        ${Highlight({ accent: "pink", children: "<strong>LGPD:</strong> só se federa o necessário. CPF, endereço e telefone não saem da origem." })}
      </div>
      <div style="display:flex;flex-direction:column;gap:10px;min-height:0">
        <div class="apm-figure apm-figure-light" style="flex:1;padding:10px">
          <img src="assets/mappers.png" alt="Mapeadores do provedor federado no console do broker">
        </div>
        ${Caption({ children: "Mapeadores do provedor univali no broker: importam matrícula e vínculo e convertem docente em gestor." })}
      </div>
    </div>`,
});
