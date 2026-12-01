# Wavle — Visão do Projeto, Especificação Funcional e Arquitetura

Documento de referência técnica e funcional do **Wavle**. Reúne o propósito do aplicativo, regras de negócio implementadas, arquitetura atual do código e direções futuras para orientar decisões de desenvolvimento.

> **Fonte da verdade:** em caso de divergência entre este documento e o comportamento observado, o código-fonte em `src/wavle/` prevalece — atualize este arquivo sempre que uma regra ou estrutura mudar.

---

## 1. Visão Geral e Propósito

O **Wavle** é um aplicativo desktop para Windows, de código aberto (licença MIT), focado em baixar áudio do YouTube (vídeos individuais, playlists e aba de vídeos de artistas) e salvá-lo em MP3.

- **Objetivo:** oferecer uma interface simples e visualmente consistente para organizar links em fila, gerenciar as ferramentas externas necessárias e baixar áudios em lote, com distribuição direta como executável pronto (`Wavle.exe`) via GitHub Releases.
- **Origem:** desenvolvido de forma independente com código próprio; o projeto `yt-dlp-gui-v2` serviu apenas como referência conceitual inicial e permanece creditado no [README.md](../README.md).

---

## 2. Escopo Atual e Não-Escopo

### Suportado atualmente (v1.0.1)
- Sistema operacional **Windows**.
- Links do **YouTube** (`youtube.com`, subdomínios de `youtube.com` e `youtu.be`), contemplando vídeos, playlists e páginas de vídeos de canais/artistas.
- Extração e conversão de áudio exclusivamente para **MP3**.
- Interface em **Português (PT-BR)** com alternância entre tema escuro e tema claro.

### Fora do escopo atual
- Links do **Spotify** ou de outras plataformas fora do YouTube.
- Execução oficial empacotada para Linux, macOS ou dispositivos móveis (Android/iOS).
- Inclusão dos binários de terceiros (`yt-dlp`, `FFmpeg`, `Deno`) dentro do código-fonte ou do executável do Wavle.

---

## 3. Funcionalidades e Regras de Negócio

### 3.1 Entrada, Importação e Fila de Links
A fila pode ser alimentada por entrada manual no campo de texto ou por importação de arquivos `.csv` e `.txt` ([links.py](../src/wavle/links.py), [app.py](../src/wavle/app.py)):

- **Entrada manual e TXT:**
  - Uma URL completa por linha, sem cabeçalho.
  - Linhas vazias e linhas iniciadas por `#` são ignoradas.
  - Leitura de arquivos `.txt` utiliza codificação `utf-8-sig`.
- **Importação CSV:**
  - Espera arquivo separado por vírgula com codificação `utf-8-sig`.
  - Prioriza a coluna com cabeçalho exato `Link YouTube` (`URL_COLUMN` em [constants.py](../src/wavle/constants.py)).
  - Se `Link YouTube` não existir, aceita **exatamente uma** coluna cujo nome contenha `url` ou `link` (case-insensitive); se houver zero ou múltiplas candidatas, a importação falha com erro.
  - Demais colunas e células vazias na coluna selecionada são ignoradas.
- **Validação estrita:**
  - Só são aceitas URLs com esquema `http` ou `https` e hostname igual a `youtube.com`, terminado em `.youtube.com` ou igual a `youtu.be`.
  - **Regra tudo-ou-nada:** se qualquer linha/célula preenchida for inválida, a operação inteira é rejeitada (exibindo até 20 índices com erro) e **nenhum link** é adicionado à fila.
- **Deduplicação e gestão:**
  - Links já existentes na fila são ignorados mantendo a ordem de inserção.
  - O usuário pode remover itens selecionados ou limpar toda a fila (mediante confirmação).

### 3.2 Download e Conversão para MP3
Os downloads são executados pelo `yt-dlp` em conjunto com o `FFmpeg`/`ffprobe` ([app.py](../src/wavle/app.py), [constants.py](../src/wavle/constants.py)):

- **Qualidades MP3 disponíveis (`QUALITY_VALUES`):** `0 (melhor qualidade)`, `128K`, `192K`, `320K` (envia o primeiro token para `--audio-quality`).
- **Template e destino:** pasta de saída configurável (padrão: `~/Downloads`), gravando arquivos no formato `%(title)s [%(id)s].%(ext)s` com `--windows-filenames` e `--no-overwrites`.
- **Playlists:** opção *Baixar a playlist completa quando o link apontar para uma* (padrão ativo) alterna entre `--yes-playlist` e `--no-playlist`.
- **Deno opcional:** quando o caminho para `deno.exe` está preenchido, adiciona `--js-runtimes deno:<caminho>`.
- **Execução e tolerância a falhas:**
  - A fila é gravada em um arquivo temporário passado via `--batch-file` e excluído ao fim do processo.
  - `--ignore-errors` permite que o `yt-dlp` continue para os próximos links mesmo se algum item falhar; linhas contendo `ERROR:` incrementam o contador de erros exibido ao final.
  - O processo roda em thread em segundo plano com `CREATE_NO_WINDOW` no Windows e envia saída linha a linha para a UI via `queue.Queue`.
  - É possível interromper downloads em andamento (`terminate()`). Ao fechar a janela durante um download ativo, o usuário precisa confirmar a interrupção.

### 3.3 Gerenciamento de Ferramentas Externas
Implementado em [tools.py](../src/wavle/services/tools.py) e [constants.py](../src/wavle/constants.py):

- **Ferramentas suportadas:**
  - `yt-dlp` (`yt-dlp.exe`) — obrigatório; baixado da release mais recente em `github.com/yt-dlp/yt-dlp`.
  - `FFmpeg` (`ffmpeg.exe` e `ffprobe.exe`) — obrigatório para extração/conversão MP3; baixado da build GPL Windows x64 em `github.com/BtbN/FFmpeg-Builds`.
  - `Deno` (`deno.exe`) — runtime JS opcional para o `yt-dlp`; resolve a versão mais recente via `dl.deno.land/release-latest.txt`.
- **Descoberta local:** na inicialização, o app usa o caminho salvo (se o arquivo existir) ou procura automaticamente em `APP_DIR/tools`, `APP_DIR/tools/<ferramenta>`, `APP_DIR` e no `PATH` do sistema.
- **Instalação segura e elevação Windows:**
  - Exige HTTPS após redirecionamentos e aplica limites de tamanho (`MAX_TOOL_DOWNLOAD_SIZE = 1 GiB`, `MAX_TOOL_EXECUTABLE_SIZE = 512 MiB`).
  - Valida executáveis baixados/extraídos exigindo tamanho mínimo de `1 MiB` e assinatura PE (`MZ`).
  - Realiza escrita atômica por arquivos temporários `.part` + backup `.backup` com rollback em caso de falha.
  - Quando `APP_DIR/tools/<ferramenta>` gera `PermissionError` no Windows, solicita elevação UAC via `ShellExecuteExW` (`runas`) executando o próprio app com `--install-tool-files <tool> <source_dir>`, conferindo depois se os arquivos instalados são idênticos aos baixados.
  - Bloqueia início de downloads ou fechamento da janela enquanto uma instalação de ferramenta está em curso.

---

## 4. Interface e Identidade Visual

A interface gráfica é construída com `tkinter` / `ttk` e componentes customizados em `Canvas` ([widgets.py](../src/wavle/ui/widgets.py)) com tokens definidos em [theme.py](../src/wavle/ui/theme.py).

- **Diretriz visual:** manter o padrão visual e a paleta definidos em [theme.py](../src/wavle/ui/theme.py) em qualquer evolução de interface.
- **Identidade principal:**
  - **Cor de destaque (`accent`):** `#6F00FF` (hover `#8129D9`).
  - **Tipografia:** `Segoe UI` (interface) e `Consolas` (campos de URL, fila e log).
  - **Tema `dark` (padrão):** `canvas` `#080511`, `surface` `#15141C`, `elevated` `#211F2A`, `entry` `#0D0B14`, `border` `#393542`, `text` `#F4F0EA`, `muted` `#B4A9C8`.
  - **Tema `light`:** `canvas` `#F8F7FA`, `surface` `#FFFFFF`, `elevated` `#F1EFF7`, `entry` `#FFFFFF`, `border` `#E5E0EE`, `text` `#16141D`, `muted` `#6B6478`.
- **Integração Windows:** `_apply_native_titlebar_theme` aplica modo escuro e cores da barra de título nativa via `dwmapi.DwmSetWindowAttribute`.

---

## 5. Arquitetura e Estrutura do Repositório

### 5.1 Stack Técnica
- **Linguagem:** Python (`>= 3.10` declarado em [pyproject.toml](../pyproject.toml); ambiente de desenvolvimento/build registrado em [.python-version](../.python-version): `3.14.6`).
- **Interface e runtime:** apenas biblioteca padrão Python (`tkinter`, `urllib`, `subprocess`, `threading`, `queue`, `json`, `csv`, `ctypes`, `zipfile`).
- **Empacotamento:** `pyinstaller==6.22.3` ([requirements-build.txt](../requirements-build.txt)).

### 5.2 Mapa de Arquivos

```text
Wavle/
├── assets/
│   ├── Wavle.ico                  # Ícone do executável Windows
│   ├── Wavle-mark.png             # Marca usada no README
│   └── Wavle-guia.png             # Guia visual de uso exibido no README
├── docs/
│   └── PROJECT.md                 # Este documento (visão, regras, arquitetura e roadmap)
├── src/wavle/
│   ├── __init__.py                # Versão do pacote (__version__)
│   ├── __main__.py                # Entrypoint CLI/GUI e despacho de --install-tool-files
│   ├── app.py                     # Janela Tkinter, fila, preferências e orquestração
│   ├── config.py                  # Resolução de APP_DIR e caminho de settings.json
│   ├── constants.py               # Constantes de app, qualidades, limites e URLs de tools
│   ├── links.py                   # Validação de URLs YouTube e parsers CSV/TXT
│   ├── services/
│   │   └── tools.py               # Download, validação, extração e instalação elevada de tools
│   └── ui/
│       ├── theme.py               # Paletas (dark/light), fontes e ícones PNG em base64
│       └── widgets.py             # Componentes arredondados (botão, painel, entrada, texto, scroll)
├── tests/
│   ├── test_links.py              # Testes unitários de validação e importação CSV/TXT
│   └── test_tools.py              # Testes de caminho de config e instalação/elevação de tools
├── Wavle.spec                     # Especificação PyInstaller (--noconsole, ícone)
├── build.ps1                      # Script PowerShell de build do executável Windows
├── pyproject.toml                 # Metadados do pacote e versão
├── requirements-build.txt         # Dependências de build (PyInstaller)
├── LICENSE                        # Licença MIT (copyright shxsaimon)
└── README.md                      # Documentação voltada ao usuário final
```

### 5.3 Caminhos e Persistência Local
- **Diretório do aplicativo (`APP_DIR` em [config.py](../src/wavle/config.py)):**
  - Empacotado (`sys.frozen`): pasta onde está `Wavle.exe`.
  - Em desenvolvimento: raiz do repositório.
- **Ferramentas gerenciadas:** `<APP_DIR>/tools/<ferramenta>/` (ignorada no Git).
- **Preferências (`%LOCALAPPDATA%\Wavle\settings.json`):** arquivo JSON salvo ao fechar o app ou instalar ferramentas, contendo:
  - `urls` (lista de strings validadas com `is_youtube_url` ao carregar),
  - `ytdlp_path`, `ffmpeg_path`, `deno_path`,
  - `output_dir`, `audio_quality`, `include_playlists`, `theme`.

### 5.4 Fluxo Simplificado de Execução

```text
[UI Tkinter (app.py)]
   ├── Validação/Importação ──▶ links.py (YouTube-only)
   ├── Preferências ──────────▶ config.py (%LOCALAPPDATA%\Wavle\settings.json)
   ├── Instalar Ferramenta ───▶ Thread worker ──▶ services/tools.py ──▶ APP_DIR/tools/ (c/ UAC se preciso)
   └── Iniciar Downloads ─────▶ Thread worker ──▶ yt-dlp.exe (--batch-file + ffmpeg.exe + deno opcional)
                                                      │
                                                      ▼ (stdout/status via queue.Queue)
                                                Log e status na UI
```

---

## 6. Build, Testes e Distribuição

- **Testes automatizados (`unittest`):**
  ```powershell
  $env:PYTHONPATH = 'src'
  python -m unittest discover -s tests -v
  ```
  Cobrem atualmente regras de links/importação (`tests/test_links.py`) e caminho de configurações/instalação de ferramentas (`tests/test_tools.py`). UI e execução de downloads não possuem suíte automatizada no momento.
- **Build do executável Windows:**
  - Executado via `.\build.ps1` (chama `python -m PyInstaller --clean --noconfirm Wavle.spec`), gerando `dist/Wavle.exe` sem console e com `assets/Wavle.ico`.
- **Versionamento e Releases:**
  - A versão do projeto é mantida em sincronia entre `pyproject.toml` e `src/wavle/__init__.py`.
  - O código-fonte usa licença **MIT** ([LICENSE](../LICENSE)); os executáveis baixados pelo usuário seguem suas respectivas licenças (a build usada do FFmpeg é **GPL** para Windows x64).

---

## 7. Direção Arquitetural e Planos Futuros

### 7.1 Evolução da Arquitetura
- **Separação gradual entre núcleo (*core*) e interface (*UI*):** hoje [app.py](../src/wavle/app.py) (~1.176 linhas) concentra widgets Tkinter, gerenciamento de fila, leitura/escrita de preferências e controle de subprocessos. A diretriz arquitetural futura é extrair gradualmente a lógica de negócio (fila, persistência de configurações, orquestrador de downloads) para módulos independentes da camada visual, facilitando testes automatizados e permitindo reutilizar o núcleo em outras interfaces.

### 7.2 Expansão de Plataformas e Stack
- **Multiplataforma e Android:** há intenção futura de disponibilizar o Wavle para outros sistemas operacionais além do Windows (desktop multiplataforma e Android).
- **Flexibilidade de stack:** a stack atual (Python + Tkinter sem dependências externas de runtime) atende bem ao escopo atual e pode ser mantida enquanto suprir as necessidades; contudo, não é imutável caso uma mudança de tecnologia seja necessária para viabilizar novas plataformas (especialmente mobile/Android).

### 7.3 Ideias de Produto em Avaliação
- **Suporte indireto ao Spotify:** como o `yt-dlp` não baixa conteúdo diretamente do Spotify, a abordagem considerada para o futuro é integrar uma solução auxiliar (como o `spotdl` ou fluxo equivalente).
- **Novos recursos funcionais (exploratórios):**
  - Suporte a outros formatos de áudio além de MP3 (ex.: M4A, Opus, WAV, FLAC).
  - Gravação de metadados ID3 e capa de álbum embutida.
  - Barra de progresso visual por faixa/playlist (além do log textual).
  - Verificação/atualização integrada das ferramentas externas e do próprio Wavle.
  - Suporte a múltiplos idiomas na interface (ex.: inglês além de PT-BR).
- **Distribuição:** manter o foco atual em executável portátil nas Releases do GitHub, avaliando futuramente instaladores Windows ou gerenciadores de pacotes conforme a maturidade do projeto.
