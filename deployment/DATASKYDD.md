# SafetyVision: dataskydd (GDPR)

Den här texten beskriver vilka uppgifter SafetyVision hanterar, hur länge de sparas och vem som ser dem. Den är skriven för att kunden ska kunna informera anställda och skyddsombud/fack. Den är inget juridiskt utlåtande: kunden är personuppgiftsansvarig och bör göra en egen bedömning (en konsekvensbedömning, DPIA, rekommenderas vid kameraövervakning på arbetsplatser).

## Syfte
Att minska olyckor genom att upptäcka när skyddsutrustning saknas (hjälm, väst m.m.) och att följa utvecklingen över tid, så att arbetet med säkerhetskulturen kan mätas. Systemet är **inte** gjort för att bedöma enskilda anställda.

## Vad systemet gör och inte gör
| | |
|---|---|
| Kamerabild | Analyseras i datorn och **sparas inte**. Ingen inspelning. |
| Ansikten / namn | Används inte. Ingen ansiktsigenkänning. |
| Personnummer i loggen | Anonyma nummer per dag och kamera ("Person 7"). Börjar om på 1 varje dag. |
| Igenkänning under dagen | En person som går ut och in får samma nummer samma dag. Bara färgsiffror (kläder) hålls i minnet, aldrig bilder, och de töms vid midnatt. |

## Vad som sparas och hur länge
| Uppgift | Exempel | Sparas |
|---|---|---|
| Detaljlogg per person | "Person 7 saknar hjälm 07:42–09:15, Lager" | Vald tid i appen (standard **90 dagar**), sedan raderas den automatiskt varje natt |
| Händelser | "Person ID:7 missing: helmet" | Samma tid som detaljloggen |
| Anonym statistik | "4 mars, Lager: 12 personer utan hjälm, 91 % följde reglerna" | Utan tidsgräns. Innehåller inga personnummer. |
| Säkerhetskopior av databasen | | 14 dagar |
| Programmets loggfiler | | 30 dagar |
| Användarkonton (de som loggar in i appen) | e-post, namn, roll, krypterat lösenord | Tills kontot tas bort |

Detaljloggen räknas om till anonym statistik innan den raderas. Därför fungerar årsstatistik och trender (ökar eller minskar antalet som saknar skyddsutrustning?) även när detaljerna är borta.

## Vem ser vad
- **Operatör:** liveview, larm, loggar och statistik.
- **Arbetsledare (manager):** som operatör, och kan dessutom ändra kameror och inställningar.
- **Admin:** allt, inklusive användare, säkerhetskopior och lagringstid.

All trafik till appen går över krypterad anslutning (HTTPS). Data lagras bara på kundens egen dator.

## Uppgifter som lämnar datorn (bara om kunden slår på det)
- **AI-kontroll av larm (av som standard):** för att undvika falsklarm skickas en utklippt bild av **den person** larmet gäller till Anthropic (Claude API), aldrig hela kamerabilden. Svaret är "bekräftat" eller "avfärdat" med en kort motivering. Kunden bör läsa Anthropics villkor för dataskydd innan funktionen slås på.
- **E-post och Teams (av som standard):** ett textmeddelande som "PPE-larm: Lager: Person 4 saknar väst sedan 07:42". Ingen bild.

## Rekommendationer till kunden
- Informera de anställda innan systemet tas i bruk, till exempel med skyltar vid kamerorna och ett informationsmöte. Samverka med skyddsombud och fack (i Sverige: MBL).
- Välj kortast möjliga lagringstid för detaljloggen. Statistiken påverkas inte.
- Använd resultaten för utbildning och för att förbättra säkerheten, inte för att straffa enskilda.
- Ge bara admin-rätt till de som behöver den.
