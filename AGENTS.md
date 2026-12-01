# AGENTS.md — Instruções Operacionais para IAs

Guia de trabalho para agentes de IA atuando no repositório **Wavle**.
Antes de propor ou implementar mudanças funcionais ou arquiteturais, leia [docs/PROJECT.md](docs/PROJECT.md) para entender escopo, regras de negócio, estrutura de código e planos futuros.

---

## 1. Comandos Principais (Windows / PowerShell)

- **Executar o app em desenvolvimento:**
  ```powershell
  python src/wavle/__main__.py
  ```
- **Executar testes unitários** (obrigatório após alterar código):
  ```powershell
  $env:PYTHONPATH = 'src'; python -m unittest discover -s tests -v
  ```
- **Gerar executável Windows (`dist/Wavle.exe`)** — *somente quando o usuário pedir*:
  ```powershell
  .\build.ps1
  ```
  (Requer `requirements-build.txt` com `pyinstaller==6.22.3` e usa [Wavle.spec](Wavle.spec).)

---

## 2. Fluxo de Trabalho

1. **Alinhar antes de alterar:** confirme os requisitos da demanda antes de sair editando código.
2. **Doc-first:** quando a mudança afetar comportamento, regras ou arquitetura, atualize [docs/PROJECT.md](docs/PROJECT.md) alinhado à demanda **antes** de modificar o código.
3. **Mudanças incrementais:** planeje e execute alterações de forma incremental. Não faça grandes refatorações (ex.: reestruturar [src/wavle/app.py](src/wavle/app.py)) sem combinar antes.
4. **Testes obrigatórios:** toda nova regra de negócio ou módulo de serviço deve vir acompanhada de testes em `tests/`. Só considere a tarefa concluída após rodar `unittest` depois da última edição.
5. **Escopo do README:** mantenha [README.md](README.md) focado apenas no usuário final (sem guia de dev/build) e só o atualize quando houver mudança visível para o usuário.
6. **Comunicação:** ao mencionar arquivos do repositório em respostas, use links clicáveis para os caminhos.

---

## 3. Convenções e Limites Técnicos

- **Idiomas:** código, identificadores e docstrings em **inglês**; textos de UI, logs, mensagens ao usuário, commits e documentação (`README.md`, `docs/PROJECT.md`) em **português (PT-BR)** enquanto o app for apenas em português.
- **Zero dependências extras sem aprovação:** mantenha compatibilidade com `Python >= 3.10` (ambiente de dev/build registrado em [.python-version](.python-version)) e não adicione bibliotecas externas em runtime além da biblioteca padrão sem aprovação explícita.
- **Ferramentas externas:** não incluir binários de terceiros (`yt-dlp`, `FFmpeg`, `Deno`) no código-fonte nem no executável; eles são baixados/configurados pelo usuário em `tools/`.
- **Identidade visual:** preservar as paletas `dark` e `light` e o destaque `#6F00FF` definidos em [src/wavle/ui/theme.py](src/wavle/ui/theme.py).
- **Versionamento:** manter a versão sincronizada entre [pyproject.toml](pyproject.toml) e [src/wavle/__init__.py](src/wavle/__init__.py).
- **Planos futuros:** itens listados na seção de roadmap de [docs/PROJECT.md](docs/PROJECT.md) não devem ser implementados nem divulgados no `README.md` sem solicitação.

---

## 4. Regras de Git, Build e Releases

- **Ações sob demanda:** **não** execute `git commit`, `git push`, criação/movimentação de tags ou `.\build.ps1` por conta própria — faça apenas quando o usuário pedir explicitamente.
- **Integridade do repositório:** não reinicialize o Git nem altere o remoto (`origin`).
- **Tags publicadas:** não mova nem apague tags já publicadas sem autorização explícita.
- **Checklist de Release (quando solicitado):** atualizar versão, rodar testes, gerar novo `Wavle.exe` via `.\build.ps1`, commitar e criar a tag no commit exato da release (considerar incluir [LICENSE](LICENSE) nos assets da release).
