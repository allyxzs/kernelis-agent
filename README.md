# Kernelis

![CI](https://github.com/allyxzs/kernelis-agent/actions/workflows/ci.yml/badge.svg) ![Python](https://img.shields.io/badge/Python-3.10%2B-blue) ![Versão](https://img.shields.io/badge/vers%C3%A3o-0.3.0-ff5c8a) ![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-green)

**Kernelis** é um agente autônomo voltado para **Sistemas, Infraestrutura, Ferramentas e Execução Técnica**. Ele planeja tarefas operacionais, executa ações por meio de ferramentas modulares e **verifica objetivamente o funcionamento** de cada etapa antes de declarar sucesso.

![Demonstração](assets/demo.gif)

## Novidades da v0.3.0

- **Erros limpos em vez de traceback**: provedor LLM fora do ar, playbook
  inválido, objetivo vazio e configuração inválida agora devolvem mensagens
  claras com exit 2 — nada de traceback cru.
- **Falha isolada**: ferramenta desconhecida ou que explode vira uma etapa
  FALHA e respeita `on_error: stop | continue`, em vez de derrubar a
  execução inteira.
- **Sandbox de arquivos de verdade**: `filesystem` (e o verificador)
  agora só operam dentro do diretório de trabalho — nada de escrever ou
  ler fora dele.
- **Guardrails do shell ampliados**: `rm -rf /*`, `rm -rf ~`,
  `curl ... | sh` e `chmod -R 777 /` agora são bloqueados.
- **`--version` na CLI**, testes de 11 para **115** (97% de cobertura) e
  `ruff format` no CI.

## Principais Recursos

- **Ciclo Plan -> Execute -> Verify**: toda etapa técnica possui critério verificável (`exit_code`, `stdout_contains`, `stdout_regex`, `file_exists`, `file_contains`, `json_valid`, `port_open`, `http_status`).
- **Ferramentas Nativas**: `shell`, `filesystem`, `system` e `network`.
- **Políticas de Execução**: `safe`, `confirm` e `autonomous`.
- **Playbooks Declarativos**: execute pipelines técnicos reprodutíveis via YAML.
- **Agnóstico de LLM**: compatível com **Ollama** (local), APIs **OpenAI-compatible** e modo `mock`.

## Instalação

```bash
git clone https://github.com/allyxzs/kernelis-agent.git
cd kernelis-agent
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows

pip install -e ".[dev]"
cp .env.example .env
```

## Uso Rápido

```bash
# Diagnóstico do ambiente
kernelis doctor

# Executar playbook com verificação e exportar relatório JSON
kernelis playbook examples/tasks.yaml --auto --json-out .kernelis/report.json

# Executar tarefa via agente (dry-run local com mock)
kernelis run "Inspecionar ambiente local" --mock --auto
```

### Exemplo medido (v0.3.0)

```text
$ kernelis run "Inspecionar ambiente local" --mock --auto
┏━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━┓
┃ Etapa             ┃ Ferramenta  ┃ Tentativas ┃ Execução ┃ Verificação        ┃
┡━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━┩
│ step-1:           │ system.info │          1 │ OK       │ PASS (exit_code=0  │
│ Inspecionar       │             │            │          │ (esperado=0))      │
│ informações       │             │            │          │                    │
│ básicas do        │             │            │          │                    │
│ sistema           │             │            │          │                    │
└───────────────────┴─────────────┴────────────┴──────────┴────────────────────┘
╭──────────────────────────────────────────────────────────────────────────────╮
│ TAREFA CONCLUÍDA E VERIFICADA                                                │
╰──────────────────────────────────────────────────────────────────────────────╯
```

```text
$ kernelis playbook examples/tasks.yaml --auto
│ step-1: Coletar metadados do sistema operacional │ system.info      │ 1 │ OK │ PASS (saída JSON válida)    │
│ step-2: Gerar arquivo de status de saúde         │ filesystem.write │ 1 │ OK │ PASS (arquivo contém 'kernelis-ok') │
╭──────────────────────────────────────────────────────────────────────────────╮
│ TAREFA CONCLUÍDA E VERIFICADA                                                │
╰──────────────────────────────────────────────────────────────────────────────╯
```

## Segurança

- **Política `safe`**: bloqueia qualquer comando `shell`; só inspeção e
  operações controladas.
- **Guardrails do shell**: comandos destrutivos (`rm -rf /`, `rm -rf /*`,
  `rm -rf ~`, `| sh`, `chmod -R 777 /`, `mkfs`, `dd ... of=/dev/`,
  fork bomb, `reboot`, `shutdown`) são recusados com exit 126.
- **Sandbox de arquivos**: `filesystem` e o verificador só operam dentro
  do diretório de trabalho (`KERNELIS_WORKDIR`, padrão: o diretório
  atual). Caminhos absolutos fora dele ou com `..` são recusados.
- **Verificação antes de declarar sucesso**: nenhuma etapa é marcada como
  concluída sem passar no critério declarado; falhas respeitam
  `on_error: stop | continue`.

## Testes e Lint

```bash
ruff check src tests
ruff format --check src tests
pytest -v --cov=kernelis
```

**115 testes, 97% de cobertura** (v0.3.0, medido em 2026-12-10).

## Capturas

![Execução com mock](assets/print-run.png)

![Playbook YAML](assets/print-playbook.png)

![Testes](assets/print-testes.png)

## Limites honestos

- O `TaskPlanner` depende do provedor LLM para gerar planos; com
  `--mock`, o plano é sempre o mesmo (uma etapa `system.info`).
- Os provedores reais (Ollama/OpenAI-compatible) **não foram testados
  com servidor real** neste ambiente — só o modo `mock` e o erro limpo
  de provedor indisponível.
- A verificação é objetiva mas simples: não há sandbox de processo para
  comandos shell além dos guardrails, e a memória de execução vive só
  na sessão (sem persistência).
- A imagem Docker **não foi construída nem testada** neste ambiente.
- Checagens HTTP (`http_check`/`http_status`) respeitam as variáveis de
  proxy do ambiente.

## Licença

Distribuído sob a licença MIT. Veja [LICENSE](LICENSE).
