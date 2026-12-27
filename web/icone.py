"""Desenha o icone do Trilume: tres arcos de luz em volta da tela."""
import math, os
from PIL import Image, ImageDraw, ImageFilter
AQUI = os.path.dirname(os.path.abspath(__file__)); N = 1024
CORES = ((255, 92, 72), (255, 196, 61), (64, 200, 255))
def desenhar(pequeno):
    im = Image.new('RGBA', (N, N)); d = ImageDraw.Draw(im); m = 0 if pequeno else 40
    d.rounded_rectangle((m, m, N - m, N - m), 232, fill=(17, 19, 24, 255))
    r, e, vao = (345, 150, 21) if pequeno else (305, 104, 15); arcos = Image.new('RGBA', (N, N)); a = ImageDraw.Draw(arcos); c = N / 2
    for i, cor in enumerate(CORES):
        ini, fim = -62 + i * 120 + vao, -62 + (i + 1) * 120 - vao
        for k in range(601):
            g = math.radians(ini + (fim - ini) * k / 600); x, y = c + r * math.cos(g), c + r * math.sin(g)
            a.ellipse((x - e / 2, y - e / 2, x + e / 2, y + e / 2), fill=cor)
    if not pequeno:
        luz = arcos.filter(ImageFilter.GaussianBlur(46)); luz.putalpha(luz.getchannel('A').point(lambda v: int(v * .5)))
        base = im.getchannel('A'); im.alpha_composite(luz); im.putalpha(base)
    im.alpha_composite(arcos); t = 128 if pequeno else 116
    ImageDraw.Draw(im).rounded_rectangle((c - t, c - t, c + t, c + t), 46, fill=(246, 247, 249, 255))
    return im
g, p = desenhar(False), desenhar(True)
g.resize((512, 512), Image.LANCZOS).save(os.path.join(AQUI, 'trilume.png'))
tams = [256, 128, 64, 48, 32, 24, 20, 16]; ims = [(p if t <= 32 else g).resize((t, t), Image.LANCZOS) for t in tams]
ims[0].save(os.path.join(AQUI, 'trilume.ico'), sizes=[(t, t) for t in tams], append_images=ims[1:])
