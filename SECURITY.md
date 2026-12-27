# Política de segurança

## Versões
Use a versão 0.1.1 ou posterior. A primeira versão permanece no histórico para rastreabilidade, mas não é a recomendada.

## Modelo de ameaça
Harness Factory é uma CLI local: não inicia serviço, não chama APIs de IA, não executa comandos vindos de avaliações e não tem dependências de runtime. Trabalhe em uma cópia isolada do repositório-alvo, com privilégio mínimo e sem segredos.

A CLI limita caminhos e tamanhos, recusa links simbólicos, hardlinks e arquivos especiais e confere o conteúdo-base antes de aplicar uma proposta. Em Linux/macOS, descritores de diretório e no-follow reduzem riscos de troca de caminho. Em outros sistemas há fallback com verificações de caminho; não se garante isolamento contra outro escritor com acesso ao diretório.

A aprovação por hash vincula a proposta ao conteúdo e à base, não prova identidade humana. Um agente que possa escrever arquivos ou invocar a CLI não fica impedido de aprovar. Use PRs, proteção de branches, identidade/revisão independente e sandbox reais.

## Reportar problemas
Prefira um relatório privado ao mantenedor quando houver risco de exposição. Não inclua segredos, dados reais nem um exploit contra sistemas de terceiros. Informe versão, ambiente, efeito, reprodução sintética e correção sugerida. Segurança absoluta não é garantida pelos testes.
