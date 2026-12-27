# Arquitetura modular

```mermaid
flowchart TD
  CLI[CLI argparse] --> G[Scanner e gerador]
  CLI --> E[Validação, avaliação e métricas]
  CLI --> R[Refinamento]
  G --> T[Templates JSON empacotados]
  G --> P[Operações de projeto]
  E --> P
  R --> E
  R --> P
  P --> FS[Arquivos locais]
```

| Módulo | Responsabilidade |
|---|---|
| cli.py | Parsing, despacho, saída e códigos de retorno |
| project.py | Caminhos, leitura limitada, gravação exclusiva e substituição atômica |
| generate.py | Detecção por marcadores, templates e geração |
| evaluate.py | Contratos, checks declarativos e agregação |
| refine.py | Catálogo de regras, propostas, diff, verificação de hash e aplicação |

O sistema não depende de fornecedor de IA. A saída do scanner é heurística, então a arquitetura precisa ser preenchida por pessoas ou agentes a partir de evidências. A ferramenta não executa scripts estudados.

## Artefatos do projeto-alvo
```
AGENTS.md
.harness/
  config.json
  architecture.md
  workflow.md
  policy.md
  agents/
    developer.md
    reviewer.md
    security.md
    harness-engineer.md
  evals.json
  runs/                 # gerado localmente
  proposals/            # gerado localmente
```

## Dados
config.json e evals.json possuem schema_version 1. Avaliações consistem em id único, kind, path e value (para comparações de conteúdo). Relatórios locais possuem ID UUID, UTC, resultados booleanos e contagem. Não registram conteúdo lido. Os diretórios de histórico/propostas são ignorados pelo Git por padrão; instruções aplicadas são versionáveis.

## Decisões
- Python stdlib para reduzir dependências e facilitar portabilidade.
- Catálogo de refinamentos para limitar alterações e permitir testes determinísticos.
- Hash vinculado à proposta e conteúdo-base para recusar adulteração e mudanças obsoletas.
- Nenhum commit automático: a revisão é parte do fluxo externo.
