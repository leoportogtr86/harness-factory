# Harness Factory

CLI open source para inicializar, validar, avaliar e refinar harnesses de engenharia de software orientada por agentes. O harness é o conjunto versionável de instruções, responsabilidades, controles e mecanismos de feedback que orienta o trabalho dos agentes.

**Versão 0.1.1 — MVP local.** Python 3.10+, sem dependências de execução. Licença MIT.

## Instalação

A partir da raiz deste repositório:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
harness --help
```

No PowerShell, ative o ambiente com `.venv\Scripts\Activate.ps1`. O repositório inclui um wheel para instalação offline: `python -m pip install --no-deps release/harness_factory-0.1.1-py3-none-any.whl`. O build a partir do código utiliza setuptools; também é possível executar diretamente:

```bash
PYTHONPATH=src python -m harness_factory --help
```

## Fluxo de uso

Crie um harness antes do código ou detecte marcadores de um repositório existente.

```bash
mkdir meu-servico
harness --root meu-servico init --stack java-spring --dry-run
harness --root meu-servico init --stack java-spring
harness --root meu-servico validate
harness --root meu-servico evaluate
harness --root meu-servico metrics
```

Em um repositório existente: `harness scan` e `harness generate --stack python`. O comando `generate` é equivalente a `init`; jamais sobrescreve arquivos já existentes. Se o scanner detectar apenas uma stack, a CLI admite omitir a opção. Se houver ambiguidade, escolha explicitamente. Não se trata de migração automática de um AGENTS.md já existente.

### Stacks
- `java-spring`: Java/Spring Boot, orientações de camadas, transações, idempotência e testes Maven/Gradle.
- `node`: Node.js, gerenciador de pacotes, assincronia e validação de entrada.
- `python`: Python, fronteiras, tipagem e testes.

### Integração com Codex

Abra o projeto gerado no Codex. O arquivo AGENTS.md na raiz traz instruções de trabalho e referências a papéis e documentos. Exemplo de tarefa:

> Leia AGENTS.md e os documentos indicados. Inspecione os requisitos e a arquitetura real. Planeje uma mudança pequena, implemente com testes e informe evidências, limitações e riscos. Não altere a política nem o harness sem revisão humana.

O Codex não precisa chamar a CLI para ler o harness; arquivos em .harness/agents/ são guias de papéis, não agentes registrados ou executados automaticamente. A CLI não modifica configurações do Codex.

### Refinamento por feedback

Após identificar uma falha recorrente na revisão, classifique-a e gere uma proposta.

```bash
harness --root meu-servico refine propose --category idempotency
```

A saída contém um diff e o ID SHA-256 da proposta. Examine-os. Somente se concordar, execute o comando informado, acrescentando a raiz:

```bash
harness --root meu-servico refine apply <ID> --approve <ID>
harness --root meu-servico validate
harness --root meu-servico evaluate
git diff -- AGENTS.md
```

Substitua ambos os <ID> pelo mesmo valor real (sem colchetes angulares); submeta o diff por pull request. O ID vincula aprovação ao conteúdo e à revisão-base, mas não autentica a identidade de um humano. Proteção de branches e revisão separada são exigências externas. Nunca deixe a mesma automação propor e aprovar sem revisão.

Categorias: architecture, missing-tests, sensitive-logs, idempotency, scope-creep. Use --dry-run para visualizar sem criar proposta. Propostas não editam instruções até a aplicação; são recusadas se alteradas, obsoletas ou fora do catálogo.

### Avaliações e métricas

`validate` verifica arquivos necessários, seções do AGENTS.md e esquema de configuração/avaliações. `evaluate` executa checks locais declarativos (exists, contains, not_contains) sobre artefatos do harness. `metrics` agrega as avaliações registradas, com taxa de aprovação e histórico. `--no-record` impede gravação de resultados.

Essas métricas são de conformidade estrutural, **não** de correção do software, produtividade ou qualidade de agentes. Os testes reais, lint, análise de vulnerabilidades e avaliações de tarefas devem ser integrados ao CI do projeto. Não há execução arbitrária de comandos pela CLI.

## Códigos de saída
- 0: sucesso.
- 1: validação ou avaliação reprovada.
- 2: erro de argumentos, configuração, entrada/saída ou operação recusada.

Todos os comandos operacionais retornam JSON no stdout; erros operacionais são enviados ao stderr. A opção global --root precede o subcomando.

## Desenvolvimento

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python -m harness_factory validate
PYTHONPATH=src python -m harness_factory evaluate --no-record
```

O projeto usa seu próprio harness. CI disponível em .github/workflows/ci.yml para testar em Python 3.10–3.13, validar o harness e empacotar wheels. O artefato é gerado por execução de CI; publicar no PyPI permanece uma etapa futura com autorização.

- [Especificação](docs/SPEC.md)
- [Arquitetura](docs/ARCHITECTURE.md)
- [Limitações](docs/LIMITACOES.md)
- [Política de segurança](SECURITY.md)
- [Auditoria de segurança 0.1.1](docs/AUDITORIA-SEGURANCA.md)
- [Guia de contribuição](CONTRIBUTING.md)
- [Exemplo de incidente](examples/INCIDENTE.md)

## Licença

MIT. Código aberto em [leoportogtr86/harness-factory](https://github.com/leoportogtr86/harness-factory).
