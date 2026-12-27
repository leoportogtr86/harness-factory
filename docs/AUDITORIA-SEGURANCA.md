# Auditoria de segurança — Harness Factory 0.1.1

Data: 27/12/2026. Escopo: conteúdo dos 34 arquivos do commit inicial, CLI local, pacote wheel, dependências de execução/build e fluxo de CI. Testes exclusivamente em diretórios descartáveis com dados sintéticos. Nenhum acesso a repositórios terceiros, serviços reais ou credenciais.

## Achados e correções

| Achado | Risco | Correção |
|---|---|---|
| Links físicos (hardlinks) e arquivos especiais | Leitura de conteúdo de outro arquivo ligado ao caminho permitido; bloqueio em arquivo especial | Exigir arquivo regular e número de links igual a um, verificar antes e depois de abrir; usar O_NONBLOCK quando disponível |
| Janela entre validação do caminho e abertura | Troca concorrente de diretório ou link pode redirecionar operação local | Em POSIX navegar por descritores de diretório com O_NOFOLLOW; criação exclusiva; revalidar conteúdo-base antes da substituição. Não é isolamento absoluto contra escritor hostil |
| Leitura/JSON sem limite efetivo após abrir | Arquivo pode crescer entre stat e read; profundidade ou chaves duplicadas causam erro ou interpretação ambígua | Limitar leitura efetiva, profundidade 64, recusar duplicatas e não-finitos; retornar erro controlado |
| Histórico sem limite de registros | Consumo de memória/tempo em métricas | Limitar 2.000 entradas, 64 KiB por registro, validar contagens e consistência; armazenar só campos necessários |
| Base alterada durante aplicação | Possível perda de edição humana concorrente | Comparação do texto esperado antes e imediatamente antes de substituir; sem promessa de lock global |
| Tipos coercíveis em configuração | Booleanos/números podem passar por comparações frouxas de esquema | Versão inteira estrita e aprovação booleana verdadeira |
| Dependência de build e Actions flutuantes | Mudanças de supply chain podem alterar ambiente futuro | Fixação de setuptools 84.2.1 e Actions por SHAs da execução bem-sucedida; checkout sem persistir credenciais |

## Verificações e limites

- 0 dependências de runtime declaradas.
- Setuptools 84.2.1: nenhuma correspondência exata no catálogo público OSV PyPI consultado na data; requer Python >=3.10. Ausência de aviso não equivale a garantia absoluta.
- A inspeção do código e busca de padrões comuns de credenciais não encontraram segredo. Nenhum arquivo de ambiente, token ou dado de trabalho foi incluído. O e-mail Git do autor é noreply do GitHub.
- CLI não usa subprocess, rede ou avaliação arbitrária de código; avaliações restringem-se aos artefatos do próprio harness.
- 24 testes locais aprovados (15 anteriores + nove defensivos), avaliação estrutural 2/2.
- A aprovação SHA-256 não autentica uma pessoa; as métricas são locais e podem ser adulteradas por alguém com escrita. Use revisão humana independente e sandbox; não executar em ambientes sensíveis ou contra repositórios sob alteração concorrente por atores não confiáveis.
- CI e wheel devem ser verificados após a integração da versão. Não foi realizado pentest remoto, pois não existe servidor exposto no projeto.
