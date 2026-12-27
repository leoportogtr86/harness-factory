# Especificação — HF-001

## Objetivo
Reduzir improvisação na configuração de projetos assistidos por IA, transformando instruções e feedback em arquivos versionáveis e verificáveis. Público: desenvolvedores, arquitetos e revisores.

## Requisitos funcionais
| ID | Critério de aceitação |
|---|---|
| RF01 | scan retorna marcadores na raiz, sem inferir stack quando múltiplas são encontradas. |
| RF02 | init/generate suporta Java Spring, Node e Python; dry-run não grava; colisões são recusadas. |
| RF03 | Cada harness contém AGENTS.md, política, papéis, fluxo, arquitetura e avaliações. |
| RF04 | validate reporta erros estruturais e configuração inválida. |
| RF05 | evaluate executa checks declarativos limitados a arquivos de harness; falhas são retornadas. |
| RF06 | metrics agrega histórico local de checks, com taxa nula quando não há dados. |
| RF07 | refine propose cria diff catalogado sem alterar instruções. |
| RF08 | refine apply exige ID explícito, conteúdo íntegro, base atualizada e contrato válido. |
| RF09 | CI roda testes, valida o próprio harness e gera artefato wheel. |

## Requisitos não funcionais
- Execução local, offline no runtime; Python 3.10+.
- Sem chamadas de IA, execução de comandos do repositório ou upload.
- Saída estruturada e códigos de saída apropriados para automação.
- Política de não sobrescrita, confinamento de caminhos e recusa de links simbólicos.
- Revisão humana de mudanças de instruções via diff e PR.

## Fluxo de evolução
Antes do código: preencher arquitetura e critérios de entrega; gerar harness mínimo.
Durante: implementar tarefas com evidências reais; validar estrutura em CI.
Após entrega: classificar incidente; propor uma regra; revisar e aprovar.
Na manutenção: avaliar novamente, comparar métricas comparáveis e revisar regras obsoletas.

## Fora do MVP
Orquestração de agentes, conectores de modelos, descoberta semântica de código, geração automática de testes de negócio, avaliação por LLM, publicação no PyPI e gestão de identidade.
