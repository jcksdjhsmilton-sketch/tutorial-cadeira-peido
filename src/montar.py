import json, os, sys, glob, wave, subprocess, re
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from comum import voz
TL = json.load(open('build/timeline.json'))
SR = 44100
rng = np.random.default_rng(5)

def tt(d): return np.arange(int(d*SR))/SR
def ruido(d): return rng.uniform(-1,1,int(d*SR))
def lp(x, n): return np.convolve(x, np.ones(n)/n, 'same')
def env(t, a, r): return np.minimum(1, t/a) * np.clip((t[-1]-t)/r, 0, 1)
def tom(f, d, dec): t = tt(d); return np.sin(2*np.pi*f*t)*np.exp(-t*dec)
def junta(total, itens):
    x = np.zeros(int(total*SR))
    for p, s in itens:
        i = int(p*SR); n = min(len(s), len(x)-i)
        if n > 0: x[i:i+n] += s[:n]
    return x

def peido(d=.55, f0=95, v=.8):
    t = tt(d)
    f = f0*(1-.35*t/d) + 14*np.sin(2*np.pi*11*t) + lp(ruido(d),400)*260
    fase = np.cumsum(f)/SR
    s = (fase % 1 < .28).astype(float) - .28
    s = lp(s, 14)*1.6 + lp(ruido(d), 30)*(fase % 1 < .3)*1.2
    s *= env(t,.02,.12)*(.75+.25*np.sin(2*np.pi*23*t))
    return v*np.tanh(2.2*s)

def som(nome):
    if nome=='peido': return peido()
    if nome=='peidao': return peido(1.3, 82, .95)
    if nome=='boom': t = tt(.9); return .8*np.sin(2*np.pi*np.cumsum(90*np.exp(-t*3)+32)/SR)*np.exp(-t*4) + .25*lp(ruido(.9),60)*np.exp(-t*12)
    if nome=='ranger':
        t = tt(.32); f = 330+170*np.sin(2*np.pi*3.3*t); p = np.cumsum(f)/SR
        return .22*((p%1)-.5)*(np.sin(2*np.pi*37*t)>-.2)*env(t,.03,.08)
    if nome=='assobio': t = tt(.9); f = 1500+260*np.sign(np.sin(2*np.pi*2.2*t)); return .13*np.sin(2*np.pi*np.cumsum(f)/SR)*env(t,.05,.1)
    if nome=='ding': return .28*(tom(1568,.8,6)+.5*tom(2350,.8,8))
    if nome=='coracao': return junta(.6, [(0,.7*tom(58,.2,18)),(.2,.5*tom(52,.2,18))])
    if nome=='grilo': t = tt(.09); c = .16*np.sin(2*np.pi*4300*t)*(np.sin(2*np.pi*55*t)>0)*env(t,.01,.02); return junta(1.6, [(p,c) for p in (0,.13,.62,.75,1.2,1.33)])
    if nome=='martelo': return junta(.6, [(p, .8*tom(190,.18,28)+.5*lp(ruido(.18),4)*np.exp(-tt(.18)*60)) for p in (0,.22)])
    if nome=='latido':
        t = tt(.16); p = np.cumsum(520-1500*t)/SR; b = .45*np.tanh(3*((p%1)-.5+.3*lp(ruido(.16),5)))*env(t,.01,.05)
        return junta(.55, [(0,b),(.26,b)])
    if nome=='choro': t = tt(1.3); f = 620-180*t+45*np.sin(2*np.pi*7*t); return .12*np.sin(2*np.pi*np.cumsum(f)/SR)*(.6+.4*np.sin(2*np.pi*3*t))*env(t,.05,.3)
    if nome=='clique': t = tt(.06); return .5*lp(ruido(.06),3)*np.exp(-t*90)
    if nome=='passos': return junta(2.4, [(i*.3, .28*tom(330 if i%2 else 294,.22,16)) for i in range(8)])
    if nome=='suspense': t = tt(1.6); return .2*(np.sin(2*np.pi*np.cumsum(110+90*t)/SR)+np.sin(2*np.pi*np.cumsum(117+96*t)/SR))*(t/1.6)*env(t,.05,.05)
    if nome=='palma': return .9*lp(ruido(.12),3)*np.exp(-tt(.12)*45)
    if nome=='talher': return .2*(tom(2900,.25,22)+tom(4100,.25,30))
    if nome=='whoosh': t = tt(.22); return .12*lp(ruido(.22),8)*np.sin(np.pi*t/.22)**2
    raise ValueError(nome)

def audio():
    total = TL['quadros']/TL['fps']
    itens = []
    for i, c in enumerate(TL['cenas']):
        if i: itens.append((c['ini']-.1, som('whoosh')))
        for nome, f in c['sons']: itens.append((c['ini']+f*c['dur'], som(nome)))
    x = np.clip(junta(total, itens), -1, 1)
    with wave.open('build/efeitos.wav','wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x*30000).astype('<i2').tobytes())

def fonte(s):
    for p in ('build/fonte.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'):
        try: return ImageFont.truetype(p, s)
        except OSError: pass
    return ImageFont.load_default()

def legendas():
    # tempos reais por palavra (transcrição do MP3 em audio/) quando disponíveis
    try:
        palavras = json.load(open('build/words.json'))
    except Exception:
        palavras = []
    if palavras:
        res = []
        def norm(s): return s.strip('.,:').lower()
        i = 0
        for c in TL['cenas']:
            ws = c['fala'].split()
            itens = []
            for w in ws:
                # casa a próxima palavra transcrita com a palavra do roteiro;
                # se o whisper duplicou/omitou uma palavra curta, reaproveita o tempo atual
                nw = norm(w)
                j = i
                while j < len(palavras) and norm(palavras[j]['word']) != nw and not nw.startswith(norm(palavras[j]['word'])):
                    j += 1
                if j < len(palavras) and j - i <= 2:
                    itens.append((w, palavras[j]['start'], palavras[j]['end'])); i = j + 1
                elif i < len(palavras):
                    itens.append((w, palavras[i]['start'], palavras[i]['end']))
                else:
                    itens.append((w, c['ini'], c['ini'] + c['dur']))
            blocos = [[]]
            for it in itens:
                w = it[0]; b = blocos[-1]
                if b and (len(b) >= 3 or len(' '.join(x[0] for x in b) + w) > 18 or b[-1][0][-1] in '.,:'):
                    blocos.append([]); b = blocos[-1]
                b.append(it)
            res += blocos
        return res
    res = []
    for c in TL['cenas']:
        ws = c['fala'].split(); pesos = [len(w)+2+(5 if w[-1] in '.,:' else 0) for w in ws]
        t = c['ini']; util = c['dur']*.96; blocos = [[]]
        for w, p in zip(ws, pesos):
            d = util*p/sum(pesos)
            b = blocos[-1]
            if b and (len(b)>=3 or len(' '.join(x[0] for x in b)+w)>18 or b[-1][0][-1] in '.,:'): blocos.append([]); b = blocos[-1]
            b.append((w, t, t+d)); t += d
        res += blocos
    return res

def desenhar(img, bloco, agora):
    d = ImageDraw.Draw(img); s = 70
    frase = ' '.join(w[0] for w in bloco)
    while d.textlength(frase, font=fonte(s)) > 960: s -= 4
    f = fonte(s); x = (1080-d.textlength(frase, font=f))/2; y = 1545
    for w, a, b in bloco:
        cor = (255,225,60) if a <= agora < b else (255,255,255)
        d.text((x,y), w, font=f, fill=cor, stroke_width=7, stroke_fill=(0,0,0))
        x += d.textlength(w+' ', font=f)

def codificar(pasta, saida):
    cmd = ['ffmpeg','-y','-loglevel','error','-framerate',str(TL['fps']),'-i',pasta+'/f%05d.jpg','-i','build/efeitos.wav']
    v = voz()
    if v: cmd += ['-i',v,'-filter_complex','[1:a]volume=0.45[s];[s][2:a]amix=inputs=2:duration=first:normalize=0[a]','-map','0:v','-map','[a]']
    cmd += ['-c:v','libx264','-preset','slow','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest',saida]
    subprocess.run(cmd, check=True)

if '--preview' in sys.argv:
    fs = sorted(glob.glob('build/preview/*.jpg'))
    folha = Image.new('RGB', (7*270, 3*480))
    for i, p in enumerate(fs):
        im = Image.open(p).resize((270,480)); ImageDraw.Draw(im).text((8,8), TL['cenas'][i]['id'], fill=(255,255,0), font=fonte(26))
        folha.paste(im, ((i%7)*270, (i//7)*480))
    folha.save('build/preview.jpg', quality=85)
    audio()
else:
    n = len(glob.glob('build/frames/*.jpg'))
    assert n == TL['quadros'], 'faltam quadros: %d de %d' % (n, TL['quadros'])
    audio()
    codificar('build/frames', 'video_sem_legenda.mp4')
    os.makedirs('build/leg', exist_ok=True)
    blocos = legendas()
    for q in range(TL['quadros']):
        agora = q/TL['fps']; im = Image.open('build/frames/f%05d.jpg'%q).convert('RGB')
        for b in blocos:
            if b[0][1] <= agora < b[-1][2]: desenhar(im, b, agora)
        im.save('build/leg/f%05d.jpg'%q, quality=95)
    codificar('build/leg', 'video_com_legenda.mp4')
