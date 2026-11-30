# =====================================================================
# Trabalho M3 - Comandos da Equipe (bash, Git Bash no Windows, WSL, Linux)
# NAO execute o arquivo inteiro de uma vez: copie bloco a bloco.
# Todos os segredos e senhas estao substituidos por marcadores.
# =====================================================================

# ---------- 0. Variaveis (substitua pelos valores copiados localmente)
BROKER=http://broker.localhost:8080/realms/portal/protocol/openid-connect
IDP=http://idp.localhost:8081/realms/univali/protocol/openid-connect
CLIENTE=cliente-teste
SEGREDO='<SEGREDO_CLIENTE_TESTE>'
API=api-notas
SEGREDO_API='<SEGREDO_API_NOTAS>'
REDIRECT=http://localhost:9999/callback
LAB="python ferramentas/oidc_lab.py"

# ---------- B1. Documentos de descoberta e chaves publicas
curl -s http://broker.localhost:8080/realms/portal/.well-known/openid-configuration
curl -s $BROKER/certs
curl -s http://idp.localhost:8081/realms/univali/protocol/openid-connect/certs

# ---------- B2. Authorization Code + PKCE (ana, bruno, carla)
eval "$($LAB pkce)"
echo "$BROKER/auth?client_id=$CLIENTE&response_type=code&scope=openid%20profile%20email&redirect_uri=$REDIRECT&state=xyz123&code_challenge=$CHALLENGE&code_challenge_method=S256"
CODE='<COLE_O_CODE_DA_BARRA_DE_ENDERECO>'
curl -s -u "$CLIENTE:$SEGREDO" -d grant_type=authorization_code -d "code=$CODE" \
     -d "redirect_uri=$REDIRECT" -d "code_verifier=$VERIFIER" $BROKER/token > tokens.json
AT=$($LAB campo access_token < tokens.json)
RT=$($LAB campo refresh_token < tokens.json)
IDT=$($LAB campo id_token < tokens.json)
$LAB decodificar "$AT"
$LAB decodificar "$IDT"

# ---------- B3. Fluxo de dispositivo (RFC 8628)
eval "$($LAB pkce)"
curl -s -u "$CLIENTE:$SEGREDO" -d scope=openid -d "code_challenge=$CHALLENGE" \
     -d code_challenge_method=S256 $BROKER/auth/device > device.json
cat device.json
DEVICE_CODE=$($LAB campo device_code < device.json)
# Antes do login -> authorization_pending; aguarde >5s apos consentimento -> tokens:
curl -s -u "$CLIENTE:$SEGREDO" -d grant_type=urn:ietf:params:oauth:grant-type:device_code \
     -d "device_code=$DEVICE_CODE" -d "code_verifier=$VERIFIER" $BROKER/token

# ---------- B4. Userinfo, introspeccao e refresh
curl -s -H "Authorization: Bearer $AT" $BROKER/userinfo
curl -s -u "$API:$SEGREDO_API" -d "token=$AT" $BROKER/token/introspect
curl -s -u "$CLIENTE:$SEGREDO" -d grant_type=refresh_token -d "refresh_token=$RT" $BROKER/token

# ---------- C1. Token adulterado e alg=none
FALSO=$($LAB adulterar "$AT" '{"realm_access":{"roles":["gestor"]}}')
NONE=$($LAB forjar-none "$AT" '{"realm_access":{"roles":["gestor"]}}')
$LAB decodificar "$FALSO"
curl -s -o /dev/null -w "userinfo FALSO: %{http_code}\n" -H "Authorization: Bearer $FALSO" $BROKER/userinfo
curl -s -u "$API:$SEGREDO_API" -d "token=$NONE" $BROKER/token/introspect

# ---------- C2. Reuso do authorization code
# Repita o B2 para obter um CODE2 novo, troque a 1a vez e confirme active: true.
# Depois reenvie o MESMO CODE2 e consulte o AT anterior na introspeccao:
curl -s -u "$CLIENTE:$SEGREDO" -d grant_type=authorization_code -d "code=$CODE2" \
     -d "redirect_uri=$REDIRECT" -d "code_verifier=$VERIFIER" $BROKER/token
curl -s -u "$API:$SEGREDO_API" -d "token=$AT_ANTERIOR" $BROKER/token/introspect

# ---------- C3. PKCE contra interceptacao do code
# (a) code_verifier diferente:
curl -s -u "$CLIENTE:$SEGREDO" -d grant_type=authorization_code -d "code=$CODE3A" \
     -d "redirect_uri=$REDIRECT" -d "code_verifier=VERIFIER_ERRADO_TESTE" $BROKER/token
# (b) sem code_verifier:
curl -s -u "$CLIENTE:$SEGREDO" -d grant_type=authorization_code -d "code=$CODE3B" \
     -d "redirect_uri=$REDIRECT" $BROKER/token

# ---------- C4. Audiencia do token
# Desative temporariamente o mapper audiencia-api-notas, obtenha novo AT e consulte:
curl -s -u "$API:$SEGREDO_API" -d "token=$AT_SEM_AUD" $BROKER/token/introspect   # active: false
# Restaure o mapper (python configuracao/configurar_experimentos.py mapper_audiencia True),
# obtenha um AT novo pelo B2 e confirme que a audiencia voltou:
curl -s -u "$API:$SEGREDO_API" -d "token=$AT_COM_AUD" $BROKER/token/introspect   # active: true

# ---------- C5. Roubo de token e revogacao por logout back-channel
curl -s -o /dev/null -w "logout: %{http_code}\n" -u "$CLIENTE:$SEGREDO" -d "refresh_token=$RT" $BROKER/logout
curl -s -u "$API:$SEGREDO_API" -d "token=$AT" $BROKER/token/introspect
curl -s -o /dev/null -w "userinfo: %{http_code}\n" -H "Authorization: Bearer $AT" $BROKER/userinfo
curl -s -u "$CLIENTE:$SEGREDO" -d grant_type=refresh_token -d "refresh_token=$RT" $BROKER/token
# Tempo de vida curto: reduza o Access Token Lifespan para 120 s
# (python configuracao/configurar_experimentos.py tempo_access_token 120), repita o B2 e confira:
python ferramentas/filtrar_json.py token_type expires_in < tokens.json          # expires_in: 120
# Restaure em seguida: python configuracao/configurar_experimentos.py tempo_access_token 300

# ---------- C6. Validacao de redirect_uri
# Abra esta URL no navegador: com a URI exata cadastrada, o broker recusa (Invalid parameter: redirect_uri).
echo "$BROKER/auth?client_id=$CLIENTE&response_type=code&scope=openid&redirect_uri=http://evil.localhost:6666/callback&state=evil&code_challenge=$CHALLENGE&code_challenge_method=S256"
# Afrouxamento temporario: python configuracao/configurar_experimentos.py redirect_curinga True
# Repita a URL: apos o login o code chega em http://evil.localhost:6666/callback?code=...
# Restaure a URI exata: python configuracao/configurar_experimentos.py redirect_curinga False

# ---------- C7. Forca bruta no IdP de origem (habilitar teste-senha apenas durante o teste)
for s in a1 b2 c3 d4 e5 f6; do
  curl -s -d client_id=teste-senha -d grant_type=password -d username=bruno -d "password=$s" $IDP/token; echo
done
curl -s -d client_id=teste-senha -d grant_type=password -d username=bruno -d 'password=<SENHA_CORRETA_BRUNO>' $IDP/token; echo

# Ao final: desabilite o teste-senha e limpe o bloqueio do bruno
# (python configuracao/configurar_experimentos.py cliente_teste_senha False; ... limpar_bloqueio bruno)

# ---------- Desafio MFA (niveis 1 a 3)
# Configuracao: python configuracao/desafio_mfa.py
# Repita o B2 com ana (so senha) e com carla (senha + OTP) e compare o nivel de garantia da origem:
$LAB decodificar "$AT" | grep -E '"(acr|acr_origem)"'
# ana:   acr "1", acr_origem "1"
# carla: acr "1", acr_origem "2"   (o acr do broker continua 1; acr_origem traz o nivel da origem)
