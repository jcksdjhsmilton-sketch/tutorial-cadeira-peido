import json, glob, os, subprocess
FPS = 30
VOZ_DUR = 52.35
# pausas medidas na voz do ElevenLabs (os cortes encostam nelas)
CORTES = [0.0,3.66,6.32,7.44,9.84,14.54,15.82,19.1,22.54,25.1,27.46,29.5,32.52,34.68,40.26,43.5,44.34,45.3,48.98,49.86,51.4]
PALAVRAS = [('Se',0.0,0.16),('você',0.16,0.36),('senta',0.36,0.78),('no',0.78,0.88),('jantar',0.88,1.2),('de',1.2,1.32),('família',1.32,1.74),('e',1.74,1.92),('a',1.92,2.0),('cadeira',2.0,2.28),('faz',2.28,2.44),('barulho',2.44,2.82),('de',2.82,2.96),('peido,',2.96,3.4),('a',3.66,3.76),('maioria',3.76,3.98),('das',3.98,4.2),('pessoas',4.2,4.54),('finge',4.54,5.0),('que',5.0,5.1),('nada',5.1,5.34),('aconteceu.',5.34,5.86),('Isso',6.32,6.54),('é',6.54,6.66),('um',6.66,6.76),('erro.',6.76,7.02),('Repara,',7.44,7.84),('a',8.2,8.32),('sua',8.32,8.44),('avó',8.44,8.7),('parou',8.7,9.0),('de',9.0,9.1),('mastigar.',9.1,9.56),('Ela',9.84,10.0),('tá',10.0,10.12),('com',10.12,10.26),('um',10.26,10.42),('garfo',10.42,10.6),('no',10.6,10.78),('ar,',10.78,10.98),('olhando',11.1,11.38),('pra',11.38,11.6),('você,',11.6,12.0),('tentando',12.2,12.58),('entender',12.58,12.92),('o',12.92,13.08),('que',13.08,13.14),('você',13.14,13.38),('comeu',13.38,13.72),('no',13.72,13.78),('almoço.',13.78,14.22),('São',14.54,14.72),('três',14.72,15.02),('passos.',15.02,15.6),('Primeiro,',15.82,16.26),('repete',16.48,16.84),('o',16.84,16.98),('barulho',16.98,17.34),('pra',17.34,17.48),('provar',17.48,17.9),('que',17.9,18.02),('foi',18.02,18.2),('a',18.2,18.32),('cadeira.',18.32,18.74),('Mexe.',19.1,19.56),('Mexe',19.74,20.12),('de',20.12,20.2),('novo.',20.2,20.48),('De',20.8,20.94),('ladinho.',20.94,21.38),('Rebolando.',21.76,22.22),('A',22.54,22.68),('cadeira',22.68,23.0),('fica',23.0,23.2),('muda.',23.2,23.7),('Justo',23.92,24.36),('agora.',24.36,24.56),('Segundo,',25.1,25.5),('leva',25.88,26.0),('a',26.0,26.2),('cadeira',26.2,26.54),('a',26.54,26.66),('julgamento.',26.66,27.08),('Em',27.46,27.6),('cima',27.6,27.82),('da',27.82,27.96),('mesa,',27.96,28.3),('do',28.5,28.58),('lado',28.58,28.8),('da',28.8,28.96),('farofa.',28.96,29.5),('Seu',29.5,29.94),('tio',29.94,30.16),('é',30.16,30.3),('o',30.3,30.36),('juiz.',30.36,30.82),('O',31.08,31.1),('cachorro',31.1,31.52),('é',31.52,31.66),('testemunha.',31.66,32.28),('Você',32.52,32.68),('chora',32.68,33.18),('e',33.18,33.32),('exige',33.32,33.7),('uma',33.7,33.82),('confissão.',33.82,34.38),('Se',34.68,34.76),('ela',34.76,34.88),('não',34.88,35.02),('falar',35.02,35.26),('nada,',35.26,35.7),('interroga',35.88,36.28),('todo',36.28,36.52),('mundo.',36.52,36.9),('Um',37.2,37.32),('por',37.32,37.52),('um.',37.52,37.72),('O',38.0,38.06),('tio,',38.06,38.4),('a',38.66,38.74),('tia,',38.74,39.12),('o',39.3,39.36),('cachorro.',39.36,39.88),('Terceiro,',40.26,40.76),('troca',40.92,41.24),('a',41.24,41.4),('sua',41.4,41.5),('cadeira',41.5,41.96),('pela',41.96,42.12),('cadeira',42.12,42.54),('da',42.54,42.64),('sua',42.64,42.84),('avó.',42.84,43.28),('E',43.5,43.56),('espera.',43.56,43.88),('Ela',44.34,44.5),('senta.',44.5,45.04),('Aí',45.3,45.4),('você',45.4,45.6),('levanta,',45.6,46.2),('olha',46.36,46.52),('no',46.52,46.68),('fundo',46.68,47.04),('do',47.04,47.22),('olho',47.22,47.4),('dela',47.4,47.74),('e',47.74,47.98),('bate',47.98,48.22),('palma.',48.22,48.7),('Devagar.',48.98,49.48),('Depois',49.86,50.14),('volta',50.14,50.48),('a',50.48,50.62),('comer.',50.62,50.9),('Educadamente.',51.4,51.9)]
PAUSAS = [6.21,7.29,8.09,9.75,14.43,18.90,19.67,22.48,23.83,24.92,37.85,40.12,43.33,44.23,48.84,49.73,51.13]
# (id, fala, peso extra, [(som, fracao da cena)])
CENAS = [
 ('s01','Se você senta no jantar de família e a cadeira faz barulho de peido,',8,[('ranger',.08),('peido',.80)]),
 ('s02','a maioria das pessoas finge que nada aconteceu.',0,[('assobio',.15)]),
 ('s03','Isso é um erro.',4,[('boom',0)]),
 ('s04','Repara: a sua avó parou de mastigar.',0,[('ding',.05)]),
 ('s05','Ela tá com o garfo no ar, olhando pra você, tentando entender o que você comeu no almoço.',0,[('coracao',.1),('coracao',.4),('coracao',.7)]),
 ('s06','São três passos.',4,[('boom',0)]),
 ('s07','Primeiro, repete o barulho pra provar que foi a cadeira.',0,[('ranger',.6)]),
 ('s08','Mexe. Mexe de novo. De ladinho. Rebolando.',4,[('ranger',.02),('ranger',.20),('ranger',.52),('ranger',.77)]),
 ('s09','A cadeira fica muda. Justo agora.',0,[('grilo',.1)]),
 ('s10','Segundo, leva a cadeira a julgamento.',0,[('boom',0),('martelo',.6)]),
 ('s11','Em cima da mesa, do lado da farofa.',0,[('ding',.55)]),
 ('s12','Seu tio é o juiz. O cachorro é testemunha.',0,[('martelo',.3),('latido',.62)]),
 ('s13','Você chora e exige uma confissão.',0,[('choro',.1)]),
 ('s14','Se ela não falar nada, interroga todo mundo. Um por um: o tio, a tia, o cachorro.',0,[('clique',.0),('clique',.58),('clique',.72),('latido',.86)]),
 ('s15','Terceiro, troca a sua cadeira pela cadeira da sua avó.',0,[('passos',.05)]),
 ('s16','E espera.',8,[('suspense',0)]),
 ('s17','Ela senta.',24,[('peidao',.68)]),
 ('s18','Aí você levanta, olha no fundo do olho dela e bate palma.',0,[('palma',.8)]),
 ('s19','Devagar.',8,[('palma',.1),('palma',.65)]),
 ('s20','Depois volta a comer.',0,[('talher',.3),('talher',.7)]),
 ('s21','Educadamente.',12,[('ding',.4),('peido',.85)]),
]

def voz():
    a = [f for e in ('mp3','wav','m4a','ogg') for f in glob.glob('audio/*.'+e)]
    return a[0] if a else None

def gerar():
    total = VOZ_DUR
    v = voz()
    if v:
        total = float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',v]))
    esc = total / VOZ_DUR
    if v and len(CORTES) == len(CENAS):
        cortes = [round(c*esc, 3) for c in CORTES]
        cortes[0] = 0.0
        palavras = [dict(word=w, start=round(s*esc,3), end=round(e*esc,3)) for w, s, e in PALAVRAS]
    else:
        pesos = [len(c[1]) + c[2] for c in CENAS]
        cortes, ac = [0.0], 0
        for i, p in enumerate(pesos[:-1]):
            ac += p
            alvo = ac / sum(pesos) * total
            perto = min(PAUSAS, key=lambda s: abs(s*esc - alvo))*esc
            if abs(perto - alvo) < .8 and perto > cortes[-1] + .8:
                alvo = perto
            cortes.append(max(alvo, cortes[-1] + .6))
        palavras = []
    cortes.append(total + .65)
    q = [round(c*FPS) for c in cortes]
    cenas = [dict(id=c[0], fala=c[1], ini=q[i]/FPS, dur=(q[i+1]-q[i])/FPS, q0=q[i], q1=q[i+1], sons=c[3]) for i, c in enumerate(CENAS)]
    os.makedirs('build', exist_ok=True)
    json.dump(dict(fps=FPS, quadros=q[-1], cenas=cenas), open('build/timeline.json','w'), ensure_ascii=False, indent=1)
    json.dump(palavras, open('build/words.json','w'), ensure_ascii=False, indent=1)

if __name__ == '__main__':
    gerar()
