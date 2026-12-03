# Utvärdering av model5

## Del 1: testbilder (1962 bilder, IoU ≥ 0.5)

Missar = andel riktiga objekt som modellen inte hittar.

### Missar och falsklarm per konfidensgräns (alla klasser)

| Gräns | Hittade | Missade | Missar % | Falsklarm |
|---|---|---|---|---|
| 0.1 | 12567 | 2220 | 15 % | 5260 |
| 0.2 | 12236 | 2551 | 17 % | 3040 |
| 0.3 ← backend | 11963 | 2824 | 19 % | 2037 |
| 0.4 | 11676 | 3111 | 21 % | 1463 |
| 0.5 | 11352 | 3435 | 23 % | 1055 |

### Per klass vid gräns 0.3

| Klass | Antal | Missar % | Falsklarm | Missar liten | Missar mellan | Missar stor |
|---|---|---|---|---|---|---|
| person | 3513 | 13 % | 411 | 53 % (343) | 20 % (701) | 6 % (2469) |
| hands | 2376 | 21 % | 330 | 37 % (997) | 9 % (1185) | 8 % (194) |
| head | 1745 | 10 % | 154 | 39 % (376) | 3 % (965) | 1 % (404) |
| face | 1358 | 12 % | 93 | 34 % (392) | 3 % (861) | 3 % (105) |
| ear | 1192 | 23 % | 150 | 24 % (1131) | 10 % (61) | - |
| helmet | 1062 | 25 % | 273 | 41 % (483) | 13 % (480) | 7 % (99) |
| machinery | 825 | 11 % | 72 | 43 % (47) | 26 % (145) | 6 % (633) |
| safety_vest | 754 | 18 % | 150 | 45 % (179) | 12 % (312) | 7 % (263) |
| safety_shoes | 610 | 47 % | 133 | 48 % (414) | 41 % (186) | 100 % (10) |
| gloves | 455 | 51 % | 114 | 69 % (213) | 35 % (199) | 33 % (43) |
| face_mask | 349 | 15 % | 41 | 49 % (68) | 11 % (142) | 1 % (139) |
| goggles | 303 | 39 % | 65 | 57 % (141) | 22 % (157) | 60 % (5) |
| vehicle | 245 | 33 % | 51 | 42 % (142) | 30 % (50) | 13 % (53) |

Storlek = boxens yta i bilden: liten < 0,5 %, mellan 0,5–5 %, stor > 5 %. Talet i parentes är antal objekt.

## Del 2: videor (gräns 0.3, utan facit)

Tappfrekvens = andel bildrutor där en spårad person inte hittas fast hen fortfarande är i bild. Hjälm/väst = andel person-rutor där utrustningen hittas.

| Video | Rutor | Personer (spår) | Korta spår | Tappfrekvens | Hjälm hittad | Väst hittad |
|---|---|---|---|---|---|---|
| video_01.mp4 | 1500 | 2 | 1 | 2 % | 0 % | 6 % |
| video_03.mp4 | 1500 | 30 | 22 | 45 % | 12 % | 0 % |
| video_05.mp4 | 1500 | 23 | 13 | 12 % | 19 % | 85 % |

Korta spår (< 10 rutor) är ofta falsklarm eller en person som bytt id.
