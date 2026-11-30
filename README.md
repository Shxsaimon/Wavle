# Wavle

O Wavle é um aplicativo para Windows que baixa o áudio de vídeos, playlists e artista (aba videos) do YouTube e o salva em MP3.

## Recursos

- Adicionar links manualmente ou importar listas de arquivos CSV e TXT.
- Baixar aúdio de vídeos individuais ou playlists completas.
- Escolher a qualidade do MP3 e a pasta de saída.
- Baixar e gerenciar o yt-dlp e o FFmpeg usados pelo aplicativo. O Deno é opcional.
- Usar a interface em tema claro ou escuro.

O Wavle aceita links do YouTube; ainda não baixa conteúdo do Spotify.

## Instalação

1. Abra a página **Releases** do Wavle no GitHub.
2. Na versão desejada, expanda **Assets** e baixe `Wavle.exe`.
3. Abra o executável baixado para iniciar o aplicativo.

Não é necessário baixar os arquivos **Source code (zip)** para usar o Wavle. Eles contêm o código-fonte correspondente à versão da release, não o aplicativo pronto.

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
