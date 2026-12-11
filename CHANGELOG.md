# Changelog — Kernelis

Todas as mudanças relevantes do projeto, em ordem decrescente de versão.

## [0.3.0] — 2026-12-10

### Corrigido (bugs medidos antes da correção)

- **Configuração quebrava com variável inválida**: `KERNELIS_COMMAND_TIMEOUT=abc`
  ou `KERNELIS_MAX_RETRIES=abc` derrubavam a CLI com `ValueError` antes de
  qualquer comando. Valores inválidos agora geram um aviso no stderr e usam
  o padrão (60 s / 2 tentativas); valores negativos usam o mínimo (1 / 0).
  O mesmo vale para `KERNELIS_PROVIDER`, `KERNELIS_POLICY` e
  `KERNELIS_LOG_LEVEL` desconhecidos.
- **Relatório com o objetivo errado**: no modo `--mock`, o relatório trazia
  o texto inteiro do prompt ("Objetivo técnico: ... Ferramentas
  disponíveis: ...") como objetivo. O planejador agora usa sempre o
  objetivo pedido.
- **Ferramenta desconhecida matava a execução**: um plano com ferramenta
  não registrada derrubava tudo com `KeyError` e nenhum relatório era
  gerado. Agora a etapa vira FALHA isolada (exit 2, mensagem com as
  ferramentas disponíveis) e respeita `on_error: stop | continue`.
- **Etapa sem `tool`/`action` derrubava o playbook**: `ExecutionPlan.from_dict`
  levantava `KeyError` cru. Planos inválidos agora geram `ValueError` com
  mensagem clara (etapa, campo faltante) e a CLI devolve erro limpo (exit 2).
- **Playbook vazio ou em lista derrubava a CLI**: YAML vazio (`None`) ou
  YAML em formato de lista geravam `AttributeError` com traceback. Agora
  erro limpo (exit 2).
- **Provedor LLM fora do ar derrubava a CLI**: sem Ollama, `kernelis run`
  morria com traceback (`ConnectError`/`InvalidURL`). Agora erro limpo
  (exit 2) explicando como verificar o servidor ou usar `--mock`.
- **Verificador explodia com critério inválido**: `exit_code` com
  `expected="abc"`, `stdout_regex` inválido, `port_open` sem porta ou com
  porta inválida, `file_contains` em arquivo binário e `http_status` com
  `expected` inválido levantavam exceções. Agora todos devolvem
  `passed=False` com mensagem explicando o problema.
- **Guardrails do shell furados**: `rm -rf /*`, `rm -rf ~`, `rm -rf $HOME`,
  `curl ... | sh` e `chmod -R 777 /` passavam direto pelo bloqueio.
  Todos agora são bloqueados (exit 126).
- **Filesystem sem sandbox de verdade**: apesar do "Operações seguras",
  `filesystem write/read` aceitava qualquer caminho absoluto ou `../` e
  escrevia/lia fora do diretório de trabalho. Agora todas as operações
  ficam restritas ao `workdir` (exit 126 fora dele). O verificador
  (`file_exists`/`file_contains`) aplica a mesma restrição.
- **`shell timeout` inválido derrubava a execução**: `timeout="abc"` ou
  `timeout=0` levantavam `ValueError`. Agora devolvem erro limpo (exit 2).

### Adicionado

- `--version` na CLI (`kernelis --version`); o comando `kernelis version`
  continua existindo.
- Objetivo vazio (`kernelis run ""`) devolve erro limpo (exit 2).
- `ruff format --check` no CI e smoke test do CLI instalado.
- Testes: de 11 para **114**, cobertura de **98%**.

### Removido

- Dependência morta `pydantic` (nenhum código a importava).

## [0.2.0] — 2026-11-21

- Conformidade PEP 639 no `pyproject.toml` e linting rigoroso com `ruff`
  (CI verde em Python 3.10, 3.11 e 3.12).
- Novo verificador `file_contains` para validar conteúdo de arquivos.
- Suporte a `on_error: continue | stop` em etapas de planos e playbooks YAML.
- Exportação de relatórios estruturados via `--json-out` na CLI (`run` e
  `playbook`).

## [0.1.0] — 2026-11-21

- Lançamento inicial: ciclo Plan → Execute → Verify com ferramentas
  `shell`, `filesystem`, `system` e `network`, políticas de execução
  (`safe`, `confirm`, `autonomous`), playbooks YAML e provedores
  Ollama / OpenAI-compatible / mock.
