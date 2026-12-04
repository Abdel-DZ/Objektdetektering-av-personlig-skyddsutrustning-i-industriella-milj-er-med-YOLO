# Utvärdering av model5 (imgsz 960)

## Del 1: testbilder (1962 bilder, IoU ≥ 0.5)

Missar = andel riktiga objekt som modellen inte hittar.

### Missar och falsklarm per konfidensgräns (alla klasser)

| Gräns | Hittade | Missade | Missar % | Falsklarm |
|---|---|---|---|---|
| 0.1 | 12817 | 1970 | 13 % | 6401 |
| 0.2 | 12490 | 2297 | 16 % | 3757 |
| 0.3 ← backend | 12221 | 2566 | 17 % | 2579 |
| 0.4 | 11927 | 2860 | 19 % | 1898 |
| 0.5 | 11542 | 3245 | 22 % | 1407 |

### Per klass vid gräns 0.3

| Klass | Antal | Missar % | Falsklarm | Missar liten | Missar mellan | Missar stor |
|---|---|---|---|---|---|---|
| person | 3513 | 13 % | 740 | 49 % (343) | 21 % (701) | 6 % (2469) |
| hands | 2376 | 18 % | 332 | 29 % (997) | 10 % (1185) | 9 % (194) |
| head | 1745 | 8 % | 180 | 28 % (376) | 3 % (965) | 2 % (404) |
| face | 1358 | 9 % | 94 | 24 % (392) | 3 % (861) | 8 % (105) |
| ear | 1192 | 16 % | 141 | 16 % (1131) | 15 % (61) | - |
| helmet | 1062 | 24 % | 329 | 37 % (483) | 14 % (480) | 8 % (99) |
| machinery | 825 | 13 % | 116 | 47 % (47) | 30 % (145) | 7 % (633) |
| safety_vest | 754 | 18 % | 183 | 45 % (179) | 12 % (312) | 6 % (263) |
| safety_shoes | 610 | 40 % | 143 | 38 % (414) | 42 % (186) | 100 % (10) |
| gloves | 455 | 49 % | 139 | 64 % (213) | 35 % (199) | 37 % (43) |
| face_mask | 349 | 18 % | 61 | 50 % (68) | 16 % (142) | 4 % (139) |
| goggles | 303 | 34 % | 71 | 43 % (141) | 25 % (157) | 80 % (5) |
| vehicle | 245 | 36 % | 50 | 39 % (142) | 46 % (50) | 15 % (53) |

Storlek = boxens yta i bilden: liten < 0,5 %, mellan 0,5–5 %, stor > 5 %. Talet i parentes är antal objekt.
