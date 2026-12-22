import json, glob, os, subprocess
FPS = 30
VOZ_DUR = 52.35
# pausas medidas na voz do ElevenLabs (os cortes encostam nelas)
PAUSAS = [6.21,7.29,8.09,9.75,14.43,18.90,19.67,22.48,23.83,24.92,37.85,40.12,43.33,44.23,48.84,49.73,51.13]
# (id, fala, peso extra, [(som, fracao da cena)])
CENAS = [
 ('s01','Se você senta no jantar de família e a cadeira faz barulho de peido,',8,[('ranger',.08),('peido',.76)]),
 ('s02','a maioria das pessoas finge que nada aconteceu.',0,[('assobio',.15)]),
 ('s03','Isso é um erro.',4,[('boom',0)]),
 ('s04','Repara: a sua avó parou de mastigar.',0,[('ding',.05)]),
 ('s05','Ela tá com o garfo no ar, olhando pra você, tentando entender o que você comeu no almoço.',0,[('coracao',.1),('coracao',.4),('coracao',.7)]),
 ('s06','São três passos.',4,[('boom',0)]),
 ('s07','Primeiro, repete o barulho pra provar que foi a cadeira.',0,[('ranger',.6)]),
 ('s08','Mexe. Mexe de novo. De ladinho. Rebolando.',4,[('ranger',.02),('ranger',.27),('ranger',.52),('ranger',.77)]),
 ('s09','A cadeira fica muda. Justo agora.',0,[('grilo',.1)]),
 ('s10','Segundo, leva a cadeira a julgamento.',0,[('boom',0),('martelo',.6)]),
 ('s11','Em cima da mesa, do lado da farofa.',0,[('ding',.55)]),
 ('s12','Seu tio é o juiz. O cachorro é testemunha.',0,[('martelo',.3),('latido',.62)]),
 ('s13','Você chora e exige uma confissão.',0,[('choro',.1)]),
 ('s14','Se ela não falar nada, interroga todo mundo. Um por um: o tio, a tia, o cachorro.',0,[('clique',.0),('clique',.58),('clique',.72),('latido',.86)]),
 ('s15','Terceiro, troca a sua cadeira pela cadeira da sua avó.',0,[('passos',.05)]),
 ('s16','E espera.',8,[('suspense',0)]),
 ('s17','Ela senta.',24,[('peidao',.45)]),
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
    pesos = [len(c[1]) + c[2] for c in CENAS]
    cortes, ac = [0.0], 0
    for i, p in enumerate(pesos[:-1]):
        ac += p
        alvo = ac / sum(pesos) * total
        perto = min(PAUSAS, key=lambda s: abs(s*esc - alvo))*esc
        if abs(perto - alvo) < .8 and perto > cortes[-1] + .8:
            alvo = perto
        cortes.append(max(alvo, cortes[-1] + .6))
    cortes.append(total + .65)
    q = [round(c*FPS) for c in cortes]
    cenas = [dict(id=c[0], fala=c[1], ini=q[i]/FPS, dur=(q[i+1]-q[i])/FPS, q0=q[i], q1=q[i+1], sons=c[3]) for i, c in enumerate(CENAS)]
    os.makedirs('build', exist_ok=True)
    json.dump(dict(fps=FPS, quadros=q[-1], cenas=cenas), open('build/timeline.json','w'), ensure_ascii=False, indent=1)

if __name__ == '__main__':
    gerar()
