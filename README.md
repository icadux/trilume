# Trilume

<img src="web/trilume.png" width="120" alt="Ícone do Trilume">

Um programa só para as luzes e a tela do PC, no lugar de três. Feito para Windows 11, com a janela em português.

| Peça | Programa de fábrica | Como o Trilume fala com ela |
|---|---|---|
| Controladora de LED Nollie8 | NollieRGB | direto, por USB |
| Tela de water cooler (480x480) | R5ync | direto, pela porta serial USB |
| Placa-mãe ASUS, memórias e fita | Armoury Crate | pelo serviço de luz da ASUS (AURA Service) |

Não precisa ter as três. A que faltar aparece como desconectada e as outras funcionam.

## O que faz

- 43 efeitos de luz (básicos, movimento, arco-íris e climas), em todas as luzes ou em cada saída. Você escolhe quais aparecem na tela.
- Mapa do gabinete: arraste cada peça para o lugar em que ela está, sem depender da ordem dos cabos. O efeito pode atravessar o PC de uma peça para a outra.
- Roda de cores, amostras animadas de cada efeito e prévia ao vivo da tela e das luzes.
- Foto, GIF ou vídeo de até 60 segundos na tela do water cooler, com brilho e rotação.
- "Acertar a cor": compensa a diferença dos LEDs da memória, da placa e da fita.
- Salvar, "Meu visual" e perfis com nome.
- Ícone perto do relógio e início junto com o Windows.

## Serve no meu PC?

Confira o código USB no Gerenciador de Dispositivos (Propriedades → Detalhes → IDs de hardware):

| Peça | Código |
|---|---|
| Nollie8 | `VID_16D5` e `PID_2A08` |
| Tela do water cooler | `VID_33C3` e `PID_7791` |
| ASUS | o AURA Service precisa estar instalado |

Outros modelos de controladora e de tela não são reconhecidos.

## Como instalar

1. Instale o [Python 3.12](https://www.python.org/downloads/) e o [ffmpeg](https://ffmpeg.org/download.html), com o `ffmpeg` no PATH. O ffmpeg é usado para GIF e vídeo.
2. Baixe este projeto em **Code → Download ZIP** e extraia em uma pasta fixa.
3. Nessa pasta, instale o que falta:

   ```powershell
   pip install -r requirements.txt
   ```

4. Feche o NollieRGB e o R5ync. Cada peça aceita um programa por vez.
5. Abra:

   ```powershell
   pythonw painel.py
   ```

Na primeira vez ele cria um atalho no menu Iniciar. A janela usa o Microsoft Edge; sem ele, abre no navegador padrão.

### Primeiros ajustes

- **Quantidade de LEDs:** cada saída começa com 126. Coloque o número certo de cada uma.
- **Peças ASUS:** antes de abrir o Trilume pela primeira vez, aplique um efeito qualquer em todas as peças pelo Armoury Crate. O Trilume lê dali a lista das suas peças e guarda em `modelo-asus.xml`. Se trocar de placa ou de memória, apague esse arquivo e repita.

## Seus dados

Tudo fica no seu PC, na pasta `dados`: configurações, imagens e o registro de erros. A janela só atende o próprio computador, em `127.0.0.1:47815`, e o Trilume não envia nada para a internet.

## Arquivos

- `painel.py`: programa principal, mídia, perfis e a janela.
- `efeitos.py`: os efeitos de luz.
- `pecas.py`: conversa com a controladora, a tela e a ASUS.
- `bandeja.py`: ícone perto do relógio.
- `janela.py`: põe o ícone do Trilume na janela.
- `asus.ps1`: entrega o roteiro de luz ao serviço da ASUS.
- `web/`: a janela e o ícone (`icone.py` desenha o ícone).

`python painel.py --inicio` abre sem mostrar a janela.

## Limites

- Testado em um PC só: placa TUF GAMING B550M-PLUS, memórias ADATA, Nollie8 e tela TXW818-ST7701S. Em outras peças ASUS deve funcionar, mas ninguém testou ainda.
- A cor da placa e das memórias leva cerca de 1 segundo para mudar.
- Não mexe em firmware.

Não funcionou no seu? Abra uma [issue](https://github.com/icadux/trilume/issues) com o modelo das peças e o arquivo `dados\painel.log`. Antes de enviar, veja se não há nada seu nele, como nomes de arquivos.

## Licença e créditos

Software livre, sob a [GNU GPL, versão 3](LICENSE). Você pode usar, mudar e distribuir, mantendo a mesma licença. Vem sem garantia.

O protocolo da Nollie8 foi aprendido com o projeto [OpenRGB](https://openrgb.org).

Projeto independente, sem ligação com ASUS, Nollie, R5ync ou Microsoft.
