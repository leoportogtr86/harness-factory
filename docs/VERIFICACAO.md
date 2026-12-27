# Verificação local — versão 0.1.0

Ambiente: Python 3.12.16, Linux, 27/12/2026.

- Suíte unittest: 15 testes aprovados (incluindo subtestes para as três stacks).
- Validação do próprio harness: aprovada.
- Avaliações padrão do próprio harness: 2/2 aprovadas.
- Build do wheel: aprovado, sem dependências de runtime.
- Smoke test de instalação: CLI instalada em ambiente virtual; geração Java, validação, avaliações, proposta, aplicação explícita e histórico executados com sucesso.
- CI remoto: não executado. Compatibilidade com as outras versões da matriz ainda deve ser confirmada pelo CI.

Os testes verificam o software da Factory e checks de estrutura, não a qualidade de um agente ou a corretude de aplicações produzidas por IA.

## Conferência no Mac antes da publicação

- Python 3.15.2: 15 testes aprovados, validação e avaliação 2/2.
- Wheel instalado offline e CLI `harness --version` / `harness validate` aprovadas.
- O conteúdo do pacote no wheel corresponde aos arquivos de código-fonte em `src/`.

## Versão 0.1.1 — reforço de segurança

- 24 testes locais aprovados, incluindo nove novos casos defensivos.
- Validação e avaliação 2/2 aprovadas.
- Setuptools 84.2.1 fixado para build; nenhuma correspondência por versão exata encontrada no OSV PyPI consultado em 27/12/2026.
- Actions fixadas pelos SHAs observados na CI aprovada da versão 0.1.0.
- CI remoto confirma compatibilidade da revisão final quando executado.
