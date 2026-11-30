# Fontes Mermaid dos diagramas. Mantidas como código para versionamento e revisão.

SEQUENCIA = r"""
sequenceDiagram
    autonumber
    actor U as Usuario (navegador)
    participant T as Terminal (curl)
    participant B as Broker kc-portal (portal)
    participant I as IdP idp-univali (univali)
    Note over T: curl também simula a API api-notas

    T->>T: oidc_lab pkce (code_verifier, code_challenge S256)
    U->>B: GET /auth (client_id, redirect_uri, state, code_challenge)
    B->>U: tela "Entrar com a Universidade"
    U->>I: GET /auth (broker como cliente portal-broker)
    U->>I: POST login-actions (senha e, se docente, OTP)
    I-->>U: redirect com code para /broker/univali/endpoint
    U->>B: entrega o code do IdP
    B->>I: back-channel: troca code por tokens, valida assinatura
    B->>B: first broker login: cria/vincula conta, aplica mappers e papeis
    B-->>U: redirect para localhost:9999/callback?code=... (erro de conexao)
    U-->>T: equipe copia o code da barra de enderecos
    T->>B: POST /token (code + code_verifier + segredo do cliente)
    B-->>T: access_token, id_token, refresh_token (emitidos pelo broker)
    T->>B: GET /userinfo (Bearer access_token)
    T->>B: POST /token/introspect (credenciais do api-notas)
    B-->>T: active: true, aud, roles, matricula, identity_provider
"""

# DFD do fluxo federado (ponte com a M2): entidades, processos, armazenamentos e fronteiras.
DFD_FLUXO = r"""
flowchart LR
    classDef ent fill:#eef6ff,stroke:#0b4a8f,stroke-width:1px,color:#0b2440;
    classDef proc fill:#f4f7fb,stroke:#355,stroke-width:1px,color:#13303f;
    classDef store fill:#fff7e6,stroke:#e3a90a,stroke-width:1px,color:#5a3d00;

    E1["E1 Usuario<br/>(ana, bruno, carla)"]:::ent
    E2["E2 Navegador<br/>(janela anonima)"]:::ent
    E3["E3 Terminal curl<br/>(cliente OIDC)"]:::ent
    E4["E4 API api-notas<br/>(servidor de recursos)"]:::ent

    subgraph TB2[TB2 Dominio da Universidade]
      P1["P1 IdP idp-univali<br/>realm univali"]:::proc
      D1[("D1 Usuarios e<br/>credenciais - IdP")]:::store
      D4[("D4 Sessoes - IdP")]:::store
    end
    subgraph TB1[TB1 Rede do Parceiro Docker]
      P2["P2 Broker kc-portal<br/>realm portal"]:::proc
      D2[("D2 Contas federadas<br/>e vinculos")]:::store
      D3[("D3 Sessoes e tokens<br/>- broker")]:::store
      D5[("D5 Eventos<br/>usuario e admin")]:::store
    end

    E1 -->|senha / OTP| E2
    E2 -->|F1 GET /auth PKCE| P2
    P2 -->|F2 redireciona ao IdP| E2
    E2 -->|F3 login federado| P1
    P1 --- D1
    P1 --- D4
    P1 -->|F4 code| E2
    E2 -->|F5 code| P2
    P2 <-->|F6 back-channel troca+JWKS| P1
    P2 --- D2
    P2 --- D3
    P2 -->|F7 eventos| D5
    P2 -->|F8 code no callback| E2
    E2 -->|F9 copia o code| E3
    E3 -->|F10 POST /token PKCE| P2
    P2 -->|F11 tokens| E3
    E3 -->|F12 Bearer /userinfo| P2
    E3 -->|F13 token| E4
    E4 -->|F14 /introspect| P2
"""
