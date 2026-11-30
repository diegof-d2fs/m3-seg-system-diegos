"""
filtrar_json.py - mostra apenas os campos pedidos de uma resposta JSON (substitui o jq,
que não vem no Git Bash). Sem dependências externas.

  curl -s .../openid-configuration | python ferramentas/filtrar_json.py issuer token_endpoint
  curl -s $BROKER/certs | python ferramentas/filtrar_json.py --chaves
"""
import json
import sys


def main():
    dados = json.load(sys.stdin)
    args = sys.argv[1:]
    if args == ["--chaves"]:
        for k in dados.get("keys", []):
            print(f"kid={k.get('kid')}  kty={k.get('kty')}  alg={k.get('alg')}  use={k.get('use')}")
        return
    if not args:
        print(json.dumps(dados, indent=2, ensure_ascii=False))
        return
    saida = {a: dados.get(a, "(ausente)") for a in args}
    print(json.dumps(saida, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
