# Seleção de modelo para patrulha e chamadas de ferramenta em 4 GiB (2026-12-23)

Relatório completo (inglês): [model-selection-patrol.md](model-selection-patrol.md). [Catálogo de modelos](../catalog/model-catalog.md).

**Mantido o Qwen3.5-4B** (modelo de produção). É a decisão de manter o atual, não uma demonstração de que ele seja o melhor.

- Teve a melhor nota de chamada de ferramenta (0,97) sem nenhum finding falso positivo.
- **O recall de patrulha não ordena os modelos:** o limite de 700 tokens por turno cortou muitas execuções, e com 5 seeds nenhuma diferença sobrevive à correção.
- O LFM3-1.7B fica no catálogo como **reserva**: promissor e leve (1,3 GB de VRAM), mas os falsos positivos precisam ser investigados.
- Gemma 4 E2B vs E4B: qualidade **inconclusiva**; o E2B com draft foi mais rápido e usou menos VRAM.
- Todos os resultados do Spark são **provisórios** (b12033 sem a correção de GELU; o Sharp-Spark altera o template).
- A segunda versão da pontuação, as classes de falha e os limites superiores foram definidos **depois** de ver os dados (exploratório).

Resultados medidos em uma máquina, em um dia, com um único cenário sintético.
