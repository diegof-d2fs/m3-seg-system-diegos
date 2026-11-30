"""Coleta das evidências das Partes B e C, do desafio MFA e da Seção 9.

Uso (Git Bash, a partir de trabalho3/):
    set -a; . ../../.trabalho/lab.env; . ../../.trabalho/segredos.env; set +a
    python automacao/coletar.py b1 b2 b4 b3 ...

As evidências versionadas (mascaradas) vão para evidencias/; a saída bruta e o estado
entre etapas ficam em TRABALHO_BRUTO (padrão: ../../.trabalho/bruto), fora do Git.
"""
import base64
import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "configuracao"))

from navegador import Navegador, carimbo  # noqa: E402
from terminal import Terminal, TRABALHO3  # noqa: E402
from mascara import mascarar  # noqa: E402

EVID = TRABALHO3 / "evidencias"
BRUTO = Path(os.environ.get("TRABALHO_BRUTO", TRABALHO3.parents[1] / ".trabalho" / "bruto"))
ESTADO = BRUTO / "estado.json"
LAB = f"python {(TRABALHO3 / 'ferramentas' / 'oidc_lab.py').as_posix()}"
JSONF = f"python {(TRABALHO3 / 'ferramentas' / 'filtrar_json.py').as_posix()}"

AMBIENTE = {
    "BROKER": "http://broker.localhost:8080/realms/portal/protocol/openid-connect",
    "IDP": "http://idp.localhost:8081/realms/univali/protocol/openid-connect",
    "CLIENTE": "cliente-teste", "API": "api-notas",
    "REDIRECT": "http://localhost:9999/callback",
    "LAB": LAB, "JSON": JSONF, "PYTHONIOENCODING": "utf-8",
}
SENHAS = {"ana": "SENHA_ANA", "bruno": "SENHA_BRUNO", "carla": "SENHA_CARLA"}


def carregar():
    return json.loads(ESTADO.read_text(encoding="utf-8")) if ESTADO.exists() else {}


def salvar(estado):
    ESTADO.write_text(json.dumps(estado, indent=1, ensure_ascii=False), encoding="utf-8")


def payload(jwt):
    parte = jwt.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(parte + "=" * (-len(parte) % 4)))


def header(jwt):
    parte = jwt.split(".")[0]
    return json.loads(base64.urlsafe_b64decode(parte + "=" * (-len(parte) % 4)))


def guardar_token(nome, jwt):
    (EVID / "tokens").mkdir(parents=True, exist_ok=True)
    dados = {"cabecalho": header(jwt), "payload": payload(jwt)}
    (EVID / "tokens" / f"{nome}.json").write_text(json.dumps(dados, indent=2, ensure_ascii=False),
                                                  encoding="utf-8")
    return dados


def ler_env(arquivo):
    vals = {}
    for linha in (BRUTO / arquivo).read_text(encoding="utf-8").splitlines():
        if "=" in linha:
            k, v = linha.split("=", 1)
            vals[k.strip()] = v.strip().strip("'")
    return vals


class Coleta:
    def __init__(self):
        self.nav = Navegador(EVID / "navegador")
        self.term = Terminal(EVID / "terminal", BRUTO, self.nav, AMBIENTE)
        self.estado = carregar()

    # ------------------------------------------------------------------ util
    def pkce(self, nome):
        """eval "$($LAB pkce)" e guarda VERIFIER/CHALLENGE para os blocos seguintes."""
        self.term.rodar(nome + "_pkce", [
            'eval "$($LAB pkce)"',
            f'@printf "VERIFIER=%s\\nCHALLENGE=%s\\n" "$VERIFIER" "$CHALLENGE" > {nome}.pkce',
            'echo "$BROKER/auth?client_id=$CLIENTE&response_type=code&scope=openid%20profile%20email'
            '&redirect_uri=$REDIRECT&state=xyz123&code_challenge=$CHALLENGE&code_challenge_method=S256"',
        ])
        v = ler_env(f"{nome}.pkce")
        url = (f"{AMBIENTE['BROKER']}/auth?client_id=cliente-teste&response_type=code"
               f"&scope=openid%20profile%20email&redirect_uri={AMBIENTE['REDIRECT']}&state=xyz123"
               f"&code_challenge={v['CHALLENGE']}&code_challenge_method=S256")
        return v, url

    def obter_code(self, nome, usuario, url, **kw):
        s = self.nav.sessao(nome, otp_segredos=self.estado.setdefault("otp", {}), **kw)
        s.abrir(url, "broker_login")
        s.login_federado(usuario, os.environ[SENHAS[usuario]])
        code = s.code()
        s.fechar()
        salvar(self.estado)
        return code, s

    def trocar(self, nome, code, verifier, extra=None, mostrar=None):
        self.term.env["VERIFIER"] = verifier
        cmds = [f"CODE='{code}'",
                'curl -s -u "$CLIENTE:$SEGREDO" -d grant_type=authorization_code -d "code=$CODE" '
                '-d "redirect_uri=$REDIRECT" -d "code_verifier=$VERIFIER" $BROKER/token > tokens.json',
                f"@cp tokens.json {nome}.tokens.json",
                'AT=$($LAB campo access_token < tokens.json)',
                'RT=$($LAB campo refresh_token < tokens.json)',
                'IDT=$($LAB campo id_token < tokens.json)'] + (extra or [])
        blocos = self.term.rodar(nome, cmds, mostrar=mostrar)
        tokens = json.loads((BRUTO / f"{nome}.tokens.json").read_text(encoding="utf-8"))
        return tokens, blocos

    # ------------------------------------------------------------------- B1
    def b1(self):
        disc = "http://broker.localhost:8080/realms/portal/.well-known/openid-configuration"
        campos = ("issuer authorization_endpoint token_endpoint device_authorization_endpoint "
                  "introspection_endpoint userinfo_endpoint end_session_endpoint jwks_uri "
                  "grant_types_supported code_challenge_methods_supported "
                  "id_token_signing_alg_values_supported")
        self.term.rodar("b1_descoberta_broker", [f"curl -s {disc} | $JSON {campos}"])
        self.term.rodar("b1_chaves", [
            "curl -s $BROKER/certs | $JSON --chaves",
            "curl -s http://idp.localhost:8081/realms/univali/protocol/openid-connect/certs | $JSON --chaves",
            "curl -s http://idp.localhost:8081/realms/univali/.well-known/openid-configuration | $JSON issuer",
        ])

    # ------------------------------------------------------------------- B2
    def b2(self, usuario):
        nome = f"b2_{usuario}"
        v, url = self.pkce(nome)
        code, sessao = self.obter_code(nome, usuario, url)
        if not code:
            raise SystemExit(f"{usuario}: callback sem code")
        tokens, _ = self.trocar(nome + "_troca", code, v["VERIFIER"], extra=[
            '$LAB decodificar "$AT"', '$LAB decodificar "$IDT"'])
        if "access_token" not in tokens:
            raise SystemExit(f"{usuario}: troca falhou: {tokens}")
        at = guardar_token(f"{usuario}_access_token", tokens["access_token"])
        guardar_token(f"{usuario}_id_token", tokens["id_token"])
        guardar_token(f"{usuario}_refresh_token", tokens["refresh_token"])
        self.estado.setdefault("tokens", {})[usuario] = tokens
        salvar(self.estado)
        p = at["payload"]
        print(f"{usuario}: roles={p.get('realm_access', {}).get('roles')} matricula={p.get('matricula')} "
              f"idp={p.get('identity_provider')} aud={p.get('aud')} acr={p.get('acr')} "
              f"email_verified={p.get('email_verified')}")

    # ------------------------------------------------------------------- B4
    def b4(self, usuario="ana"):
        t = self.estado["tokens"][usuario]
        self.term.env.update({"AT": t["access_token"], "RT": t["refresh_token"]})
        self.term.rodar("b4_userinfo_introspeccao", [
            'curl -s -H "Authorization: Bearer $AT" $BROKER/userinfo',
            'curl -s -u "$API:$SEGREDO_API" -d "token=$AT" $BROKER/token/introspect | '
            '$JSON active client_id username aud realm_access matricula identity_provider exp iat token_type',
        ])
        self.term.rodar("b4_refresh", [
            'curl -s -u "$CLIENTE:$SEGREDO" -d grant_type=refresh_token -d "refresh_token=$RT" $BROKER/token '
            '> renovado.json',
            '$JSON token_type expires_in refresh_expires_in scope < renovado.json',
            '$LAB decodificar "$($LAB campo access_token < renovado.json)" | grep -E \'"(iat|exp|sid|session_state)"\'',
            '$LAB decodificar "$AT" | grep -E \'"(iat|exp|sid|session_state)"\'',
        ])

    # ------------------------------------------------------------------- B3
    def b3(self, usuario="bruno"):
        self.term.rodar("b3_device_inicio", [
            'eval "$($LAB pkce)"',
            '@printf "VERIFIER=%s\\n" "$VERIFIER" > b3.pkce',
            'curl -s -u "$CLIENTE:$SEGREDO" -d scope=openid -d "code_challenge=$CHALLENGE" '
            '-d code_challenge_method=S256 $BROKER/auth/device > device.json',
            'cat device.json',
            'DEVICE_CODE=$($LAB campo device_code < device.json)',
            '@echo "$DEVICE_CODE" > b3.device_code',
            'curl -s -u "$CLIENTE:$SEGREDO" -d grant_type=urn:ietf:params:oauth:grant-type:device_code '
            '-d "device_code=$DEVICE_CODE" -d "code_verifier=$VERIFIER" $BROKER/token',
        ])
        dev = json.loads((BRUTO / "device.json").read_text(encoding="utf-8"))
        s = self.nav.sessao("b3_" + usuario, otp_segredos=self.estado.setdefault("otp", {}))
        s.abrir(dev["verification_uri_complete"], "verificacao")
        s.login_federado(usuario, os.environ[SENHAS[usuario]])
        s.fechar()
        time.sleep(6)  # intervalo mínimo de polling informado pelo servidor
        self.term.env["VERIFIER"] = ler_env("b3.pkce")["VERIFIER"]
        self.term.env["DEVICE_CODE"] = (BRUTO / "b3.device_code").read_text().strip()
        self.term.rodar("b3_device_tokens", [
            'curl -s -u "$CLIENTE:$SEGREDO" -d grant_type=urn:ietf:params:oauth:grant-type:device_code '
            '-d "device_code=$DEVICE_CODE" -d "code_verifier=$VERIFIER" $BROKER/token > device_tokens.json',
            '$JSON token_type expires_in scope < device_tokens.json',
            '$LAB decodificar "$($LAB campo access_token < device_tokens.json)" | '
            'grep -E \'"(azp|preferred_username|identity_provider|matricula|aud)"\'',
        ])

    # ------------------------------------------------------------------- C1
    def c1(self, usuario="ana"):
        """Decodificar não é validar: payload adulterado e token alg:none."""
        t = self.estado["tokens"][usuario]
        self.term.env["AT"] = t["access_token"]
        self.term.rodar("c1_decodificar_nao_e_validar", [
            'FALSO=$($LAB adulterar "$AT" \'{"realm_access":{"roles":["gestor"]}}\')',
            'NONE=$($LAB forjar-none "$AT" \'{"realm_access":{"roles":["gestor"]}}\')',
            '$LAB decodificar "$FALSO" | grep -A3 realm_access',
            'curl -s -o /dev/null -w "userinfo FALSO (assinatura adulterada): %{http_code}\\n" '
            '-H "Authorization: Bearer $FALSO" $BROKER/userinfo',
            'curl -s -o /dev/null -w "userinfo NONE (alg:none): %{http_code}\\n" '
            '-H "Authorization: Bearer $NONE" $BROKER/userinfo',
            'echo -n "introspeccao FALSO: "; curl -s -u "$API:$SEGREDO_API" -d "token=$FALSO" '
            '$BROKER/token/introspect | $JSON active',
            'echo -n "introspeccao NONE: "; curl -s -u "$API:$SEGREDO_API" -d "token=$NONE" '
            '$BROKER/token/introspect | $JSON active',
        ])

    # ------------------------------------------------------------------- C2
    def c2(self, usuario="ana"):
        """Reuso do authorization code: invalid_grant e revogação do token já emitido."""
        nome = "c2_reuso"
        v, url = self.pkce(nome)
        code, _ = self.obter_code(nome, usuario, url)
        self.term.env["VERIFIER"] = v["VERIFIER"]
        self.term.env["CODE2"] = code
        self.term.rodar("c2_reuso_code", [
            '@CODE2="$CODE2"',
            'curl -s -u "$CLIENTE:$SEGREDO" -d grant_type=authorization_code -d "code=$CODE2" '
            '-d "redirect_uri=$REDIRECT" -d "code_verifier=$VERIFIER" $BROKER/token > c2a.json',
            'AT2=$($LAB campo access_token < c2a.json)',
            'echo -n "1a troca -> introspeccao: "; curl -s -u "$API:$SEGREDO_API" -d "token=$AT2" '
            '$BROKER/token/introspect | $JSON active',
            'echo "--- reenvio do MESMO code ---"',
            'curl -s -u "$CLIENTE:$SEGREDO" -d grant_type=authorization_code -d "code=$CODE2" '
            '-d "redirect_uri=$REDIRECT" -d "code_verifier=$VERIFIER" $BROKER/token | $JSON error error_description',
            'echo -n "token da 1a troca apos o reuso: "; curl -s -u "$API:$SEGREDO_API" -d "token=$AT2" '
            '$BROKER/token/introspect | $JSON active',
        ])

    # ------------------------------------------------------------------- C3
    def c3(self, usuario="ana"):
        """PKCE contra interceptação do code: verifier errado e sem verifier."""
        nome = "c3_pkce"
        v, url = self.pkce(nome)
        code, _ = self.obter_code(nome, usuario, url)
        self.term.env["CODE3"] = code
        self.term.rodar("c3_pkce_interceptacao", [
            '@CODE3="$CODE3"',
            'echo "(a) code_verifier diferente do usado no code_challenge:"',
            'curl -s -u "$CLIENTE:$SEGREDO" -d grant_type=authorization_code -d "code=$CODE3" '
            '-d "redirect_uri=$REDIRECT" -d "code_verifier=verifier-de-atacante-sem-relacao-com-o-challenge" '
            '$BROKER/token | $JSON error error_description',
            'echo "(b) sem code_verifier:"',
            'curl -s -u "$CLIENTE:$SEGREDO" -d grant_type=authorization_code -d "code=$CODE3" '
            '-d "redirect_uri=$REDIRECT" $BROKER/token | $JSON error error_description',
        ])

    # ------------------------------------------------------------------- C4
    def c4(self, usuario="ana"):
        """Audiência do token: com o mapper audiencia-api-notas desativado, introspecção volta active:false."""
        from configurar_experimentos import mapper_audiencia
        mapper_audiencia(ativo=False)
        nome = "c4_sem_aud"
        v, url = self.pkce(nome)
        code, _ = self.obter_code(nome, usuario, url)
        tokens, _ = self.trocar(nome + "_troca", code, v["VERIFIER"], mostrar=[])
        self.term.env["AT_SEM_AUD"] = tokens["access_token"]
        guardar_token("c4_access_token_sem_aud", tokens["access_token"])
        self.term.rodar("c4_audiencia", [
            'echo "aud do token emitido sem o mapper:"',
            '$LAB decodificar "$AT_SEM_AUD" | grep -A3 \'"aud"\'',
            'echo -n "introspeccao pelo api-notas: "; curl -s -u "$API:$SEGREDO_API" -d "token=$AT_SEM_AUD" '
            '$BROKER/token/introspect | $JSON active',
        ])
        mapper_audiencia(ativo=True)
        self.term.rodar("c4_audiencia_restaurado", [
            'echo "mapper audiencia-api-notas restaurado (ver parte A)"'])

    # ------------------------------------------------------------------- C5
    def c5(self, usuario="bruno"):
        """Roubo e reuso de token; revogação por logout back-channel."""
        nome = "c5_roubo"
        v, url = self.pkce(nome)
        code, _ = self.obter_code(nome, usuario, url)
        tokens, _ = self.trocar(nome + "_troca", code, v["VERIFIER"], mostrar=[])
        self.term.env.update({"AT": tokens["access_token"], "RT": tokens["refresh_token"]})
        self.term.rodar("c5_roubo_revogacao", [
            'echo "1) token copiado para outra sessao do shell, sem nenhum cookie/credencial (bearer token):"',
            '(unset SEGREDO SEGREDO_API; curl -s -o /dev/null '
            '-w "userinfo (so o token, nova sessao): %{http_code}\\n" '
            '-H "Authorization: Bearer $AT" $BROKER/userinfo)',
            'echo -n "introspeccao antes do logout: "; curl -s -u "$API:$SEGREDO_API" -d "token=$AT" '
            '$BROKER/token/introspect | $JSON active',
            'echo "2) logout back-channel (encerra a sessao):"',
            'curl -s -o /dev/null -w "logout: %{http_code}\\n" -u "$CLIENTE:$SEGREDO" '
            '-d "refresh_token=$RT" $BROKER/logout',
            'echo "3) depois do logout:"',
            'echo -n "introspeccao: "; curl -s -u "$API:$SEGREDO_API" -d "token=$AT" '
            '$BROKER/token/introspect | $JSON active',
            'curl -s -o /dev/null -w "userinfo: %{http_code}\\n" -H "Authorization: Bearer $AT" $BROKER/userinfo',
            'echo -n "refresh: "; curl -s -u "$CLIENTE:$SEGREDO" -d grant_type=refresh_token '
            '-d "refresh_token=$RT" $BROKER/token | $JSON error error_description',
        ])

    # ------------------------------------------------------------------- C6
    def c6(self, usuario="ana"):
        """Validação de redirect URI: URI não cadastrada é recusada; curinga reabre o risco."""
        v, url = self.pkce("c6_redirect")
        evil = (f"{AMBIENTE['BROKER']}/auth?client_id=cliente-teste&response_type=code&scope=openid"
                f"&redirect_uri=http://evil.localhost:6666/callback&state=evil"
                f"&code_challenge={v['CHALLENGE']}&code_challenge_method=S256")
        s = self.nav.sessao("c6_redirect_recusado")
        s.abrir(evil, "redirect_invalido")
        s.fechar()
        self.term.rodar("c6_redirect_uri", [
            'echo "redirect_uri nao cadastrada (evil.localhost:6666):"',
            'curl -s -o /dev/null -w "status da tela de erro: %{http_code}\\n" '
            '"$BROKER/auth?client_id=$CLIENTE&response_type=code&scope=openid'
            '&redirect_uri=http://evil.localhost:6666/callback&state=evil'
            f'&code_challenge={v["CHALLENGE"]}&code_challenge_method=S256"',
        ])

    # ----------------------------------------------- complementos de C4, C5 e C6
    def c4r(self, usuario="ana"):
        """C4, restauração: com o mapper de volta, novo token traz api-notas no aud e active true."""
        nome = "c4_restaurado"
        v, url = self.pkce(nome)
        code, _ = self.obter_code(nome, usuario, url)
        tokens, _ = self.trocar(nome + "_troca", code, v["VERIFIER"], mostrar=[])
        self.term.env["AT_COM_AUD"] = tokens["access_token"]
        self.term.rodar("c4_audiencia_restaurada", [
            'echo "aud do token emitido com o mapper restaurado:"',
            '$LAB decodificar "$AT_COM_AUD" | grep -A3 \'"aud"\'',
            'echo -n "introspeccao pelo api-notas: "; curl -s -u "$API:$SEGREDO_API" -d "token=$AT_COM_AUD" '
            '$BROKER/token/introspect | $JSON active',
        ])

    def c5t(self, usuario="bruno"):
        """C5, passo 3: Access Token Lifespan reduzido para 2 minutos e medido no token."""
        from configurar_experimentos import tempo_access_token
        tempo_access_token(120)
        try:
            nome = "c5_tempo_vida"
            v, url = self.pkce(nome)
            code, _ = self.obter_code(nome, usuario, url)
            tokens, _ = self.trocar(nome + "_troca", code, v["VERIFIER"], mostrar=[])
            self.term.env["AT_CURTO"] = tokens["access_token"]
            self.term.rodar("c5_tempo_de_vida", [
                'echo "Access Token Lifespan do realm portal reduzido para 120 s"',
                '$JSON token_type expires_in < ' + nome + '_troca.tokens.json',
                'echo "validade medida no token (exp - iat):"; '
                'python -c "import sys,json,base64;p=sys.argv[1].split(\'.\')[1];'
                'd=json.loads(base64.urlsafe_b64decode(p+\'=\'*(-len(p)%4)));print(d[\'exp\']-d[\'iat\'],\'s\')" "$AT_CURTO"',
            ])
        finally:
            tempo_access_token(300)

    def c6w(self, usuario="ana"):
        """C6 afrouxado: com o curinga cadastrado, o code é entregue ao endereço do atacante."""
        from configurar_experimentos import redirect_curinga
        redirect_curinga(True)
        try:
            v, _ = self.pkce("c6_curinga")
            evil = (f"{AMBIENTE['BROKER']}/auth?client_id=cliente-teste&response_type=code&scope=openid"
                    f"&redirect_uri=http://evil.localhost:6666/callback&state=evil"
                    f"&code_challenge={v['CHALLENGE']}&code_challenge_method=S256")
            s = self.nav.sessao("c6_curinga", otp_segredos=self.estado.setdefault("otp", {}),
                                retorno="http://evil.localhost:6666/callback")
            s.abrir(evil, "broker_login")
            s.login_federado(usuario, os.environ[SENHAS[usuario]])
            entregue = s.callback
            s.fechar()
            (EVID / "terminal" / "c6_curinga.txt").write_text(
                f"# {carimbo()}\nredirect URIs do cliente-teste temporariamente = ['*']\n"
                f"code entregue em: {mascarar(entregue or '(nao entregue)')}\n"
                f"redirect URI exata restaurada: http://localhost:9999/callback\n", encoding="utf-8")
            print("C6 curinga ->", mascarar(entregue or "(nao entregue)"))
        finally:
            redirect_curinga(False)

    # ------------------------------------------------------------------- C7
    def c7(self):
        """Força bruta no IdP de origem com bloqueio temporário após 5 falhas (cliente teste-senha, ROPC)."""
        from configurar_experimentos import cliente_teste_senha, brute_force
        cliente_teste_senha(ativo=True)
        brute_force(ativo=True)
        self.term.env["SENHA_CORRETA_BRUNO"] = os.environ["SENHA_BRUNO"]
        self.term.rodar("c7_forca_bruta", [
            'echo "6 senhas erradas seguidas:"',
            'for s in a1 b2 c3 d4 e5 f6; do '
            'printf "tentativa %s -> " "$s"; '
            'curl -s -d client_id=teste-senha -d grant_type=password -d username=bruno '
            '-d "password=$s" $IDP/token | $JSON error error_description; done',
            'echo "agora a senha CORRETA do bruno:"',
            'curl -s -d client_id=teste-senha -d grant_type=password -d username=bruno '
            '-d "password=$SENHA_CORRETA_BRUNO" $IDP/token | $JSON error error_description access_token',
        ])
        estado_user = self._estado_usuario("bruno")
        (EVID / "terminal" / "c7_estado_bruno.txt").write_text(
            f"# {carimbo()}\nUsers > bruno (realm univali) apos a forca bruta:\n"
            f"enabled={estado_user['enabled']}\n", encoding="utf-8")
        cliente_teste_senha(ativo=False)

    # --------------------------------------------------------------- MFA
    def mfa(self, _=None):
        """Nível 1 e 2: carla configura OTP e precisa dele; ana entra só com senha.
        Nível 3: acr/amr de origem chegam ao token do broker (acr_origem, amr_origem)."""
        otp = self.estado.setdefault("otp", {})
        # Começa do zero: remove qualquer OTP anterior da carla e repõe a Required action,
        # para que a tela de configuração do TOTP apareça e o segredo seja capturado nesta execução.
        from kc import idp_admin
        kc = idp_admin()
        carla = kc.user("univali", "carla")
        for cr in kc.get(f"/univali/users/{carla['id']}/credentials"):
            if cr["type"] == "otp":
                kc.delete(f"/univali/users/{carla['id']}/credentials/{cr['id']}")
        acoes = set(carla.get("requiredActions") or []) | {"CONFIGURE_TOTP"}
        kc.put(f"/univali/users/{carla['id']}", {**carla, "requiredActions": list(acoes)})
        otp.pop("carla", None)
        # Carla: primeiro login federado faz a configuração do TOTP (Required action) e, no
        # mesmo fluxo, pede o código. As telas são capturadas pelo navegador.
        v, url = self.pkce("mfa_carla_setup")
        s = self.nav.sessao("mfa_carla_setup", otp_segredos=otp)
        s.abrir(url, "broker_login")
        code = s.login_federado("carla", os.environ["SENHA_CARLA"])
        s.fechar()
        salvar(self.estado)
        if not code:
            raise SystemExit("carla: setup de OTP não concluiu")
        # Segundo login da carla: agora o IdP pede o OTP após a senha (sem reconfigurar).
        v2, url2 = self.pkce("mfa_carla")
        code2, _ = self.obter_code("mfa_carla", "carla", url2)
        tok_carla, _ = self.trocar("mfa_carla_troca", code2, v2["VERIFIER"], extra=[
            '$LAB decodificar "$AT" | grep -E \'"(acr|acr_origem)"\''], mostrar=[5])
        # Ana: entra só com senha (discente não cai no subfluxo de OTP).
        v3, url3 = self.pkce("mfa_ana")
        code3, sa = self.obter_code("mfa_ana", "ana", url3)
        tok_ana, _ = self.trocar("mfa_ana_troca", code3, v3["VERIFIER"], extra=[
            '$LAB decodificar "$AT" | grep -E \'"(acr|acr_origem)"\''], mostrar=[5])
        guardar_token("mfa_carla_access_token", tok_carla["access_token"])
        guardar_token("mfa_ana_access_token", tok_ana["access_token"])
        pa, pc = payload(tok_ana["access_token"]), payload(tok_carla["access_token"])
        resumo = {
            "ana": {"vinculo": "discente", "acr": pa.get("acr"), "acr_origem": pa.get("acr_origem")},
            "carla": {"vinculo": "docente", "acr": pc.get("acr"), "acr_origem": pc.get("acr_origem")},
        }
        (EVID / "tokens" / "mfa_resumo_acr_amr.json").write_text(
            json.dumps(resumo, indent=2, ensure_ascii=False), encoding="utf-8")
        print("MFA:", json.dumps(resumo, ensure_ascii=False))

    def _estado_usuario(self, username):
        from kc import idp_admin
        kc = idp_admin()
        return kc.user("univali", username)

    def fechar(self):
        salvar(self.estado)
        self.nav.fechar()


def main():
    passos = sys.argv[1:]
    c = Coleta()
    try:
        for p in passos:
            nome, _, arg = p.partition(":")
            print(f"== {p} ({carimbo()})")
            fn = getattr(c, nome)
            fn(arg) if arg else fn()
    finally:
        c.fechar()


if __name__ == "__main__":
    main()
