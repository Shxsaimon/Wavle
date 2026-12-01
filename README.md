<h1><img src="assets/Wavle-mark.png" alt="" width="36" /> Wavle</h1>

[![Versão](https://img.shields.io/github/v/release/Shxsaimon/Wavle?label=vers%C3%A3o&color=6F00FF)](https://github.com/Shxsaimon/Wavle/releases/latest)
[![Licença MIT](https://img.shields.io/github/license/Shxsaimon/Wavle?label=licen%C3%A7a&color=6F00FF)](LICENSE)

O Wavle é um aplicativo para Windows que baixa o áudio de vídeos, playlists e artista (aba videos) do YouTube e o salva em MP3.

## Guia

<p align="center">
  <img src="assets/Wavle-guia.png" alt="Guia visual para configurar e usar o Wavle" width="720" />
</p>

## Recursos

- Adicionar links manualmente ou importar listas de arquivos CSV e TXT.
- Baixar áudio de vídeos individuais ou playlists completas.
- Escolher a qualidade do MP3 e a pasta de saída.
- Baixar e gerenciar o yt-dlp e o FFmpeg usados pelo aplicativo. O Deno é opcional.
- Usar a interface em tema claro ou escuro.

O Wavle aceita links do YouTube; ainda não baixa conteúdo do Spotify.

## Importação de CSV e TXT

- **CSV:** use uma coluna com o cabeçalho `Link YouTube`. Se esse cabeçalho não existir, o Wavle aceita uma única coluna cujo nome contenha `url` ou `link`. O arquivo deve ser separado por vírgulas; outras colunas são ignoradas.
- **TXT:** coloque um link completo do YouTube por linha, sem cabeçalho. Linhas vazias e linhas iniciadas por `#` são ignoradas.
- **Nos dois formatos:** links devem ser do YouTube (`youtube.com` ou `youtu.be`). Se houver qualquer linha preenchida que não seja um link aceito, a importação inteira é cancelada e nenhum link é adicionado. Links já presentes na fila são ignorados como duplicados.

## Instalação

1. Abra a página **Releases** do Wavle no GitHub.
2. Na versão desejada, expanda **Assets** e baixe `Wavle.exe`.
3. Abra o executável baixado para iniciar o aplicativo.

Não é necessário baixar os arquivos **Source code (zip)** ou **Source code (tar.gz)** para usar o Wavle. Eles contêm o código-fonte correspondente à versão da release, não o aplicativo pronto.

## Projetos e créditos

O Wavle utiliza ferramentas desenvolvidas e mantidas por outros projetos:

- [yt-dlp](https://github.com/yt-dlp/yt-dlp) — obtém a mídia do YouTube.
- [FFmpeg Builds](https://github.com/BtbN/FFmpeg-Builds) — fornece FFmpeg e ffprobe para extrair e converter o áudio. O Wavle baixa a build GPL para Windows x64.
- [Deno](https://github.com/denoland/deno) — runtime JavaScript opcional que o yt-dlp pode usar ao extrair mídia.
- [yt-dlp-gui-v2](https://github.com/kannagi0303/yt-dlp-gui-v2) — referência utilizada no desenvolvimento inicial do Wavle.

O Wavle baixa essas ferramentas quando solicitado; os executáveis de terceiros não fazem parte deste código-fonte. Cada projeto mantém seus próprios termos e avisos de licença; consulte os repositórios oficiais para obter os detalhes atuais.

## Licença

O código do Wavle é distribuído sob a licença MIT. Consulte o arquivo [LICENSE](LICENSE).

## Informações importantes

- É necessária uma conexão com a internet para baixar as ferramentas e obter mídia.
- A pessoa que usa o aplicativo é responsável por respeitar as leis aplicáveis, os termos da plataforma e os direitos de quem criou o conteúdo.
