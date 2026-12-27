# Limitações e riscos conhecidos

- Scanner só inspeciona marcadores na raiz. Maven/Gradle não implicam Spring Boot; monorepos e stacks mistas exigem escolha explícita.
- Sem inferência semântica, API de IA ou provisionamento de agentes. Papéis são documentos.
- Sem integração automática com CI do projeto-alvo. O CI incluso é da Factory; use seus próprios gates técnicos no projeto gerado.
- A avaliação mede presença/conteúdo textual, não aderência semântica, comportamento do agente ou testes da aplicação. Alterar checks muda comparabilidade das métricas; não há fingerprint de versões de avaliações no MVP.
- Refinamento depende de classificação humana e regras fixas. Não deduz causas automaticamente de logs; não testa se a regra melhora o comportamento de um modelo.
- Aprovação por hash é consentimento explícito na CLI, não autenticação ou segregação de funções. Um processo com acesso de escrita pode modificar arquivos diretamente. Use revisão de PR, controles de acesso e sandbox reais.
- Recusa de links simbólicos, hardlinks e arquivos especiais é proteção defensiva. Em POSIX a abertura usa descritores de diretório e no-follow; em outras plataformas há verificações de caminho antes/depois da abertura. Não é isolamento contra concorrência maliciosa: não há lock global de projeto; há janela residual entre a verificação e a substituição. Use uma cópia isolada e um escritor por vez.
- Geração usa preflight e criação exclusiva; uma falha de disco no meio pode deixar arquivos parciais. Não há rollback transacional. Inspecione antes de repetir.
- Sem merge automático de AGENTS.md existente, migração de esquemas nem histórico externo auditável. Desfazer uma aplicação requer Git ou backup.
- Templates não configuram Java, Node, Python, Docker, dependências ou ferramentas. Nenhum projeto de aplicação é criado.
- CLI não verifica identidade, assinatura digital, vulnerabilidades ou cumprimento de políticas. Não substitui controles de engenharia, LGPD ou compliance.
- CI remoto da versão inicial passou em Python 3.10–3.13. Publicação em registries externos não integra esta versão.
