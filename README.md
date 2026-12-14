# Comparar Modelos

Comparador neutro de modelos de IA: mesmo prompt, vários modelos,
respostas lado a lado com tempo medido. Sem telemetria, chave só por
variável de ambiente, nunca em arquivo.

## Uso
```bash
python3 comparar_modelos.py --listar          # modelos :free do OpenRouter
OPENROUTER_API_KEY=... python3 comparar_modelos.py --prompt "Explique X"
python3 comparar_modelos.py --local --prompt "Explique X"   # Ollama local
```

## Trava de custo
Modelo pago é recusado por padrão; só roda com `--permitir-pago` explícito.

## Estado
Ferramenta pessoal mantida ativamente (2026), sem adoção mensurável ainda.
Licença MIT.
