# Arquitetura da Harness Factory
A CLI argparse depende de generate, evaluate e refine. Esses módulos dependem de project para operações locais e de templates JSON no pacote. Refine chama validate antes de propor ou aplicar. Não há passagem de comandos de shell nem chamadas externas. Contratos e decisões documentados em docs/ARCHITECTURE.md.
