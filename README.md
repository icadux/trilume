# Trilume

<img src="web/trilume.png" width="120" alt="Ícone do Trilume">

Um programa só para as luzes e a tela do PC, no lugar de três:

| Peça | Antes | Como o Trilume fala com ela |
|---|---|---|
| Controladora de LED Nollie8 | NollieRGB | direto, por USB |
| Tela do water cooler (4", 480x480) | R5ync | direto, pela porta serial USB |
| Placa-mãe ASUS, memórias e fita | Armoury Crate | pelo serviço de luz da ASUS (AURA Service) |

## O que faz

- 43 efeitos de luz (básicos, movimento, arco-íris e climas), em todas as luzes ou em cada saída. Você escolhe quais aparecem na tela.
- Mapa do gabinete: arraste cada peça para o lugar em que ela está, sem depender da ordem dos cabos. O efeito pode atravessar o PC de uma peça para a outra.
- Roda de cores, amostras animadas de cada efeito e prévia ao vivo da tela e das luzes.
- Foto, GIF ou vídeo de até 60 segundos na tela do water cooler, com brilho e rotação.
- "Acertar a cor": compensa a diferença dos LEDs da memória, da placa e da fita.
- Salvar, "Meu visual" e perfis com nome.
- Ícone perto do relógio e início junto com o Windows.

## O que precisa

- Windows 11, Python 3.12, `pip install numpy pillow` e o `ffmpeg` no PATH.
- Microsoft Edge, usado para desenhar a janela.
- O AURA Service instalado. O aplicativo Armoury Crate não precisa.
- NollieRGB e R5ync fechados: cada peça aceita um programa por vez.

## Como abrir

```powershell
pythonw painel.py
```

`--inicio` abre sem mostrar a janela. As configurações e as imagens ficam na pasta `dados`, que não vai para o repositório.

## Arquivos

- `painel.py`: programa principal, efeitos, mídia, perfis e a janela em `127.0.0.1:47815`.
- `efeitos.py`: os efeitos de luz.
- `pecas.py`: conversa com a controladora, a tela e a ASUS.
- `bandeja.py`: ícone perto do relógio.
- `janela.py`: põe o ícone do Trilume na janela.
- `asus.ps1`: entrega o roteiro de luz ao serviço da ASUS.
- `modelo-asus.xml`: lista das peças ASUS deste PC. Em outro PC, troque pelo `LastScript.xml` de lá.
- `web/`: a janela e o ícone (`icone.py` desenha o ícone).

## Limites

- Feito e testado em um PC só: TUF GAMING B550M-PLUS, 4 memórias ADATA, Nollie8 e tela TXW818-ST7701S.
- A cor da placa e das memórias leva cerca de 1 segundo para mudar.
- Não mexe em firmware.

O protocolo da Nollie8 foi aprendido com o projeto [OpenRGB](https://openrgb.org).
