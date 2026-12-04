# Utvärdering av model5 (imgsz 640, SAHI 2x2)

## Del 1: testbilder (1962 bilder, IoU ≥ 0.5)

Missar = andel riktiga objekt som modellen inte hittar.

### Missar och falsklarm per konfidensgräns (alla klasser)

| Gräns | Hittade | Missade | Missar % | Falsklarm |
|---|---|---|---|---|
| 0.1 | 13113 | 1674 | 11 % | 7079 |
| 0.2 | 12844 | 1943 | 13 % | 4283 |
| 0.3 ← backend | 12611 | 2176 | 15 % | 3039 |
| 0.4 | 12386 | 2401 | 16 % | 2235 |
| 0.5 | 12104 | 2683 | 18 % | 1673 |

### Per klass vid gräns 0.3

| Klass | Antal | Missar % | Falsklarm | Missar liten | Missar mellan | Missar stor |
|---|---|---|---|---|---|---|
| person | 3513 | 12 % | 579 | 43 % (343) | 19 % (701) | 6 % (2469) |
| hands | 2376 | 15 % | 498 | 24 % (997) | 8 % (1185) | 7 % (194) |
| head | 1745 | 7 % | 221 | 23 % (376) | 3 % (965) | 1 % (404) |
| face | 1358 | 8 % | 141 | 20 % (392) | 2 % (861) | 3 % (105) |
| ear | 1192 | 12 % | 221 | 12 % (1131) | 10 % (61) | - |
| helmet | 1062 | 19 % | 394 | 33 % (483) | 8 % (480) | 6 % (99) |
| machinery | 825 | 12 % | 98 | 43 % (47) | 26 % (145) | 7 % (633) |
| safety_vest | 754 | 16 % | 212 | 42 % (179) | 9 % (312) | 7 % (263) |
| safety_shoes | 610 | 37 % | 220 | 35 % (414) | 37 % (186) | 100 % (10) |
| gloves | 455 | 39 % | 234 | 54 % (213) | 25 % (199) | 30 % (43) |
| face_mask | 349 | 14 % | 62 | 46 % (68) | 11 % (142) | 1 % (139) |
| goggles | 303 | 30 % | 90 | 39 % (141) | 21 % (157) | 60 % (5) |
| vehicle | 245 | 28 % | 69 | 32 % (142) | 32 % (50) | 13 % (53) |

Storlek = boxens yta i bilden: liten < 0,5 %, mellan 0,5–5 %, stor > 5 %. Talet i parentes är antal objekt.
