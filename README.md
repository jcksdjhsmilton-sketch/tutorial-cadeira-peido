# Tutorial: a cadeira fez barulho de peido

Cenas 3D low-poly (Blender/Cycles) renderizadas no GitHub Actions. O vídeo pronto fica em **Releases**.

## Para quem for sincronizar a voz (outro agente)
- `video_sem_legenda.mp4`: cenas + efeitos. Use este como base para pôr a voz e as legendas.
- `video_com_legenda.mp4`: mesma coisa com legendas em tempo **estimado**.
- `timeline.json`: início e duração de cada cena (s01 a s21) e a fala prevista.
- `efeitos.wav`: só os efeitos sonoros.

Para mudar o tempo das cenas, edite `CENAS` e `PAUSAS` em `src/comum.py` e faça push.
Se houver um MP3 em `audio/`, o render usa a duração dele e mistura a voz sozinho.

A voz não foi transcrita: as falas seguem `roteiro_elevenlabs.txt`.
