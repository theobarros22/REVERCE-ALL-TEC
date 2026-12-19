# Como contribuir

Contribuições são bem-vindas. O passo a passo para novos estudos está em [biblioteca/CONTRIBUTING.md](biblioteca/CONTRIBUTING.md).

## Regras do projeto

1. Trabalhe em uma branch e abra um pull request por assunto. A `main` não aceita force push nem exclusão.
2. Rode `python -B -X utf8 testes.py -v` antes de enviar. Descreva o que passou e o que falhou. Em `push` e pull requests para `main`, o workflow `.github/workflows/testes.yml` repete essa mesma suíte local em Linux (`ubuntu-24.04`) e Windows (`windows-2025`) com Python 3.14, sem motores externos nem envio de artefatos brutos.
3. Use somente material autorizado. Não envie binários, código recuperado, dados pessoais, credenciais ou conteúdo de terceiros.
4. Não contribua com código para contornar login, licenças ou proteções.
5. Informe a origem e a licença de qualquer componente externo.

## Licença

O projeto usa a [licença MIT](LICENSE). Arquivos com cabeçalho SPDX próprio seguem a licença indicada nele. Ao enviar uma contribuição, você concorda em licenciá-la sob a MIT.

## Falhas de segurança

Não abra uma issue pública. Use [o relato privado do GitHub](https://github.com/theobarros22/REVERCE-ALL-TEC/security/advisories/new).
