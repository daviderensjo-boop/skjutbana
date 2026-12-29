# Digital skjutbana inomhus

En projektor visar en måltavla på en duk. En webbkamera tittar på duken. När du
trycker av blinkar laserpistolens röda laser (650 nm) i ungefär 60 ms. Programmet
hittar blixten i kamerabilden, räknar om kamerans koordinater till målets
(kalibreringen) och ritar ut träffen med poäng.

Programmet är skrivet i Python och fungerar på Raspberry Pi 4/5 (med Raspberry Pi OS
och skrivbord) och på Windows.

## Filer

| Fil | Innehåll |
|---|---|
| `skjutbana.py` | Huvudprogrammet: fönster, knappar och reglage. **Det här startar du.** |
| `installningar.py` | Alla inställningar (kamera, startvärden för detektorn, målfönstret) |
| `kamera.py` | Läser kameran i en egen tråd så att ingen blixt missas |
| `detektor.py` | Hittar de korta röda blixtarna |
| `kalibrering.py` | Perspektivtransform från kamerabild till mål |
| `maltavla.py` | Ritar tavlan och räknar poäng |
| `malen.py` | De fasta målen: precisionstavla, fyra tavlor, figurmål, gisslan (och fallplåtarnas utseende) |
| `ovningar.py` | Övningar med moment och reaktionsspelet |
| `rorliga.py` | Rörliga mål: löpande tavla, tivoli, gatan |
| `meny.py` | Menyn på duken där du väljer mål genom att skjuta |
| `topplista.py` | Sparar de bästa resultaten och skyttarnas namn |
| `statistik.py` | Statistik per skytt och träffanalys |
| `vs.py` | VS: två skyttar mot varandra |
| `tavling.py` | Turnering och lagtävling |
| `realistiska.py` | Realistiska spel med magasin: Rensa huset, Dynamiskt skytte |
| `ljud.py` | Ljudeffekter |
| `utseende.py` | Färger, typsnitt och knappar i kontrollfönstret |
| `sjalvtest.py` | Testar allt utom kameran och fönstren |
| `ikon.png`, `ikon.ico` | Programmets ikon (fönster, aktivitetsfält och skrivbordsgenväg) |
| `kalibrering.json` | Skapas när du har kalibrerat |
| `topplista.json` | Topplistan. Skapas efter första spelet |
| `statistik.json` | Statistiken. Skapas efter första spelet |

## Installation

### Windows (för att testa med laptopens kamera)

Öppna PowerShell i mappen `skjutbana` och kör:

```
py -m pip install -r requirements.txt
```

### Raspberry Pi

Öppna en terminal på Pi:n och kör:

```
sudo apt update
sudo apt install python3-opencv python3-numpy python3-pil python3-pil.imagetk python3-tk v4l-utils
```

Kopiera sedan mappen `skjutbana` till Pi:n, till exempel till `/home/<ditt-användarnamn>/skjutbana`,
med ett USB-minne.

## Starta

| | |
|---|---|
| Windows | `py skjutbana.py` |
| Raspberry Pi | `python3 skjutbana.py` (i en terminal på Pi:ns skrivbord, eftersom programmet öppnar fönster) |

**Startikon i Windows:** genvägen *Skjutbana* på skrivbordet (med ikonen `ikon.ico`) startar
`Starta skjutbana.bat` med konsolfönstret minimerat. Saknas den: högerklicka på
`Starta skjutbana.bat` → *Skicka till* → *Skrivbord (skapa genväg)*, och byt sedan ikon under
genvägens *Egenskaper* → *Byt ikon* → välj `ikon.ico`.

**Startikon på Raspberry Pi:** skapa filen `~/Desktop/skjutbana.desktop` med innehållet nedan
(byt `pi` mot ditt användarnamn) och dubbelklicka på den. Första gången kan Pi:n fråga om du
litar på filen.

```
[Desktop Entry]
Type=Application
Name=Skjutbana
Exec=python3 /home/pi/skjutbana/skjutbana.py
Path=/home/pi/skjutbana
Icon=/home/pi/skjutbana/ikon.png
Terminal=false
```

Två fönster öppnas:

- **Skjutbana – mål**: måltavlan som projektorn ska visa.
- **Skjutbana – kontroll**: kamerabilden, resultatet, val av mål och knappar. Reglagen för detektorn öppnar du med *Justera detektorn …* under signalmätaren.

## Testa steg för steg

### 1. Självtest (ingen kamera behövs)

```
py sjalvtest.py          (Windows)
python3 sjalvtest.py     (Raspberry Pi)
```

Det ska sluta med `Allt fungerar!`. Då är installationen rätt.

### 2. Testskott med musen

Starta programmet och klicka någonstans på måltavlan. Varje klick räknas som ett skott:
du ser en markering, poängen och totalsumman. Tryck **Nollställ** (eller R) för att
börja om.

### 3. Laserpistolen och laptopens kamera

1. Tejpa upp ett A4-papper på en vägg 1–3 meter framför laptopen, så att det syns i
   kamerabilden.
2. Tryck **Kalibrera** och klicka på papperets fyra hörn i kamerabilden, i ordningen
   *övre vänstra, övre högra, nedre högra, nedre vänstra*. Nu motsvarar papperet hela
   målfönstret: mitten av papperet är mitten av tavlan.
3. Skjut på papperet. Träffen ska dyka upp på motsvarande ställe på måltavlan, och en
   gul ring visas i kamerabilden.
4. Om inget händer när du skjuter: titta på **Topp (3 s)** i kontrollfönstret direkt
   efter skottet. Sätt **Tröskel** till ungefär hälften av det värdet. Om det blir
   falska träffar höjer du tröskeln i stället. Med rutan **Visa detektorbild** ikryssad
   ser du vad detektorn ser: rött betyder "räknas som laser".

Träffar räknas bara inom den gröna ramen i kamerabilden (den kalibrerade ytan).

### 4. Med projektor och webbkamera

1. Koppla in projektorn som en extra skärm och USB-webbkameran. Ställ kameran nära
   projektorn så att den ser hela den projicerade bilden med så liten vinkel som möjligt.
2. Dra målfönstret till projektorskärmen och tryck **F11** (helskärm).
3. Tryck **Kalibrera**. Projektorn visar då en vit ram med hörnnummer. Klicka på ramens
   yttre hörn i kamerabilden, i ordningen 1–4.
4. Ställ in kamerans exponering (se nästa avsnitt), provskjut och justera tröskeln.

Om webbkameran inte hittas när laptopens egen kamera också finns: ändra `KAMERA_INDEX`
till `1` i `installningar.py`.

## Ställ in kameran (viktigt för säker detektering)

Med automatisk exponering blir projektorbilden ljus i kameran, och laserpricken kan
drunkna i det vita. Sänk exponeringen så att målet ser ganska mörkt ut i kamerabilden
medan laserpricken fortfarande lyser starkt. Stäng gärna av automatisk vitbalans.

- **Windows**: knappen **Kamerainställningar** öppnar kamerans egen dialog. Inbyggda
  laptopkameror har ofta få inställningar, men det räcker för att testa.
- **Raspberry Pi**: kör kommandona i en terminal medan programmet är igång, så ser du
  resultatet direkt i kamerabilden:

  ```
  v4l2-ctl -d /dev/video0 --list-ctrls
  v4l2-ctl -d /dev/video0 -c auto_exposure=1 -c exposure_time_absolute=100
  ```

  Det första kommandot visar vad kameran kan ställa in. `auto_exposure=1` betyder manuell
  exponering, och `exposure_time_absolute` räknas i enheter om 0,1 ms. Prova värden
  mellan 20 och 300. Vissa äldre kameror använder namnen `exposure_auto` och
  `exposure_absolute` i stället. Inställningen nollställs när kameran kopplas ur.

## Reglage och inställningar

| Reglage | Vad det gör |
|---|---|
| Tröskel | Hur mycket rödare än bakgrunden en pixel måste bli. Lägre = känsligare. |
| Minsta ljusstyrka | Pixelns röda kanal måste vara minst så här ljus. Filtrerar bort svaga röda saker. |
| Spärrtid | Efter ett skott räknas inga nya skott under så här lång tid. Skyddar mot dubbelräkning. |

Reglagens värden sparas inte. När du har hittat bra värden skriver du in dem i
`installningar.py` (`TROSKEL`, `MINSTA_LJUS`, `SPARRTID_MS`). Där finns också
kameraupplösning, kameranummer med mera.

## Tangenter

| Tangent | Funktion |
|---|---|
| R | Nollställ (avbryter en övning och visar START igen) |
| M | Byt till nästa mål |
| T | Visa / dölj topplistan |
| V | VS, turnering och lag |
| − / + | Mindre / större mål (10 % per tryck) |
| K | Kalibrera (tryck igen för att avbryta) |
| F11 | Helskärm för målfönstret av/på |
| Esc | Avbryt kalibreringen / lämna helskärm |

## Mål, övningar och spel

Välj mål genom att skjuta: skjut på **MENY** nere till vänster på duken och sedan på det mål
du vill ha. **TILLBAKA** stänger menyn utan att nollställa. MENY-knappen är dold medan en
övning pågår. Det går också att välja med knapparna i kontrollfönstret eller med M.

**Fasta mål**: Precisionstavla, Fyra tavlor, Figurmål och Gisslan: en brottsling (grå) bakom en gisslan (blå). Brottslingen ger 5/3/1 som figurmålet,
och en träff på gisslan ger −10.

**Övningar med moment** börjar med en START-tavla. Skjut på den (eller klicka med musen)
så startar övningen, och du behöver inte gå till datorn. När övningen är klar visas
resultatet och en liten START-tavla nere till höger för en ny omgång.

| Övning | Så går den till |
|---|---|
| Fallplåtar | Fem plåtar. Efter nedräkningen piper det och klockan startar. Den stannar när sista plåten faller. Bästa tiden visas så länge programmet är igång. |
| Duell | Tavlan vänds fram i 3 s och bort i 7 s, fem gånger. Ett skott per gång. |
| Snabbserier | Tre moment med 5 skott på 20, 10 och 6 sekunder. Det piper när ett moment börjar. |
| Fältstationer | Tre stationer med 2–4 figurer. Du ser figurerna i 5 s, sedan piper det och du har 8–10 s på dig. |
| Gisslansituation | 12 scener dyker upp på olika ställen i 3,0 → 1,8 s: brottsling bakom gisslan, ibland bara en civil. Träff på brottslingen = 5/3/1 + upp till 5 i fartbonus. Gisslan eller civil = −10. |
| Reaktionsspel | 20 tavlor dyker upp en i taget på slumpade ställen, allt kortare tid (1,6 → 0,9 s). Snabbare träff = fler poäng, max 10. |

**Rörliga mål** startar också med START-tavlan:

| Mål | Så går det till |
|---|---|
| Löpande tavla | En ringtavla springer över skärmen tio gånger, växelvis från vänster och höger (5 långsamma på 4 s, 5 snabba på 2,5 s). Ett skott per passage. Mellan passagerna visas träffen på en stillastående tavla. |
| Tivoli | Ankor på tre rader i olika fart, 40 sekunder. En träffad anka kommer tillbaka nästa varv. |
| Gatan | Brottslingar (grå, med pistol) och civila (blå) går förbi bakom två pelare, ibland två på en gång. Skott i pelarna fastnar. |

**Realistiska spel** har dessutom ett magasin med 6 skott. När det är tomt visas **BYT MAGASIN**:
byt magasin i pistolen för hand. Efter 2 sekunder är det klart, vilket hörs på ljudet. Skott före
det räknas inte. Vill du byta i förtid skjuter du på **LADDA OM** nere till vänster. Antalet skott
och tiden ändrar du med `MAGASIN_SKOTT` och `OMLADDNING_S` i `installningar.py`.

| Spel | Så går det till |
|---|---|
| Rensa huset | Fem rum. Personer dyker upp i dörrar, i fönster och bakom möbler. Skjut bara den som har pistol, inte den som har händerna uppe eller håller i en mobil. Målstorlek över 100 % påverkar inte det här spelet. |
| Dynamiskt skytte | Tre banor med papptavlor (två träffar var), stålmål och blå tavlor som inte ska träffas. Väntan före pipet är slumpad. Fullt magasin inför varje bana, men det räcker inte till alla mål. |

Projektorn och kameran ligger någon tiondel efter. Ett skott på ett rörligt mål räknas därför
mot var målet syntes `FORDROJNING_MS` (100 ms) tidigare. Hamnar träffarna genomgående bakom
målet: öka värdet i `installningar.py`. Hamnar de framför: minska.

### Poäng

Håll musen över en målknapp i kontrollfönstret så visas reglerna. På projektorn står de på
START-skärmen.

| Mål | Poäng |
|---|---|
| Precisionstavla, Fyra tavlor, Duell, Snabbserier, Löpande tavla | Ringarna 1–10 (mitten 10). Duell: ett skott per vändning. Snabbserier: fem per moment. Löpande: ett per passage. Fler skott ger 0. |
| Figurmål, Fältstationer | Zonerna 5 / 3 / 1 |
| Fallplåtar | 1 per fälld plåt, och tiden från pipet tills alla ligger |
| Gisslan, Gatan | Brottslingen 5 / 3 / 1, gisslan eller civil −10, pelare 0 |
| Gisslansituation | Brottslingen 5 / 3 / 1 + fartbonus 0–5. Gisslan eller civil −10. |
| Reaktionsspel | 1–10 efter hur snabbt du träffar |
| Tivoli | Stor anka 1, mellanstor 2, liten 3 |
| Rensa huset | Huvud och hjärta 5, bål 3, arm och ben 1, plus fartbonus 0–5. Civil −10 |
| Dynamiskt skytte | A 5, C 3, D 1, stål 5, blå −10, saknad träff −10. Resultat: poäng per sekund |

### Topplista

När en övning eller ett rörligt mål är klart sparas resultatet automatiskt, de tio bästa per
spel. Mest poäng vinner, utom i Fallplåtar där kortast tid vinner. Skjut på **TOPPLISTA** till
höger på duken (eller tryck T) för att se listan. Fasta mål har inget slut och därför ingen lista.

Välj vem som skjuter med **MENY → Skytt**. Ett nytt namn skjuter du in bokstav för bokstav, eller
skriver i fältet *Skytt* i kontrollfönstret. Glömde du välja? Välj skytt innan du startar nästa
omgång, så får det senaste resultatet rätt namn. Resultat med annan målstorlek än 100 % är märkta.

### Träffanalys, repris och statistik

Skjut på **ANALYS** till vänster på duken när du har skjutit klart (på fasta mål när som helst).

- **Träffanalysen** lägger alla skott på samma tavla och visar medelträff, spridning och tider.
  Efter minst fem skott säger den om du drar åt något håll, t.ex. *Du skjuter lågt till vänster*.
  Det sägs bara när det är tydligare än vad slumpen ger. Analysen fungerar på ringtavlor och
  figurmål. För övriga spel visas var på duken skotten hamnade.
- **Repris** visar skotten ett i taget i samma takt som du sköt, med tiden mellan dem.
- **Statistik** visar utvecklingen per skytt och spel: bästa, snitt, träffprocent, tid till första
  skottet och en kurva över de 20 senaste omgångarna. Den nås också via **MENY → Skytt**. Fasta mål
  har inget slut och sparas därför inte.

### VS: två skyttar mot varandra

Skjut på **MENY → VS och tävling → VS**, välj två skyttar och sedan ett spel. Skyttarna kör samma spel i tur
och ordning, så det räcker med en pistol. Skjut på **NÄSTA** när den första är klar och på
**RESULTAT** när båda är klara. Båda får exakt samma omgång, även i spel med slump.

Efter matchen kan ni skjuta på **Returmatch** (den andra börjar, ny slump), **Byt spel** eller
**Avsluta**. Ställningen räknas tills ni avslutar. R kör om omgången för den som skjuter.
Resultaten hamnar också på topplistan. Målstorleken går inte att ändra under en tävling.

### Turnering och lag

Välj **MENY → VS och tävling**. En pistol räcker, den går runt mellan skyttarna.

- **Turnering**, 3–8 skyttar: skjut på namnen (ett skott till tar bort) och sedan på **Klar**. Alla
  kör först samma grundomgång. De fyra bästa går till semifinal (1 mot 4 och 2 mot 3) och vinnarna
  till final. Med tre skyttar går de två bästa direkt till final. Tabellen visas efter varje match.
  Blir en match i slutspelet lika vinner den som var bäst i grundomgången.
- **Lag**, 2 mot 2 upp till 4 mot 4: varannan skytt du väljer hamnar i lag 1 och varannan i lag 2.
  Lagen skjuter växelvis och resultaten läggs ihop. I Fallplåtar läggs tiderna ihop och lägst
  vinner. Fälls inte alla plåtar räknas 60 sekunder.

### Målstorlek

Med − och + (knapparna i kontrollfönstret eller tangenterna) blir alla mål mindre eller
större, från 30 till 150 %. I ett kort rum gör mindre mål att det känns som att skjuta på
längre håll. I spelen blir målen mindre men sprids fortfarande över hela skärmen. Storleken
sparas i `sparat.json` och används nästa gång. Byte av storlek nollställer.

Skott under pauser och nedräkningar räknas inte. Skott utöver det tillåtna antalet i ett
moment ger 0. Tider, antal skott och antal tavlor ändrar du överst i varje klass i
`ovningar.py`. Pipet stänger du av med `LJUDSIGNAL = False` i `installningar.py`, och skottljuden med `LJUDEFFEKTER = False`.

## Så fungerar detekteringen

1. Varje kamerabild görs om till en "rödhetsbild": röd kanal minus medelvärdet av
   grön och blå. Vitt och grått ger nästan ingen rödhet. Därför ritar programmet
   aldrig något rött, orange eller gult på målet. Duken är mörk, eftersom en ljus yta blir
   överexponerad i kameran och då döljer laserpricken.
2. En bakgrundsbild uppdateras långsamt hela tiden. Laserblixten syns som en
   plötslig ökning av rödheten jämfört med den.
3. Pixlar som är tillräckligt mycket rödare (tröskeln) och tillräckligt ljusa räknas
   som laser. Mitten av den största fläcken blir träffpunkten.
4. Blixten syns i 2–3 kamerabilder. Ett nytt skott räknas först när blixten har
   slocknat och spärrtiden har gått.
5. När en övning byter bild (en tavla dyker upp eller försvinner) räknas inga skott
   under en kvarts sekund (`VILA_VID_BILDBYTE_MS`), så att bildbytet inte tas för en blixt.
6. Om en stor del av bilden plötsligt blir röd (en lampa tänds, någon går förbi i röd
   tröja) räknas det inte som skott. Bakgrunden lärs in på nytt.

## Felsökning

| Problem | Prova |
|---|---|
| "Hittade ingen kamera" | Stäng andra program som använder kameran (Teams, Zoom, Kamera-appen). Ändra `KAMERA_INDEX`. |
| Inga träffar | Titta på Topp-värdet när du skjuter och sänk tröskeln. Sänk kamerans exponering. Kontrollera att du träffar inom den gröna ramen. |
| Falska träffar | Höj tröskeln eller minsta ljusstyrka. Ta bort röda lampor och föremål ur kamerabilden. DLP-projektorer kan ge färgflimmer i kameran: höj då tröskeln. |
| Skott missas på vissa ytor | Ytan är för ljus i kameran, så att den röda pricken inte syns mot den. Sänk kamerans exponering och stäng av automatisk exponering. Hjälper inte det: gör färgerna `BAKGRUND` och `MALFARG` i `malen.py` mörkare. |
| Ett skott räknas två gånger | Öka spärrtiden. |
| Träffen hamnar fel | Kalibrera om, med målfönstret i helskärm. Kameran får inte flyttas efter kalibreringen. |
| Låg bildfrekvens på Pi:n (under 25 bilder/s) | Öka `FORHANDSVISNING_MS` till 100 i `installningar.py` och stäng andra program. |
| Helskärm hamnar på fel skärm | Dra målfönstret till projektorskärmen först och tryck sedan F11. |

Raspberry Pi:s egen kameramodul (med bandkabel) stöds inte i den här versionen. Använd
en USB-webbkamera.
