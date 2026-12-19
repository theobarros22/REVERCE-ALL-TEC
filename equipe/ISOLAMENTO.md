# Fronteira real entre laboratório e execução independente

Implementação: [isolar.py](isolar.py). Validação local: [VALIDACAO-ISOLAMENTO.md](VALIDACAO-ISOLAMENTO.md). Resultado estruturado: [JSON público](resultados/isolamento-2026-12-17.json).

**Disponível:** executor Python offline, com montagem e rede separadas no Linux/WSL2. **Ainda pendente:** executar um agente LLM inteiro nessa fronteira, com inferência externa controlada. Rodar Claude Code no host e apenas suas ferramentas aqui dentro não isola o histórico nem as outras ferramentas desse agente.

## Arquitetura e hipótese de confiança

```mermaid
flowchart LR
  A["Analista + REA: ambiente privado"] --> R["Revisor: saneia e aprova SPEC"]
  R --> H["SPEC + SHA-256 aprovado"]
  H --> L["Launcher confiável no host"]
  W["Worker operacional revisado, sem material do alvo"] --> L
  L --> B["Bubblewrap: namespaces obrigatórios"]
  T["Runtime Python permitido, somente leitura"] --> B
  B --> O["/out: código e testes novos"]
  O --> V["Host verifica tipos, limites e hashes"]
  V --> X["Verificador independente; nunca executar saída no host automaticamente"]
```

O host e quem aprova o contrato são confiáveis. O processo de reconstrução não recebe o laboratório: só lê `/input/SPEC.md`, `/input/worker.py` e o runtime permitido. A saída começa vazia. Não montamos repositório, originais, evidências, diretórios pessoais, arquivos de outros agentes, cache de pacotes, sockets de controle ou discos do Windows.

O worker é código operacional revisado e precisa vir de contexto novo quando for usado para reconstrução. Ele também cruza a fronteira: não pode carregar pseudocódigo, histórico, ativos ou decisões privadas do analista. Seu hash fica registrado. A barreira não consegue decidir se o texto da SPEC ou do worker contém conhecimento indevido; essa revisão continua humana/independente.

O launcher roda **fora** do ambiente isolado e deve permanecer confiável. Não conceder ao reconstrutor sua execução com opções arbitrárias ou acesso ao shell do host. Não há flag para montar pastas extras, compartilhar rede, herdar variáveis ou desabilitar a barreira. Alterar o launcher altera a política e exige nova validação.

## Política implementada

| Superfície | Controle |
|---|---|
| Arquivos do laboratório/host | Raiz nova; montagem apenas do Python, stdlib, bibliotecas de sistema permitidas, SPEC e worker; nenhum `/mnt` |
| Contrato | UTF-8 até 1 MiB, SHA-256 conferido antes da criação da sessão e depois da execução; montagem somente leitura |
| Saída | Pasta nova por execução, única montagem persistente gravável em `/out`; entradas e raiz somente leitura |
| Rede e processos do host | Namespaces separados de rede, PID, montagem, usuário, IPC e UTS; novo procfs e dispositivos mínimos |
| Privilégios | Capabilities removidas; `no_new_privs`; novos namespaces de usuário desabilitados |
| Shell, REA e Windows interop | Não montados; sem `/init`, sockets WSL ou executáveis Windows |
| Ambiente | Lista fixa; somente HOME, TMPDIR, PATH, LC_ALL e PWD criado pelo Bubblewrap |
| Processos filhos | Permitidos apenas dentro da mesma fronteira; não recebem ferramentas extras |
| Recursos | 512 MiB de espaço virtual **por processo**, 8 MiB **por arquivo**, 64 descritores, prazo de 30 s por padrão / máximo 300 s, CPU limitada, core dump desligado; /tmp em memória até 16 MiB |
| Finalização | Nova sessão de processos, morte com o pai; timeout encerra grupo e não oferece fallback sem isolamento |
| Devolução | Não segue links; rejeita arquivos especiais; manifesta até 256 arquivos e 64 MiB com SHA-256; não executa a saída |

As bibliotecas montadas vêm do sistema operacional confiável; não são só a SPEC. O perfil validado usa layout Ubuntu/Debian x86-64, Python de `/usr/bin` e Bubblewrap 0.11.1. Outros layouts falham se faltarem opções ou caminhos, e exigem nova validação.

## Pré-requisitos

No Windows: WSL2 com Ubuntu, Python de sistema e Bubblewrap. Neste PC já existiam; **nenhum pacote foi instalado nesta entrega**.

Confira no PowerShell:

```powershell
wsl --list --verbose
wsl -d Ubuntu -- python3 --version
wsl -d Ubuntu -- bwrap --version
```

Se estiverem ausentes, pare e registre a pendência. Em uma máquina nova, o administrador pode preparar o WSL2 conforme a [documentação oficial](https://learn.microsoft.com/en-us/windows/wsl/install) e instalar Python/Bubblewrap pela distribuição. Não instalar automaticamente nem executar o alvo para testar a configuração.

> **Perfil de estação:** a validação original registrou resultados em `L:\PROJETOS\rea-biblioteca-publicacao`. Nos comandos abaixo, `$raiz` usa a pasta atual do clone (`(Get-Location).Path`) em um disco de dados fora de `C:`. O Ubuntu pré-existente usa um VHD gerenciado pelo Windows em `C:`; este trabalho não migrou esse VHD e não promete zero gravação de infraestrutura em `C:`. A barreira não monta `C:` no processo reconstrutor.

## Testar no PC, sem alvo real

Na raiz do clone (em disco de dados, fora de `C:`), cole no PowerShell:

```powershell
$raiz = (Get-Location).Path
$raizWsl = (wsl -d Ubuntu -- wslpath -u $raiz).Trim()
py -3.14 -B -X utf8 testes.py -v

wsl -d Ubuntu -- python3 -I -B "$raizWsl/equipe/test_isolamento.py" --relatorio "$raizWsl/tmp/validacao-isolamento.json"

if ($LASTEXITCODE -ne 0) { throw "Fronteira nao validada; interrompa." }
```

> **Nota sobre testes do núcleo:** `equipe/test_isolamento.py` é uma suíte opcional exclusiva de Linux/WSL2 com `bwrap` e permanece fora da descoberta do núcleo Windows/CI padrão.

A suíte cria apenas arquivos fictícios e um servidor de teste local. Não lê credenciais reais, não executa binários estudados nem toca mouse/teclado. Ela modifica três configurações **somente em memória no teste** para demonstrar que as asserções detectam a fronteira quebrada. Não copie essas configurações para produção.

## Demonstração mínima, sem LLM

Ainda no PowerShell, depois de os testes passarem:

```powershell
$raiz = (Get-Location).Path
$raizWsl = (wsl -d Ubuntu -- wslpath -u $raiz).Trim()
$hashSpec = (py -3.14 -B -X utf8 -c "import hashlib; from pathlib import Path; print(hashlib.sha256(Path('equipe/exemplos/SPEC.md').read_bytes()).hexdigest())").Trim()
$sessao = "exemplo-" + [guid]::NewGuid().ToString("N")

wsl -d Ubuntu -- python3 -I -S -B "$raizWsl/equipe/isolar.py" --spec "$raizWsl/equipe/exemplos/SPEC.md" --sha256 $hashSpec --programa "$raizWsl/equipe/exemplos/worker.py" --trabalho "$raizWsl/tmp/$sessao" --segundos 10

if ($LASTEXITCODE -ne 0) { throw "Executor recusou ou falhou; confira stderr.txt da sessao." }
Get-Content -LiteralPath "$raiz\tmp\$sessao\execucao.json"
Get-Content -LiteralPath "$raiz\tmp\$sessao\output\resposta.py"
```

O worker converte o contrato sintético em uma função e um teste. Isso demonstra entrada controlada e saída permitida; não é uma reconstrução de software externo por IA. Sessões não são reutilizadas. Código 0 indica término do worker, não equivalência com um original.

Códigos do launcher: **0** worker terminou com 0 e artefatos conferidos; **1** Bubblewrap/worker terminou com erro; **2** recusa de entrada, preparação ou timeout. O JSON só é emitido após conferência; erros podem deixar sessão local para diagnóstico, que nunca deve ser reaberta como saída nova.

## Limites e próximos passos

- Esta é uma fronteira de sistema operacional validada com sentinelas, não apenas regras em prompts. Ela não certifica separação de conhecimento, independência jurídica nem imunidade a falhas de kernel.
- Não usa filtro seccomp próprio nem quota agregada de CPU, processos, memória ou disco. Os limites por arquivo e a conferência posterior **não impedem** encher o disco com muitos arquivos antes do término. O perfil é para workers operacionais revisados; não autoriza executar malware ou binários desconhecidos.
- O launcher deve ser invocado como processo próprio, não como biblioteca multithread: usa `preexec_fn` para limites POSIX.
- O usuário confiável do host pode inspecionar/modificar a sessão. Não há defesa contra administrador ou outro processo malicioso com as mesmas permissões do coordenador.
- O ambiente offline não consegue chamar Claude/OpenAI nem instalar dependências. Credenciais e rede não serão liberadas para resolver isso.
- Para um agente LLM completo: projetar um broker externo com protocolo estrito, orçamento e allowlist de inferência; o agente interno só recebe a SPEC e esse canal. Validar que o broker não aceita leitura de host, comandos nem consulta ao analista. Ainda não implementado.
- Compiladores adicionais e dependências precisam de uma imagem/runtime preparado e revisado antes da execução, sem expor o laboratório. Não transformar a lista de montagem em um parâmetro do reconstrutor.
- O próximo estudo precisa de alvo, autorização, SPEC saneada, aceite e contexto novo. Testes sintéticos não comprovam a equivalência de um produto ainda não selecionado.

## Fontes técnicas

- [Bubblewrap oficial](https://github.com/containers/bubblewrap): mecanismo de namespaces e responsabilidade da política do launcher. Nenhum código do projeto foi copiado.
- [WSL e sistemas de arquivos](https://learn.microsoft.com/en-us/windows/wsl/filesystems): caminhos e interop entre Windows e Linux.
- [Limites POSIX no Python](https://docs.python.org/3/library/resource.html): limites aplicados ao processo.
