# -*- coding: utf-8 -*-
"""Conteúdo textual do relatório do Trabalho 3. Separado do gerador para revisão.

O estilo segue o guia de escrita da equipe: técnico, discursivo, sem travessões e sem
expressões de preenchimento. Os resultados descritos foram observados no laboratório local
e constam das evidências da pasta trabalho3/evidencias/.
"""

AUTHORS = ["Diego Fonseca da Silva", "Leonardo Pacheco B Dias",
           "Gustavo Gonçalves Trindade", "João Victor Rodrigues Santos"]

RESUMO = (
    "Este relatório descreve a construção e a análise de uma federação de credenciais entre dois "
    "servidores Keycloak 26.8.2, no papel de provedor de identidade de origem e de broker de "
    "identidade de um parceiro, seguindo o roteiro do Trabalho 3 da disciplina de Segurança de "
    "Sistemas Computacionais. O ambiente é local e composto apenas pelos dois provedores em "
    "contêineres; o curl assume o papel do cliente OpenID Connect e, na introspecção, do servidor "
    "de recursos. Foram exercitados à mão os fluxos Authorization Code com PKCE e Device "
    "Authorization Grant, com leitura e validação de JWT, implementação de RBAC a partir de "
    "atributos federados e aplicação do princípio da necessidade da LGPD no mapeamento de claims. "
    "A parte de ataques reproduziu adulteração de token, uso de alg none, reuso e interceptação do "
    "code, confusão de audiência, roubo e revogação de token, manipulação de redirect e força bruta, "
    "sempre contra o ambiente da própria equipe, comparando o comportamento observado com a defesa "
    "esperada. O desafio de MFA foi implementado nos três níveis, com OTP condicional por papel e "
    "propagação do nível de garantia da origem para o token do broker. Os resultados confirmaram as "
    "defesas previstas e evidenciaram, com STRIDE, as ameaças que permanecem plausíveis no fluxo "
    "federado."
)

PALAVRAS = "Keycloak. OpenID Connect. PKCE. JWT. Federação de identidade. MFA."

PARTICIPACAO = [
    (AUTHORS[0], "Parte A", "Construção da federação OIDC, mappers e análise de minimização de dados (LGPD)."),
    (AUTHORS[1], "Parte B", "Fluxos Authorization Code com PKCE, Device Grant e comandos curl."),
    (AUTHORS[2], "Parte C", "Experimentos de ataque e defesa e modelagem STRIDE do fluxo federado."),
    (AUTHORS[3], "Desafio MFA", "Níveis 1 a 3 de MFA, exportação e repositório Git."),
]

INTRO = """\
Nos Trabalhos 1 e 2 a equipe encontrou vulnerabilidades em uma aplicação e modelou suas ameaças. Este trabalho muda o foco para a identidade, isto é, para a questão de quem é o usuário, quem garante essa identidade, o que o usuário pode fazer e por quanto tempo essa garantia vale. Em vez de cada sistema manter o próprio cadastro de senhas, a equipe montou um cenário de federação de credenciais, o mesmo modelo adotado no gov.br, na CAFe da RNP e nas opções de entrar com uma conta Google ou Microsoft.

No cenário proposto, a Universidade mantém o cadastro oficial de alunos e docentes em seu provedor de identidade. Um parceiro oferece um Portal Acadêmico e precisa autenticar essas pessoas sem guardar as senhas delas. O parceiro instala o próprio Keycloak, que atua como broker de identidade: confia no provedor da Universidade, recebe a identidade federada, aplica as próprias regras de papéis, atributos e tempo de sessão e emite os tokens consumidos pelos clientes. A equipe instanciou localmente os dois provedores, configurou a confiança entre eles e, sem escrever nenhuma aplicação, exercitou os protocolos com o curl, obtendo, inspecionando, usando, adulterando e revogando tokens.

O objetivo foi diferenciar identificação, autenticação, autorização e federação; executar os fluxos OAuth 2.0 e OpenID Connect à mão; ler e validar JWT; implementar RBAC a partir de atributos federados com atenção à minimização de dados; demonstrar ataques a tokens e credenciais e as defesas correspondentes; e implementar MFA, discutindo onde a garantia de autenticação nasce e como ela chega ao token. O documento está organizado na ordem do roteiro: fundamentação, ambiente, construção da federação (Parte A), fluxos com curl (Parte B), ataques e defesas (Parte C), desafio de MFA, relação com os conceitos da disciplina e conclusão.\
"""

# --------------------------------------------------------------- Fundamentação
THEORY = [
    ("Gestão de identidades e os papéis da federação", """\
A gestão de identidades trata de como uma identidade é representada, comprovada e usada para decidir acessos. Quatro conceitos se distinguem no laboratório. A identificação é a alegação de quem o usuário diz ser, representada pelo nome de usuário e pelo identificador estável sub. A autenticação é a prova dessa alegação, feita no provedor de origem com senha e, no desafio, com um segundo fator. A autorização é a decisão sobre o que a identidade pode fazer, materializada nos papéis atribuídos no broker. A federação é a relação de confiança que permite a um sistema aceitar identidades autenticadas por outro, sem compartilhar senhas.

No modelo OpenID Connect os papéis ficam bem separados. O provedor de identidade de origem é onde a credencial nasce e é verificada. O broker é um provedor que confia na origem, importa a identidade e reemite tokens próprios para os seus clientes. O cliente é a aplicação que solicita a autenticação, aqui representada pelo curl. O servidor de recursos é quem consome o token para liberar ou negar um acesso, papel exercido pelo cliente api-notas na introspecção."""),

    ("OAuth 2.0 e OpenID Connect", """\
O OAuth 2.0 (RFC 6749) é um arcabouço de autorização que define como um cliente obtém um token de acesso para usar um recurso em nome de um usuário. O OpenID Connect é a camada de autenticação sobre o OAuth 2.0: acrescenta o ID token, um JWT que afirma quem é o usuário e quando ele foi autenticado, e um conjunto de endpoints de descoberta que publicam a configuração do provedor.

O fluxo Authorization Code é o recomendado para aplicações que conseguem guardar um segredo. O cliente redireciona o usuário ao provedor, recebe um código de autorização de curta duração no retorno e troca esse código por tokens em um canal direto com o provedor. O PKCE (RFC 7636) reforça esse fluxo: o cliente gera um segredo aleatório, o code_verifier, e envia apenas o seu hash SHA-256, o code_challenge, na primeira requisição. Na troca do código, o cliente apresenta o code_verifier original, e o provedor recusa a troca se o valor não corresponder ao hash registrado. Com isso, um código interceptado não basta para obter tokens.

O Device Authorization Grant (RFC 8628) atende dispositivos sem navegador ou com entrada limitada, como televisores e interfaces de linha de comando. O dispositivo solicita um código de usuário e uma URL de verificação, o usuário autoriza em outro aparelho, e o dispositivo consulta o provedor em intervalos regulares até que a autorização seja concedida."""),

    ("JWT, assinatura e validação", """\
O JSON Web Token (RFC 7519) transporta afirmações, chamadas claims, em três partes codificadas em Base64URL: cabeçalho, carga e assinatura. No laboratório os tokens são assinados em RS256, um esquema assimétrico em que o provedor assina com a chave privada e qualquer parte verifica com a chave pública publicada no documento JWKS. O cabeçalho indica o algoritmo e o identificador da chave, kid, que permite selecionar a chave correta quando o provedor mantém mais de uma.

Validar um token é diferente de decodificá-lo. A decodificação apenas inverte a codificação Base64URL e expõe o conteúdo, sem qualquer garantia. A validação confere a assinatura com a chave do JWKS, restringe os algoritmos aceitos a uma lista fixa, verifica o emissor no claim iss, a audiência no claim aud e a validade temporal no claim exp. As boas práticas de JWT (RFC 8725) recomendam explicitamente rejeitar o algoritmo none e fixar os algoritmos esperados, justamente para impedir que um token sem assinatura seja aceito. O OpenID Connect distingue três tokens: o ID token, destinado ao cliente, que afirma a autenticação; o access token, apresentado ao recurso para autorizar o acesso; e o refresh token, usado para renovar o access token sem nova interação do usuário."""),

    ("Federação, identity brokering e MFA", """\
No identity brokering o broker intermedeia a autenticação entre o cliente e um ou mais provedores externos. Ao receber a identidade da origem, o broker cria ou vincula uma conta local, aplica mapeadores que copiam atributos e convertem informações em papéis e, a partir daí, passa a emitir tokens próprios. Esse ponto é central: o token que o cliente recebe é assinado pelo broker, com o emissor e as chaves do broker, e não pela origem. A confiança é transitiva, mas a identidade é reemitida.

A autenticação multifator (MFA) combina fatores de categorias diferentes, como algo que o usuário sabe e algo que ele possui. O OTP baseado em tempo gera um código de curta duração a partir de um segredo compartilhado e do relógio. Os níveis de garantia de autenticação do NIST SP 800-63-4, designados AAL, relacionam a robustez da autenticação ao risco do acesso: o AAL1 admite um único fator, enquanto níveis superiores exigem múltiplos fatores e resistência a ataques. Em uma federação essa discussão ganha uma camada a mais, porque a MFA acontece na origem, mas quem decide o acesso é o broker, e é preciso que o sinal de que houve um segundo fator chegue de forma confiável ao token consumido pelo recurso."""),
]

# --------------------------------------------------------------- Ambiente
AMBIENTE = """\
O laboratório é composto por dois servidores Keycloak em contêineres, orquestrados por um arquivo docker-compose. O serviço idp-univali é o provedor de identidade de origem, exposto em http://idp.localhost:8081, com o realm univali. O serviço kc-portal é o broker do parceiro, exposto em http://broker.localhost:8080, com o realm portal. Um terceiro serviço opcional, mock-oauth2-server em http://mock.localhost:8082, está disponível no compose, mas a federação com ele não foi realizada. Não há aplicação no ambiente: o curl exerce o papel do cliente OIDC e, na introspecção, o papel do servidor de recursos, enquanto o navegador é usado apenas para a tela de login.

A Figura 1 adapta a arquitetura do roteiro ao que foi efetivamente montado, com as duas fronteiras de confiança. A fronteira TB1 separa a rede do parceiro, onde ficam o broker e os clientes, da origem das credenciais. A fronteira TB2 isola o domínio da Universidade, onde a senha e o segundo fator são verificados. Os nomes de host terminados em localhost são resolvidos de forma consistente pelo navegador, pelo curl e pelos contêineres.

As imagens foram fixadas por digest para garantir a reprodução exata do que foi analisado. O Keycloak foi executado na tag 26.8.2, com digest sha256:7e66a96e4739239070aeaf72e4c5decf0f7f682cfc725b9f7ea2b336eaba38b3. O serviço opcional usa a imagem mock-oauth2-server 2.1.10, com digest sha256:65d4ed47ce094cc3849e41e03499bfb32372d69c726ec22b3d5a19eba9bc787e. Os dois Keycloaks sobem vazios, apenas com o usuário administrador de inicialização, e toda a configuração de realms, clientes, usuários e federação foi feita pela equipe.

A configuração da Parte A foi aplicada por scripts próprios que chamam a API administrativa do Keycloak, na pasta trabalho3/configuracao. A opção por script, em vez do preenchimento manual do console, tornou a montagem repetível a partir do zero e evitou divergências entre execuções, mas cada passo corresponde exatamente a uma ação descrita no roteiro e foi conferido no console administrativo, cujas capturas constam das evidências. As senhas de administrador e os segredos de cliente são lidos de variáveis de ambiente e de um arquivo fora do repositório; no relatório e no Git aparecem apenas marcadores ou os quatro primeiros caracteres."""

# Decisões de claims federados (LGPD) - linhas do quadro
CLAIMS_LGPD = [
    ("matricula", "Federado", "Identifica o vínculo acadêmico usado pelo Portal para associar registros do aluno. É dado pessoal, mas necessário à finalidade do parceiro."),
    ("vinculo", "Federado", "Distingue discente de docente e é a base do RBAC federado. Necessário para decidir o papel no broker."),
    ("email e email_verified", "Federado (perfil)", "Compõem o escopo profile e email solicitado. O e-mail institucional é identificador de contato previsível e de baixo risco neste cenário."),
    ("nome, given_name, family_name", "Federado (perfil)", "Permitem exibir o usuário no Portal. Poderiam ser reduzidos a um identificador caso a finalidade não exigisse exibição do nome."),
    ("CPF, endereço, telefone", "Não federado", "Não têm finalidade no Portal e, pelo princípio da necessidade (art. 6º, III, da LGPD), não devem sair do provedor de origem."),
]

# --------------------------------------------------------------- Parte A
PARTE_A = """\
A construção da federação seguiu a ordem do roteiro. No provedor de origem foram criados o realm univali e os três usuários previstos, cada um com os atributos matricula e vinculo e com a senha definida sem a marca de temporária. O atributo não gerenciado foi habilitado para que os atributos personalizados não fossem descartados. Em seguida foi registrado o cliente portal-broker, confidencial, com apenas o fluxo padrão habilitado, a URI de redirecionamento exata do endpoint de broker e o método de desafio PKCE em S256; nesse cliente foram criados os mapeadores que incluem matricula e vinculo nos tokens.

No broker foram criados o realm portal, os papéis usuario e gestor e a atribuição de usuario como papel padrão, de modo que toda conta federada nasça com esse papel. O provedor de identidade foi então configurado a partir do endpoint de descoberta da origem, com autenticação por segredo enviado no corpo, uso de PKCE em S256, validação de assinatura pelo JWKS, escopos openid, profile e email, confiança no e-mail desligada e modo de sincronização forçado. Os mapeadores do provedor importam matricula e vinculo para a conta local e convertem o vínculo de docente no papel gestor, implementando o RBAC federado.

Por fim foram registrados os dois clientes de teste no broker. O cliente-teste, confidencial, habilita o fluxo padrão e o Device Authorization Grant, usa PKCE em S256 e carrega três mapeadores: o atributo matricula, a audiência audiencia-api-notas apontando para o api-notas e a nota de sessão origem-da-credencial, que expõe o provedor de origem no claim identity_provider. O cliente api-notas não habilita nenhum fluxo e existe apenas para se autenticar no endpoint de introspecção. A regra de audiência do Keycloak é o que torna o api-notas necessário no claim aud: a introspecção só responde que o token está ativo quando o cliente que pergunta está na audiência do token.

A decisão sobre quais claims federar foi tomada à luz do princípio da necessidade da LGPD, que recomenda compartilhar apenas o indispensável à finalidade. O Quadro 1 registra cada claim e a justificativa. Cada claim que sai da origem é um dado pessoal compartilhado com outro controlador, e por isso o provedor de origem deveria enviar somente o necessário ao Portal. O critério de conclusão da Parte A foi atingido: o login federado funcionou para os três usuários, com carla recebendo o papel gestor e ana e bruno sem ele, e os claims matricula e identity_provider presentes no token."""

# --------------------------------------------------------------- Parte B
PARTE_B = """\
Todos os comandos da Parte B estão no arquivo comandos_curl.sh e foram executados em ordem, a partir das variáveis do bloco inicial. A coleta das evidências foi automatizada por um conjunto de scripts em trabalho3/automacao, que executam os mesmos comandos no bash, registram a saída com a data e a hora e percorrem as telas de login em uma janela anônima, salvando a aba de rede equivalente à do DevTools com a opção de preservar o log. Os tokens completos ficam fora do repositório; as evidências versionadas trazem os valores mascarados. As imagens de terminal são renderizações dos registros de comandos e respostas, não capturas diretas do terminal. Nas imagens do navegador, a moldura e o horário são adicionados pela automação; a tela de erro do callback é uma reconstrução a partir da URL observada.

A descoberta e as chaves públicas, no bloco B1, confirmaram o emissor, os endpoints, os tipos de concessão e os algoritmos suportados, além do kid de cada realm. O realm portal publica como emissor http://broker.localhost:8080/realms/portal e uma chave de assinatura RS256 com um kid próprio, distinto do kid do realm univali, o que já antecipa a resposta de uma das perguntas obrigatórias: o token que o curl recebe é assinado pelo broker, não pela origem.

O fluxo Authorization Code com PKCE, no bloco B2, foi executado para ana, bruno e carla. A ferramenta local gerou o code_verifier e o code_challenge, a URL de autorização foi aberta em uma janela anônima, o login foi feito no provedor de origem e o navegador terminou com erro de conexão em localhost:9999, com o code preservado na barra de endereços. A troca do code pelos tokens, com o code_verifier e o segredo do cliente, retornou o access token, o ID token e o refresh token. A decodificação confirmou o papel gestor em realm_access.roles apenas para carla e a presença de matricula e identity_provider nos três casos. O Device Authorization Grant, no bloco B3, devolveu a resposta authorization_pending antes do login e os tokens depois do consentimento na tela de concessão de acesso ao cliente-teste.

O uso, a consulta e a renovação do token, no bloco B4, confirmaram o funcionamento do endpoint userinfo com o Bearer token, da introspecção pelo api-notas, que respondeu active true com a audiência e os papéis, e da renovação por refresh token, que emitiu um novo access token com nova validade e mesmo identificador de sessão. A Figura 3 resume o fluxo federado como diagrama de sequência, e o Quadro 2 lista as requisições observadas no navegador durante o B2, com a fronteira cruzada em cada passo."""

# Requisições do navegador (B2) - quadro
REQUISICOES_B2 = [
    ("1", "GET", "/realms/portal/.../auth", "navegador para broker", "Início do Authorization Code com PKCE"),
    ("2", "GET", "/realms/portal/broker/univali/login", "broker para navegador", "Broker inicia a 2a autorização como cliente portal-broker"),
    ("3", "GET", "/realms/univali/.../auth", "navegador para IdP", "Tela de login no provedor de origem"),
    ("4", "POST", "/realms/univali/login-actions/authenticate", "navegador para IdP", "Prova da identidade (senha e, no desafio, OTP)"),
    ("5", "GET", "/realms/portal/broker/univali/endpoint", "IdP para broker", "Retorno com code do IdP; troca back-channel e importação dos claims"),
    ("6", "GET", "/realms/portal/.../first-broker-login", "broker", "Cria ou vincula a conta local e atribui papéis"),
    ("7", "GET", "localhost:9999/callback?code=...", "broker para navegador", "Redireciona com o code; a porta não escuta, o code fica na barra"),
]

# Perguntas obrigatórias B-Q1 a B-Q7
PERGUNTAS_B = [
    ("B-Q1", "Finalidade de cada token e qual a API deve aceitar", """\
O ID token destina-se ao cliente e afirma a autenticação do usuário, com claims de identidade e o momento do login. O access token destina-se ao servidor de recursos e carrega as autorizações, como papéis e audiência. O refresh token serve apenas para obter um novo access token sem nova interação do usuário. Uma API deve aceitar o access token, porque é o único emitido para ela e com a audiência correta; aceitar o ID token confundiria autenticação com autorização e ignoraria a audiência."""),
    ("B-Q2", "Para que servem state, nonce e PKCE", """\
O parâmetro state liga a requisição de autorização ao retorno e impede que uma resposta forjada seja aceita, mitigando o CSRF no retorno do fluxo. O nonce liga o ID token à requisição original e impede o replay de um ID token capturado. O PKCE liga o code ao cliente que o iniciou, por meio do par code_verifier e code_challenge, e impede que um code interceptado seja trocado por tokens por outro agente."""),
    ("B-Q3", "Quem assina o token que o curl recebe", """\
O token que o curl recebe é assinado pelo broker. O claim iss aponta para o realm portal do broker e o kid do cabeçalho corresponde a uma chave do JWKS do broker, diferente do kid do realm univali. O broker reemitir a identidade significa que ele valida a identidade da origem, cria ou vincula a conta local e passa a assinar tokens próprios, com o seu emissor e as suas chaves. O cliente confia no broker, e o broker confia na origem."""),
    ("B-Q4", "Como vinculo igual a docente vira o papel gestor", """\
No provedor de origem, o mapeador de atributo do cliente portal-broker inclui o claim vinculo no token enviado ao broker. No broker, o mapeador importa-vinculo copia esse claim para o atributo da conta federada, e o mapeador docente-vira-gestor, do tipo Claim to Role, converte o valor docente no papel gestor. A decisão de autorização é, portanto, responsabilidade do broker, que define a política de papéis; a origem apenas afirma o atributo."""),
    ("B-Q5", "Por que email_verified aparece como false no broker", """\
O e-mail é verificado no provedor de origem, mas o broker não confia nessa afirmação por padrão, porque a opção Trust Email do provedor foi mantida desligada. Sem confiança explícita, o broker trata o e-mail recebido como não verificado e registra email_verified como false na conta federada. Ligar Trust Email faria o broker aceitar a verificação da origem, o que só é adequado quando a origem é confiável para essa afirmação."""),
    ("B-Q6", "Tempo de vida do code, dos tokens e da sessão", """\
No ambiente, o code vale cerca de 60 segundos e só pode ser usado uma vez; o access token vale 300 segundos; o refresh token e a sessão ociosa expiram em 1800 segundos, e a sessão tem duração máxima de 36000 segundos. Esses valores são configurados em Realm settings, nas abas de tokens e de sessões. No experimento C5 o tempo de vida do access token foi reduzido de forma temporária para 120 segundos, e o token emitido passou a trazer expires_in igual a 120 e diferença de 120 segundos entre exp e iat."""),
    ("B-Q7", "Validação local do JWT frente à introspecção", """\
A validação local confere a assinatura com o JWKS e a validade temporal sem consultar o provedor, o que é rápido e escala bem, mas não percebe uma revogação ocorrida antes da expiração. A introspecção pergunta ao provedor se o token continua ativo, o que reflete revogações de imediato ao custo de uma chamada de rede por verificação. O cliente que faz a introspecção precisa se autenticar porque a resposta revela informações do token e porque o endpoint aplica a regra de audiência, respondendo apenas a quem está autorizado a consultar aquele token."""),
]

# --------------------------------------------------------------- Parte C
# Cada experimento: id, título, objetivo, comandos (resumo), resposta, defesa, ao afrouxar,
# classificação (CWE, OWASP, STRIDE, CID), risco residual
PARTE_C_INTRO = """\
Cada experimento abaixo mostra uma tentativa de ataque e como a configuração correta do Keycloak a impede. Quando o roteiro pediu, a configuração foi afrouxada de forma temporária para observar o ataque funcionar e depois restaurada. Todas as técnicas foram aplicadas apenas contra o ambiente local da equipe. Os experimentos seguem o formato objetivo, comandos, resposta, mecanismo de defesa, efeito do afrouxamento, classificação e risco residual."""

PARTE_C = [
    ("C1", "Decodificar não é validar", "CWE-347 / A07, A04", "Tampering e Elevation / Integridade e autenticidade",
     "Mostrar que um decodificador aceita qualquer token e que a validação da assinatura recusa um token adulterado ou sem assinatura.",
     "A ferramenta adulterou o payload para incluir o papel gestor e forjou um token com alg none. O decodificador exibiu o papel gestor sem reclamar. O endpoint userinfo respondeu 401 para o token adulterado e para o token alg none, e a introspecção retornou active false em ambos.",
     "A defesa é a validação da assinatura com a chave do JWKS e a lista fixa de algoritmos, que recusa o algoritmo none. Uma API que lesse os papéis sem validar a assinatura confiaria no conteúdo forjado, caracterizando quebra de controle de acesso.",
     "Sem a validação, o papel gestor forjado seria aceito e concederia acesso indevido.",
     "Validar sempre a assinatura e fixar os algoritmos aceitos, conforme a RFC 8725."),
    ("C2", "Reuso do authorization code", "CWE-294 / A07", "Spoofing / Autenticidade",
     "Confirmar que um code só pode ser usado uma vez e que o reuso revoga o token já emitido.",
     "Um code novo foi trocado por tokens e a introspecção confirmou o token ativo. O reenvio do mesmo code retornou invalid_grant com a mensagem de code inválido, e a introspecção do token emitido na primeira troca passou a retornar active false.",
     "O Keycloak trata o code como credencial de uso único. Ao detectar o reuso, além de recusar a segunda troca, revoga o token já emitido com aquele code, conforme a seção 4.1.2 da RFC 6749.",
     "Não se afrouxou esta defesa; o comportamento de uso único é intrínseco ao provedor.",
     "A revogação depende de o provedor detectar o reuso; monitorar eventos ajuda a identificar tentativas."),
    ("C3", "PKCE contra interceptação do code", "CWE-345 / A07", "Spoofing / Autenticidade",
     "Simular um atacante que interceptou o code e tentar trocá-lo sem o code_verifier correto.",
     "Com um code_verifier diferente do usado no code_challenge, a troca retornou invalid_grant com a mensagem de falha do PKCE por incompatibilidade de code. Sem code_verifier, a troca também foi recusada.",
     "O PKCE liga o code ao segredo que só o cliente legítimo conhece. Pelo navegador trafega apenas o hash; o code_verifier original nunca é exposto, de modo que o code interceptado não é suficiente para obter tokens.",
     "Remover o PKCE reabriria a troca por um code interceptado; por isso o método S256 foi mantido obrigatório.",
     "Em clientes públicos o PKCE é a principal defesa do code; mantê-lo obrigatório é essencial."),
    ("C4", "Audiência do token", "CWE-287 / A07", "Spoofing / Autenticidade",
     "Observar o efeito de remover o mapeador de audiência sobre a introspecção pelo api-notas.",
     "Com o mapeador audiencia-api-notas desativado, o token foi emitido sem o api-notas no claim aud e a introspecção pelo api-notas retornou active false. Após restaurar o mapeador, a audiência voltou a conter o api-notas e a introspecção voltou a responder active true.",
     "A regra de audiência do Keycloak faz o endpoint de introspecção responder active true apenas quando o cliente que pergunta está na audiência do token. Um token emitido para outro destinatário não é aceito pela API.",
     "Sem o mapeador, o token não é reconhecido pela API, o que evidencia a importância da audiência correta.",
     "Definir audiências específicas por API evita que um token sirva a destinatários não previstos."),
    ("C5", "Roubo e reuso de token; revogação", "CWE-613 / A07", "Spoofing e Repudiation / Autenticidade",
     "Mostrar que o access token funciona de outra sessão e que o logout por back-channel o invalida.",
     "O access token, usado em uma sessão sem cookies ou credenciais, respondeu 200 no userinfo, e a introspecção antes do logout retornou active true. Após o logout por back-channel, a introspecção retornou active false, o userinfo respondeu 401 e a renovação por refresh token retornou invalid_grant por sessão inativa.",
     "O token é do portador, de modo que vale de qualquer máquina até expirar ou ser revogado. O logout por back-channel encerra a sessão e invalida os tokens associados. Uma API que valida o JWT apenas localmente continuaria aceitando o token roubado até a expiração.",
     "Ao reduzir a validade para 120 segundos, o token emitido apresentou expires_in e exp menos iat iguais a 120 segundos; a configuração de 300 segundos foi restaurada. A introspecção permite verificar o estado atual do token mediante consulta ao servidor.",
     "Mitigações: tempo de vida curto, introspecção, rotação de refresh token, vínculo do token ao cliente (DPoP, RFC 9449) e uso de TLS."),
    ("C6", "Validação de redirect URI", "CWE-601 / A01, A02", "Tampering / Autenticidade",
     "Testar uma redirect URI não cadastrada e o efeito de cadastrar um curinga.",
     "A autorização com redirect_uri apontando para evil.localhost foi recusada com erro de redirect inválido, e a tela de erro retornou status 400. Com o curinga cadastrado temporariamente, o redirecionamento entregou o code ao endereço evil.localhost.",
     "O Keycloak compara a redirect_uri com a lista exata cadastrada e recusa qualquer URI não registrada. A URI exata é a defesa; o curinga reabre o risco de open redirect e roubo do code.",
     "Com o curinga, o code foi entregue a um endereço arbitrário, o que permite o roubo do code; a URI exata http://localhost:9999/callback foi restaurada logo após o teste.",
     "Evitar curingas em redirect URIs e manter a lista restrita ao estritamente necessário."),
    ("C7", "Força bruta no provedor de origem", "CWE-307 / A07", "Spoofing e Denial of Service / Disponibilidade",
     "Observar o bloqueio temporário após falhas sucessivas e a mensagem genérica de erro.",
     "Com a detecção de força bruta ligada e o cliente teste-senha, seis senhas erradas seguidas retornaram a mesma mensagem genérica de credenciais inválidas. Em seguida, a senha correta de bruno também foi recusada com a mesma mensagem, porque a conta estava temporariamente bloqueada.",
     "A detecção de força bruta bloqueia a conta por tempo determinado após o número configurado de falhas. A resposta genérica observada reduz a informação disponível para enumerar usuários; o teste realizado não comprova a ausência de outros canais de enumeração.",
     "O bloqueio por falhas é a defesa; o afrouxamento consistiria em desligá-lo, o que reabriria a tentativa exaustiva de senhas. O cliente teste-senha foi desabilitado ao final.",
     "O bloqueio pode ser usado para negar serviço a contas alheias; a RFC 9700 desaconselha o ROPC justamente por expor a senha diretamente ao cliente."),
]

# --------------------------------------------------------------- MFA
MFA = """\
O desafio de MFA foi implementado nos três níveis. No nível 1, a usuária carla recebeu a ação obrigatória de configurar o OTP no provedor de origem. No primeiro login federado, o provedor apresentou a tela de configuração do autenticador, com o segredo e os parâmetros de tempo e dígitos, e nos logins seguintes passou a pedir o código após a senha. A credencial OTP ficou registrada na conta da usuária.

No nível 2, em vez de configurar usuário por usuário, foi criado um fluxo de autenticação condicional. A partir de uma cópia do fluxo browser, o subfluxo de segundo fator passou a exigir o OTP apenas para quem tem o papel docentes, por meio do passo de condição por papel, mantido antes do passo de OTP. A condição de credencial configurada garante que o primeiro login de um docente ainda sem OTP não seja travado: a ação obrigatória cuida da configuração, e os logins seguintes passam a exigir o código. O fluxo foi vinculado como fluxo de navegador do realm. A demonstração confirmou que ana, discente, entra apenas com a senha, enquanto carla, docente, precisa do OTP.

No nível 3 a questão é se a garantia de autenticação chega ao token. Sem ajuste, o access token emitido pelo broker mantém acr igual a 1 mesmo após o segundo fator, de modo que quem consome o token não sabe que houve MFA. Para distinguir os dois casos, foi configurado o mapeamento de níveis de garantia no provedor de origem, com o subfluxo de OTP exigindo o nível 2, de modo que o docente que passa pelo OTP atinge acr 2 na origem. No broker, um mapeador importa o acr da origem para um atributo da conta federada, e um mapeador de atributo o repassa no token como o claim acr_origem. O resultado foi observado na prática: o token de ana traz acr_origem igual a 1 e o de carla traz acr_origem igual a 2, enquanto o acr do próprio broker permanece 1, porque o broker reemite a identidade com o seu próprio contexto de autenticação. Assim, o recurso que consome o token do broker consegue distinguir o login com e sem MFA pelo claim acr_origem.

A discussão que o roteiro propõe se resolve com essa observação. Em uma federação, a MFA acontece na origem, que é quem detém a credencial e o segundo fator, mas a decisão de acesso é do broker e do recurso. Por isso o sinal de que houve um segundo fator precisa ser transportado de forma explícita e confiável até o token, como foi feito com o acr_origem. O acr_origem é um indicador definido nesta configuração; os valores 1 e 2 não demonstram, por si só, conformidade com os níveis AAL do NIST SP 800-63-4. Essa equivalência exigiria avaliar todos os requisitos aplicáveis."""

# --------------------------------------------------------------- Conceitos + STRIDE
CONCEITOS = [
    ("Identificação, autenticação, autorização e federação (U4)", "Nome de usuário e sub; senha e OTP no provedor de origem; papéis no broker; confiança origem, broker e cliente."),
    ("Autenticidade e integridade (U1)", "Assinatura RS256, JWKS e iss; experimento C1 recusa token adulterado e alg none."),
    ("Confidencialidade e LGPD (U1)", "Claims mapeados na Parte A com justificativa de necessidade; tela de consentimento do Device Grant."),
    ("Não repúdio e rastreabilidade (U1)", "Eventos de usuário e de administração habilitados; registro do login federado, do reuso de code e da revogação."),
    ("Disponibilidade (U1)", "Bloqueio por força bruta como vetor de negação de serviço (C7)."),
    ("OWASP Top 10:2025 (U1/U2)", "A07 em C1 a C5 e C7; A01 em C1 e C6; A02 na discussão de curinga e Trust Email; A04 no uso de HTTP sem TLS."),
    ("Modelagem de ameaças STRIDE (U2)", "Modelo do fluxo federado no Quadro 4, com uma ameaça por categoria."),
    ("Controles lógicos e criptográficos (U3)", "PKCE, validação de JWT, introspecção, detecção de força bruta e TLS; o laboratório usa HTTP, e em produção o TLS é obrigatório."),
    ("MFA, RBAC, OAuth 2.0 e OIDC, JWT e Keycloak (U4)", "Partes A a C e desafio de MFA."),
]

STRIDE_MODELO = [
    ("Spoofing", "Atacante", "Reusar um code interceptado para obter tokens", "authorization code", "Ausência de prova de posse do cliente", "Personificação do usuário", "Testada em C2 e C3 (PKCE e uso único)"),
    ("Tampering", "Atacante", "Adulterar o payload do token para elevar papéis", "access token (F4)", "Confiança no conteúdo sem validar a assinatura", "Acesso indevido como gestor", "Testada em C1 (validação da assinatura)"),
    ("Repudiation", "Usuário ou atacante", "Negar ações por falta de registro", "Eventos (D2)", "Eventos desabilitados", "Perda de rastreabilidade", "Rastreabilidade ampliada por eventos; não repúdio não demonstrado"),
    ("Information Disclosure", "Parceiro", "Receber mais dados pessoais do que o necessário", "claims federados", "Mapeamento amplo de claims", "Exposição de dados pessoais", "Plausível: mitigada pela minimização na Parte A"),
    ("Denial of Service", "Atacante", "Bloquear contas alheias por tentativas forçadas", "login no IdP", "Bloqueio por falhas sem contexto", "Indisponibilidade de contas", "Testada em C7 (bloqueio e enumeração)"),
    ("Elevation of Privilege", "Atacante", "Forjar token sem assinatura (alg none)", "access token (F4)", "Aceitar algoritmo none", "Elevação a gestor", "Testada em C1 (lista fixa de algoritmos)"),
]

# --------------------------------------------------------------- Conclusão
CONCLUSAO = """\
O laboratório montou uma federação de credenciais completa entre dois Keycloaks e permitiu exercitar os protocolos de autenticação e autorização sem escrever nenhuma aplicação. A Parte A estabeleceu a confiança entre a origem e o broker e implementou o RBAC a partir de atributos federados, com atenção à minimização de dados. A Parte B percorreu os fluxos Authorization Code com PKCE e Device Grant, e a leitura dos tokens tornou concretas as diferenças entre ID token, access token e refresh token e o fato de que o broker reemite a identidade.

A Parte C confirmou, uma a uma, as defesas previstas. A validação da assinatura recusou tokens adulterados e sem assinatura; o uso único do code e o PKCE impediram o reuso e a interceptação; a regra de audiência restringiu o token ao destinatário correto; o logout invalidou o token roubado; a URI exata barrou o redirect manipulado; e o bloqueio por força bruta conteve a tentativa exaustiva de senhas, ao custo de um vetor de negação de serviço. O desafio de MFA mostrou que a garantia de autenticação só chega ao token quando é transportada de forma explícita, o que foi resolvido com o nível de garantia importado da origem.

A principal limitação é o uso de HTTP em todo o ambiente, adequado ao laboratório, mas inaceitável em produção, onde o TLS é obrigatório para proteger tokens e credenciais em trânsito. Para um cenário real, além do TLS, seriam necessários um banco de dados externo e persistente para os Keycloaks, alta disponibilidade dos provedores, gestão adequada de segredos fora de variáveis e arquivos locais e a revisão contínua dos claims federados à luz da finalidade. O trabalho reforçou que, em uma federação, a identidade é reemitida pelo broker e que cada decisão de confiança, de audiência e de tempo de vida tem efeito direto sobre a segurança do acesso."""

# Declaração de uso de IA (exigida pelo roteiro)
IA = """\
Ferramentas de inteligência artificial foram usadas como apoio na organização do texto, na revisão de redação e na automação de capturas de evidência e de diagramas. A configuração, os comandos e os resultados foram exercitados no ambiente local, e as evidências correspondentes constam da pasta trabalho3/evidencias. As decisões técnicas, a classificação das ameaças e as conclusões são de responsabilidade da equipe."""

BIB = [
    "BRASIL. Lei nº 13.709, de 14 de agosto de 2018. Lei Geral de Proteção de Dados Pessoais (LGPD). Brasília, DF: Presidência da República, 2018.",
    "DENNISS, W. et al. RFC 8628: OAuth 2.0 Device Authorization Grant. [S. l.]: IETF, 2019.",
    "FETT, D. et al. RFC 9449: OAuth 2.0 Demonstrating Proof of Possession (DPoP). [S. l.]: IETF, 2023.",
    "HARDT, D. (ed.). RFC 6749: The OAuth 2.0 Authorization Framework. [S. l.]: IETF, 2012.",
    "JONES, M.; BRADLEY, J.; SAKIMURA, N. RFC 7519: JSON Web Token (JWT). [S. l.]: IETF, 2015.",
    "KEYCLOAK. Server Administration Guide. [S. l.]: Keycloak, 2026. Disponível em: https://www.keycloak.org/documentation. Acesso em: 29 nov. 2026.",
    "LODDERSTEDT, T. et al. RFC 9700: Best Current Practice for OAuth 2.0 Security. [S. l.]: IETF, 2025.",
    "NATIONAL INSTITUTE OF STANDARDS AND TECHNOLOGY. SP 800-63-4: Digital Identity Guidelines. Gaithersburg: NIST, 2025.",
    "OPENID FOUNDATION. OpenID Connect Core 1.0. [S. l.]: OpenID Foundation, 2014. Disponível em: https://openid.net/specs/openid-connect-core-1_0.html. Acesso em: 29 nov. 2026.",
    "OWASP FOUNDATION. OWASP Top 10:2025. [S. l.]: OWASP Foundation, 2025. Disponível em: https://owasp.org. Acesso em: 29 nov. 2026.",
    "RICHER, J. (ed.). RFC 7662: OAuth 2.0 Token Introspection. [S. l.]: IETF, 2015.",
    "SAKIMURA, N.; BRADLEY, J.; AGARWAL, N. RFC 7636: Proof Key for Code Exchange by OAuth Public Clients. [S. l.]: IETF, 2015.",
    "SHEFFER, Y.; HARDT, D.; JONES, M. RFC 8725: JSON Web Token Best Current Practices. [S. l.]: IETF, 2020.",
]
