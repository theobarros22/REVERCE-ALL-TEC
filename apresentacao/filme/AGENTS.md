# Composição de apresentação

Escopo: somente o filme e seus materiais de publicação; preserve o motor de engenharia reversa.

- Leia ../README.md, ../DECISIONS.md e ../VALIDACAO.md.
- Caches, ambiente e exportações temporárias ficam em L:; carregue ambiente.ps1.
- A linha do tempo tem 24 segundos, 1920 × 1080 e 30 fps.
- Mantenha cada cena em compositions/, com identificador correspondente em index.html.
- Registre animações determinísticas e pausadas em window.__timelines.
- Use tempos locais nas cenas. Não use Date.now nem aleatoriedade sem semente.
- Preserve a distinção entre arte conceitual, evidência real e capacidade ainda pendente.
- Após alterar uma cena, rode Hyperframes check e examine quadros nos momentos alterados.
- Confira narração, música e a decodificação do MP4 final.
- Não publique em redes sociais e não faça merge sem a autorização aplicável.
