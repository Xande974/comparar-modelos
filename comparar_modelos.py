#!/usr/bin/env python3
"""Comparador neutro de modelos — mesmo prompt, vários modelos, lado a lado.

Método revertido do ULTRAPLINIAN (G0DM0D3, C10/C113) sem a parte de
jailbreak: nenhum prompt de quebra de restrição, nenhuma telemetria,
chave só por variável de ambiente (nunca em arquivo).

Rotas:
  --listar                 lista os modelos :free atuais do OpenRouter
                           (API pública, sem chave)
  --prompt "..."           corrida nos modelos :free escolhidos
                           (exige OPENROUTER_API_KEY no ambiente;
                           conta grátis dele, limite 50 req/dia)
  --local                  corrida num servidor local compatível com
                           OpenAI (Ollama em http://localhost:11434/v1)

Trava de custo: modelo pago é recusado por padrão. Só roda pago com
--permitir-pago explícito (decisão do Alexandre, nunca automática).
"""
import argparse
import concurrent.futures
import json
import os
import sys
import time
import urllib.request

OPENROUTER = "https://openrouter.ai/api/v1"
SISTEMA = "Responda em português brasileiro, direto e sem enrolação."


def http_json(url, payload=None, headers=None, timeout=120):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={
        "Content-Type": "application/json", **(headers or {})})
    if "://localhost" in url or "://127.0.0.1" in url:
        # servidor local nunca passa pelo proxy do ambiente
        opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}))
        with opener.open(req, timeout=timeout) as r:
            return json.load(r)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def listar_free():
    catalogo = http_json(f"{OPENROUTER}/models", timeout=60)
    free = [m["id"] for m in catalogo.get("data", [])
            if m["id"].endswith(":free")]
    return sorted(free)


def chamar(base, modelo, prompt, chave=None):
    inicio = time.time()
    headers = {"Authorization": f"Bearer {chave}"} if chave else {}
    try:
        resp = http_json(f"{base}/chat/completions", {
            "model": modelo,
            "messages": [{"role": "system", "content": SISTEMA},
                         {"role": "user", "content": prompt}],
        }, headers)
        texto = resp["choices"][0]["message"]["content"].strip()
        return {"modelo": modelo, "ok": True, "texto": texto,
                "segundos": round(time.time() - inicio, 1),
                "caracteres": len(texto)}
    except Exception as e:  # erro de um modelo não mata a corrida
        return {"modelo": modelo, "ok": False, "erro": str(e)[:200],
                "segundos": round(time.time() - inicio, 1)}


def corrida(base, modelos, prompt, chave=None):
    with concurrent.futures.ThreadPoolExecutor(
            max_workers=len(modelos)) as ex:
        return list(ex.map(
            lambda m: chamar(base, m, prompt, chave), modelos))


def relatorio(prompt, resultados):
    linhas = [f"# Comparação de modelos\n\n**Prompt:** {prompt}\n"]
    for r in sorted(resultados, key=lambda x: x["segundos"]):
        if r["ok"]:
            linhas.append(
                f"## {r['modelo']} — {r['segundos']}s, "
                f"{r['caracteres']} caracteres\n\n{r['texto']}\n")
        else:
            linhas.append(
                f"## {r['modelo']} — FALHOU em {r['segundos']}s\n\n"
                f"`{r['erro']}`\n")
    return "\n".join(linhas)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--listar", action="store_true",
                   help="lista modelos :free do OpenRouter e sai")
    p.add_argument("--prompt", help="prompt da corrida")
    p.add_argument("--modelos", help="IDs separados por vírgula "
                   "(padrão: 3 primeiros :free do catálogo)")
    p.add_argument("--local", action="store_true",
                   help="usa servidor local (Ollama) em vez do OpenRouter")
    p.add_argument("--base-local", default="http://localhost:11434/v1")
    p.add_argument("--permitir-pago", action="store_true",
                   help="libera modelo pago (decisão explícita dele)")
    p.add_argument("--saida", help="arquivo .md do relatório")
    a = p.parse_args()

    if a.listar:
        free = listar_free()
        print(f"{len(free)} modelos :free hoje:")
        for m in free:
            print(" ", m)
        return 0

    if not a.prompt:
        p.error("use --listar ou --prompt")

    if a.local:
        if not a.modelos:
            p.error("--local exige --modelos (ex.: qwen3:8b)")
        modelos = a.modelos.split(",")
        resultados = corrida(a.base_local, modelos, a.prompt)
    else:
        chave = os.environ.get("OPENROUTER_API_KEY")
        if not chave:
            print("Falta OPENROUTER_API_KEY no ambiente. A chave é da "
                  "conta dele (openrouter.ai/keys) e nunca vai pra "
                  "arquivo nem chat.", file=sys.stderr)
            return 2
        modelos = (a.modelos.split(",") if a.modelos
                   else listar_free()[:3])
        pagos = [m for m in modelos if not m.endswith(":free")]
        if pagos and not a.permitir_pago:
            print(f"Recusado: modelo pago sem --permitir-pago: "
                  f"{', '.join(pagos)}", file=sys.stderr)
            return 3
        resultados = corrida(OPENROUTER, modelos, a.prompt, chave)

    texto = relatorio(a.prompt, resultados)
    if a.saida:
        with open(a.saida, "w", encoding="utf-8") as f:
            f.write(texto)
        print(f"relatório em {a.saida}")
    else:
        print(texto)
    return 0 if any(r["ok"] for r in resultados) else 1


if __name__ == "__main__":
    sys.exit(main())
