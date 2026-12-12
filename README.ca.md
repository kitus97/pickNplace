# Pick and place amb un Franka Panda

[English](README.md) · **Català**

Un braç robòtic simulat amb [PyBullet](https://pybullet.org) recull cubs de dos colors i deixa cada color a la seva safata. No cal cap maquinari.

[![Demo: el braç classifica sis cubs en dues safates](docs/demo.png)](docs/demo.mp4)

*Clica la imatge per veure el vídeo (30 s, accelerat ×2): 6 cubs, `SEED = 42`, `ARM_SPEED = 2`.*

## Com executar-lo

Cal [uv](https://docs.astral.sh/uv/) i Python 3.12 o superior.

```bash
uv sync
uv run main.py
```

Les proves de la tria de peces:

```bash
uv run python -m unittest tests.test_pieces
```

Els paràmetres són al principi de `main.py`: nombre de cubs (`NUM_CUBES`), llavor (`SEED`) i velocitat del braç en rad/s (`ARM_SPEED`).

## Com funciona

1. **Escena.** Els cubs apareixen en posicions aleatòries, separats almenys 12 cm. Amb la mateixa llavor, l'escena sempre és la mateixa.
2. **Detecció.** `get_detections` llegeix del simulador la posició de cada cub i indica si ja s'ha processat.
3. **Tria.** `next_piece` descarta les peces ja processades, les de confiança inferior a 0,8 i les que són fora de la zona de treball. De la resta, tria la més propera a la pinça; si hi ha empat, la d'identificador més petit.
4. **Moviment.** La cinemàtica inversa calcula els angles per portar la pinça a cada punt, sempre mirant avall. El braç agafa el cub, el deixa a la safata i torna a la postura de repòs.
5. **Comprovació.** Un cub només compta com a encert si la seva posició final és la d'un cub recolzat a la safata.

El cub se subjecta només amb la força i la fricció dels dits, sense cap unió artificial entre la pinça i la peça.

## Resultats

Cubs que acaben a la safata correcta, amb 50 llavors diferents per fila:

| Cubs | `ARM_SPEED` | Ben classificats |
|---|---|---|
| 6 | 2 | 300 de 300 (100 %) |
| 6 | 5 | 268 de 300 (89 %) |
| 10 | 2 | 497 de 500 (99 %) |
| 10 | 5 | 448 de 500 (90 %) |

La velocitat és el factor que més hi influeix: si el braç va massa de pressa, el cub s'escapa de la pinça de camí a la safata.

## Decisions

- **Tornar al repòs després de cada cub.** La cinemàtica inversa busca la solució a partir de la postura actual. Si s'encadenen viatges sense tornar-hi, el braç acaba en postures forçades i colpeja els cubs en baixar.
- **Una cel·la per cub.** Cada safata es divideix en una quadrícula segons els cubs que li toquen, perquè no caiguin l'un sobre l'altre.
- **Comparar distàncies amb tolerància.** Dues peces a la mateixa distància poden donar valors lleugerament diferents en coma flotant, i l'empat no es detectaria.

## Limitacions

- **Les deteccions són perfectes.** Surten del simulador, no d'una càmera, i la confiança sempre és 1.
- **La zona de treball és una aproximació.** És un rectangle, però l'abast real s'assembla a un anell i depèn de l'alçada i de l'orientació de la pinça. A prop de la base (`x` ≈ 0,2 m) el braç no aconsegueix baixar fins al cub. Per això els cubs es col·loquen a partir de `x` = 0,3 m.
- **No es planifiquen trajectòries.** El braç no esquiva obstacles; es compta amb la separació entre cubs.
- **Nombre de cubs limitat.** Amb 12 cm de separació, a la zona n'hi caben entre 9 i 14 segons la llavor. Si se'n demanen més dels que hi caben, el programa no acaba de generar l'escena.

## Estructura

| Fitxer | Contingut |
|---|---|
| `main.py` | Escena, control del braç i bucle principal |
| `src/simulator.py` | `Detection` i `next_piece` |
| `tests/test_pieces.py` | Proves de la tria de peces |

## Següents passos

- Substituir les posicions del simulador per deteccions amb OpenCV i una càmera zenital.
- Tornar a intentar un cub quan l'agafada falla.
