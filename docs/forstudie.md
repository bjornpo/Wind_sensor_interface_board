# Forstudie: smart grensesnittkort for RM Young 05103 Wind Monitor

Utkast 0.1 · 2026-12-01 · grunnlag før skjemaarbeidet starter

Kortet skal erstatte junction box-kortet 05178A i RM Young 05103. Det skal:

- måle vindhastighet og vindretning etter WMO-No. 8,
- levere ferdig prosesserte verdier over RS-485 (Modbus RTU) og SDI-12,
- drives fra en MLCC-bank som lades i de få sekundene loggeren spør.

Dokumentet samler forslag til komponenter, beregninger, virkemåte og risiko.
Alle beregninger ligger som skript i [`calc/`](../calc), se vedlegg A.

## Sammendrag

| Tema | Konklusjon |
|---|---|
| **Vindhastighet** | Frittløpende pulsteller (LPTIM) teller komparatorpulser i Stop 2 og leses hvert 0,25 s. Det er nøyaktig metoden i WMO §5.8.3. Simulert feil i 3-s kast er ±0,014 m/s RMS, og 10-min middel blir eksakt. 1 Hz gir systematisk for lave kast. Periodemåling trengs ikke. |
| **Front-end** | Nanopower-komparator TLV3691 (75 nA, 17 mV innebygd hysterese), med spolen forspent til midtspenning, differensiell klemming og RC-filter. Spolen kan gi ≈16 V p-p ved 100 m/s (8 V p-p på etiketten gjelder 500 Hz). |
| **Vindretning** | Pulset eksitasjon (≈60 µs), ratiometrisk måling på to ADC-kanaler og forlading som håndterer dødsonen. 1 Hz (WMO-praksis), 4 Hz kan velges. |
| **Grensesnitt** | RS-485/Modbus (THVD2410V, ±70 V, VIO 1,8 V) og SDI-12 (krets etter vedlegg A i spesifikasjonen) er aktive samtidig. Ingen brukervalg. Kommunikasjonsdelen er spenningsløs mellom avspørringer. |
| **Strømforbruk** | **≈1,2 µA ved 25 °C**, godt under målet på 10 µA. **Ved 80 °C: ≈8 µA typ og ≈20 µA maks**, nesten bare lekkasje i MCU-en (STM32U073 Stop 2: 0,8 µA ved 25 °C, 9,7 µA ved 85 °C). Varm ende dimensjonerer banken. |
| **Energilager** | TPS62840-buck (60 nA Iq) fra en MLCC-bank ladet til ≈5,5 V. **Bruk 16 V-deler (eventuelt 10 V) i 1206/1210, ikke 6,3 V.** 6,3 V-deler har lite kapasitans igjen ved 5,5 V og høy lekkasje. Forslag: 60 × 47 µF/16 V 1210 gir ≈140 min ved 25 °C og ≈16 min ved 80 °C typ. Med STM32L0 trengs ≈2,5× færre for samme varmekrav. |
| **MCU** | STM32 som ønsket. STM32U073 har best periferi, men STM32L07x har etter databladet ≈3× lavere Stop-strøm ved 80 °C. Valget avgjøres med en enkel varmetest av to Nucleo-kort før skjemaet låses. |
| **Største ukjente** | (1) Lekkasje i MLCC ved 80 °C. Databladene garanterer bare 50 Ω·F. (2) Reell MCU-strøm ved 60–80 °C. (3) Hvor lang drifttid som kreves ved høy temperatur. |
| **Mekanikk** | Samme omriss, hullbilde og loddepunkter. Eksisterende kabel (5 ledere + skjerm) kan gjenbrukes til VIN, GND, A, B, SDI-12 og EARTH. |

---

## 1. Utgangspunkt

### 1.1 Sensoren

Tallene er hentet fra manualen 05103-90(N) og typeskiltet.

| Parameter | Verdi |
|---|---|
| Hastighetsgiver | Stasjonær spole og 6-polet magnet på propellakselen. Gir 3 sinusperioder per omdreining |
| Kalibrering | 0,0980 m/s per Hz (0,00490 m/s per rpm). Standard nøyaktighet ±0,3 m/s |
| Spole | Ca. 2 kΩ DC-motstand |
| Amplitude | 80 mV p-p ved 100 rpm (5,1 Hz ≈ 0,49 m/s) og 8,0 V p-p ved 10 000 rpm (500 Hz ≈ 49 m/s) |
| Måleområde | 0–100 m/s, som tilsvarer 0–1020 Hz |
| Terskel og respons | 1,0 m/s. Distansekonstant 2,7 m |
| Retningsgiver | Potmeter i ledende plast, 10 kΩ ±20 %, linearitet 0,25 %. 355° elektrisk område med 5° dødsone. Maks 15 V eksitasjon |
| Fane | Terskel 1,1 m/s. Dempingsforhold 0,3. Dempet egenbølgelengde 7,4 m |
| Driftstemperatur | −50 … +50 °C for selve sensoren |

> **Korreksjon av kravgrunnlaget:** 8 V p-p gjelder ved 10 000 rpm, altså 500 Hz og
> ≈49 m/s. Det gjelder ikke ved 1000 Hz. Amplituden følger turtallet tilnærmet lineært.
> Ved 100 m/s (≈1020 Hz) kan tomgangsamplituden derfor bli ≈16 V p-p (±8 V).
> Inngangen må tåle dette kontinuerlig, med margin. I dette dokumentet dimensjoneres
> den for ±15 V. Signalet bør måles med anemometerdrift på høye turtall før endelig valg,
> se kapittel 13.

Signalnivå og frekvens over måleområdet (`calc/freq_resolution.py`):

| m/s | Hz | V p-p (lineært) |
|---:|---:|---:|
| 0,5 | 5,1 | 0,08 |
| 1,0 | 10,2 | 0,16 |
| 5 | 51 | 0,82 |
| 20 | 204 | 3,3 |
| 49 | 500 | 8,0 |
| 100 | 1020 | 16,3 |

### 1.2 Originalkortet (05178A rev E) og mekanikk

Kortet er rent passivt, se koblingsskjemaet i manualen side 5:

- R1 1 kΩ står i serie med wiperen. Den kan kortsluttes med J3.
- R2 1 MΩ går fra wiper til REF via J2, som normalt er åpen.
- D1 og D2 er TransZorb-dioder fra EXC og SIG til REF.
- J1 knytter WS REF og WD REF sammen.
- Manualen påpeker at wiperen «flyter» i dødsonen. Young-elektronikk klemmer da
  signalet til eksitasjonsnivå.

De interne ledningene loddes til en rad punkter øverst på kortet:
GND, WS-BLK, WD-BLK, GRN, WHT og RED.

- GND er ledningen fra potmeterets antistatiske «drain pad». Den går til EARTH GND og
  skal **ikke** kobles til signaljord.
- Spoleledningene er 22 AWG. Potmeterledningene er 28 AWG.

Mål fra `background/PCB dimensions.txt`:

- Kortet er 51 × 77 mm.
- Det har 3 × M3-hull. De to øverste har senteravstand 44 mm.
- Det tredje hullet sitter midt nede.
- Originalskruene er 4-40 × 5/16″.

Eksisterende kabel har 5 ledere pluss skjerm (RED, WHT, GRN, BLK, BRN og SHIELD). Det nye
kortet trenger nøyaktig dette: VIN, GND, RS-485 A, RS-485 B, SDI-12 DATA og skjerm/EARTH.
**Eksisterende kabel kan dermed gjenbrukes.** For RS-485 er et tvunnet par å foretrekke,
men på 9600–19 200 baud og noen titalls meter går det også uten.

> Disse målene mangler fortsatt før layout:
>
> - nøyaktig posisjon av nedre hull,
> - avstand fra topphull til kortkant,
> - hulldiameter,
> - tillatt komponenthøyde på begge sider (dybden i boksen og lokket),
> - posisjonen til loddepunktene for de interne ledningene,
> - plassering av ribber og boss i boksen,
> - avstand til kabelnippelen.

### 1.3 Krav vi designer mot

| Krav | Verdi | Kommentar |
|---|---|---|
| Temperatur, elektronikk | −40 … +80 °C | Varm ende styrer energibudsjettet, se kapittel 7 og 9 |
| Ekstern forsyning | 9–16 V i ≈3 s hvert 10. minutt | Kun når loggeren spør |
| Drift uten strøm | ≥15 min (krav). Anbefaler ≥30 min | 30 min tåler én tapt avspørring |
| Middelstrøm ved sampling | ≤10 µA (krav). Mål < 3 µA | Lavere strøm gir mindre bank |
| Grensesnitt | RS-485/Modbus RTU og SDI-12 | Begge lytter samtidig. Ingen brukervalg |
| Målestandard | WMO-No. 8, kapittel 5 (overflatevind) | Se kapittel 2 |
| Vern | ESD, EMC og feilkobling på alle eksterne linjer | Se kapittel 10 |

---

## 2. Hva WMO-No. 8 krever

Kildene er WMO-No. 8, bind I, kapittel 5 «Measurement of surface wind», kapittel 1 vedlegg
1.A og bind V (2023). Kapittel 5 er lest i 2018-utgaven. Etter det vi fant, er kapittel 5
ikke endret i 2023/2024-oppdateringene, men dette bør bekreftes mot endelig utgave.

| Tema | WMO | Konsekvens for kortet |
|---|---|---|
| Middelverdier | 10 min for synop (§5.1.2). 2 og/eller 10 min (vedlegg 1.A). Bind V: «representative of the previous 2 or 10 min» | Begge beregnes, over de siste 2 og 10 min før avspørringen |
| Sampling, hastighet | §5.8.2: «sample the filtered wind signal every 0.25 s (frequency 4 Hz)». §5.8.3 (CIMO-anbefaling): pulser telles hvert 0,25 s | **4 Hz er riktig svar.** Frittløpende teller med avlesning hvert 0,25 s er nøyaktig det WMO beskriver |
| Kast | §5.8.3: «The extreme has to be determined from 3 s averages, namely, by averaging over the last 12 samples. This averaging has to be done every 0.25 s.» Vedlegg 1.A: «Highest 3 s average should be recorded». Oppløsning 0,1 m/s | 3-s glidende snitt evaluert hvert 0,25 s, maks over perioden |
| Sampling, retning | §5.8.3: vanen samples hvert 1 s (7-bit giver er nok). ±360°-korreksjon ved sprang > 180° | 1 Hz er WMO-praksis. 4 Hz er valgfritt |
| Standardavvik | Ønskes for både hastighet og retning (§5.1.3, §5.8.2) | σ for hastighet og retning. Yamartino står ikke i WMO-teksten, men er etablert praksis |
| Retningsmiddel | Vedlegg 1.A: «Averages computed over Cartesian components». §5.8.1: forskjellene er «very small» | Kartesisk middel (enhetsvektor). Vektormiddel kan leveres i tillegg |
| Usikkerhet | Hastighet 0,5 m/s under 5 m/s og 10 % over. Retning 5°. Kast 10 %. Distansekonstant 2–5 m (05103: 2,7 m ✓) | Elektronikken bidrar med langt mindre enn dette, se kapittel 4 og 5 |
| Oppløsning | Hastighet 0,5 m/s, retning 1°, kast 0,1 m/s | Vi leverer 0,01 m/s og 0,1° (formatet), med reell oppløsning som over |
| Stille | §5.1.2: «Calm» når middelvinden er under 1 kt. Retningen kodes da 00 | Terskelen er konfigurerbar. Propellens egen terskel er 1,0 m/s |
| Variabel vind | §5.1.1: variasjon på 60–180° med fart under 1,5 m/s, eller variasjon over 180° | Rapporteres som min/maks-retning eller flagg (valgfritt) |
| Diskontinuitet | Luftfartsregel (ICAO/METAR), ikke i kapittel 5 | Valgfritt firmwareflagg. Ikke del av første versjon |

> Merk: WMO bind V §2.4.2 sier at kastsampler bør tas minst 4 ganger så ofte som sampler for
> middelverdier. Med telling dekkes dette automatisk, fordi alle middelverdier bygger på de
> samme pulstallene.

---

## 3. Systemarkitektur

![Blokkskjema](img/blokkskjema.png)

Kortet deles i fire spenningsdomener:

1. **VIN, 9–16 V.** Kun til stede når loggeren spør. Domenet har inngangsvern og to
   lineære regulatorer:
   - 5,0 V for kommunikasjonsdelen (V_COMM),
   - en strømbegrenset lader for banken.
2. **V_COMM, 5 V.** Forsyner RS-485-transceiver, SDI-12-driver og B-siden av
   nivåskifterne. Domenet er helt spenningsløst mellom avspørringene og kan derfor ikke
   lekke fra banken.
3. **V_BANK, ≈2–5,5 V.** MLCC-banken. Den lades via en diode med lav lekkasje, som hindrer
   at banken lades ut bakover når VIN forsvinner.
4. **1,8 V, alltid på.** Leveres av en nanopower-buck fra banken. Domenet forsyner MCU,
   komparator, bias og pulset potmetereksitasjon. Alt i dette domenet teller i
   µA-budsjettet.

Driftsmoduser:

| Modus | Hva skjer |
|---|---|
| **Sampling** (normal, uten VIN) | MCU står i Stop 2. Komparatoren og en LPTIM teller propellpulser uten CPU. RTC/LPTIM vekker MCU-en hvert 0,25 s. Den leser telleren og lagrer ett byte i ringbufferen. Hvert sekund måles i tillegg potmeteret (pulset eksitasjon og ADC). Hvert minutt måles bankspenningen. |
| **Avspørring** (VIN til stede) | V_COMM kommer opp, og VIN-deteksjon gir EXTI-avbrudd. MCU-en går til 16 MHz og regner ut WMO-statistikk over ringbufferen (godt under 50 ms). Begge UART-ene lytter. Laderen fyller banken parallelt. Laderen leverer langt mer strøm enn MCU-en bruker. |
| **Kaldstart** (tom bank) | Banken lades først til ≈2 V, slik at bucken og MCU-en starter (≈0,1–0,3 s). Full bank er nådd etter 0,4–0,7 s. MCU-en svarer på kommandoer, men rapporterer «ingen gyldige data» til bufferen har nok data. |
| **For lang pause** | Når banken faller under ≈2 V, slutter bucken å regulere og MCU-en går i BOR-reset. Data går tapt. Neste avspørring blir en kaldstart. Før dette markerer firmware data som «lav bank» ut fra den målte bankspenningen. |

---

## 4. Vindhastighet: frekvensmåling

### 4.1 Metodevalg: frittløpende pulstelling med avlesning hver 0,25 s

Signalet fra spolen gjøres om til pulser i en komparator med hysterese. Pulsene telles av
en **LPTIM med ekstern klokke**, som teller i Stop 2 uten at CPU-en er våken. MCU-en vekkes
hvert 0,25 s og leser telleren. Telleren stoppes eller nullstilles aldri, så det blir ingen
dødtid.

Hvorfor telling er riktig valg her:

- **Integrerende og uten aliasing.** Antall pulser mellom to avlesninger er det eksakte
  integralet av hastigheten i intervallet.
  - Et 3-s glidende snitt blir N(t) − N(t−3 s). Kvantiseringen er ±1 puls uansett
    hvor mange avlesninger intervallet spenner over.
  - 10-min middel blir eksakt (±0,0002 m/s).
- **Ufølsom for usymmetri.** De tre periodene innen én omdreining er sjelden helt like
  (magnet- og spolegeometri), og komparatoren gir ikke nøyaktig 50 % pulsbredde. Hele
  perioder telles likt uansett.
- **Energi uavhengig av vindhastighet.** CPU-en vekkes 4 ganger i sekundet uansett.
  Periodemåling med input capture krever derimot en vekking eller DMA-overføring per
  puls, opptil 1000 per sekund.
- **Enkel firmware og lite RAM.** Ett byte per 0,25 s holder, for 255 pulser per 0,25 s
  tilsvarer 100 m/s.

Kvantisering (±1 puls) per midlingsintervall:

| Intervall | ±m/s | Bruk |
|---|---:|---|
| 0,25 s | 0,39 | Enkelt 4 Hz-sample (grovt, men brukes aldri alene) |
| 1 s | 0,098 | «Momentanverdi» |
| 3 s | 0,033 | WMO-kast |
| 2 min | 0,0008 | 2-min middel |
| 10 min | 0,0002 | 10-min middel |

**Alternativ: resiprok telling.** I tillegg til antall pulser lagres tidsstempelet til
siste flanke (LSE-tick, 30,5 µs) ved hver avlesning. Det gir svært fin oppløsning også på
0,25-s-verdier, men trenger input capture i Stop 2. Gevinsten for WMO-størrelsene er
neglisjerbar, så metoden er ikke anbefalt som utgangspunkt.

### 4.2 1 Hz eller 4 Hz? Simulering

`calc/wind_sampling_sim.py` simulerer:

- turbulent vind etter et Kaimal-/EN 1991-1-4-spektrum,
- propellresponsen med distansekonstant 2,7 m,
- pulstoget.

Hver metode sammenlignes med det eksakte WMO-kastet (maks av 3-s glidende snitt,
evaluert hvert 0,25 s). Modellen gjør to antakelser:

- ±2 % ulik periodelengde innen én omdreining (illustrativt),
- tidsstempler med oppløsning lik en LSE-tick (30,5 µs) for periodemetodene.

Kjøringen bruker 150 timinger à 10 min per vindhastighet.

Feil i 3-s kast, oppgitt som bias / RMS i m/s:

| Middelvind | Kastfaktor | Telling 4 Hz | Telling 1 Hz | Periode 4 Hz | Periode 1 Hz |
|---:|---:|---:|---:|---:|---:|
| 2 m/s (TI 25 %) | 1,58 | +0,007 / 0,014 | −0,003 / 0,014 | +0,004 / 0,013 | +0,009 / 0,030 |
| 5 m/s (TI 20 %) | 1,48 | +0,002 / 0,014 | −0,018 / 0,029 | +0,016 / 0,036 | +0,033 / 0,083 |
| 10 m/s (TI 18 %) | 1,44 | +0,002 / 0,014 | −0,038 / 0,060 | +0,017 / 0,071 | +0,056 / 0,207 |
| 20 m/s (TI 15 %) | 1,35 | +0,001 / 0,013 | −0,092 / 0,136 | +0,048 / 0,140 | +0,210 / 0,465 |

Konklusjon:

- **Telling med 4 Hz avlesning er best.** Feilen er ±0,014 m/s RMS uten bias, og den er
  uavhengig av vindstyrke og usymmetri.
- **1 Hz gir systematisk for lave kast.** Det glidende snittet evalueres bare hvert sekund,
  og toppen faller ofte mellom evalueringene. Feilen er liten, rundt −0,3 %, men systematisk.
- **4 Hz koster lite.** Ekstra kostnad i forhold til 1 Hz er ≈0,1 µA.
- **Periodemåling blir dårligere ved høye hastigheter og med usymmetri.**
- **10-min middel er eksakt med telling.**

**Anbefaling:**

- Hastighet: avlesning hvert 0,25 s (4 Hz), som WMO anbefaler.
- Retning: 1 Hz som standard, som er WMO-praksis (§5.8.3). 4 Hz kan velges i
  konfigurasjonen, og koster ≈0,4 µA ekstra.

![Simulert eksempel](img/pulstelling_eksempel.png)

### 4.3 Analog front-end (forslag)

```text
  RED  (spole) ──[R1 470k]──┬────────┬─────────────► IN+ ┐
                            │        │                    │ TLV3691 @1,8 V
                         C1 1n C0G   D1/D2 antiparallelle │ 75 nA, 17 mV hysterese ──► LPTIM1_IN1
                            │        │ (lavlekkasje)      │ push-pull
  WS-BLK (spole) ─[R2 470k]─┴────────┴──┬──────────► IN− ┘
                                        │
  V_BIAS ≈ 0,9 V ───────────────────────┘   (2 × 22 MΩ fra 1,8 V + 100 nF, ≈41 nA)
  ESD/TVS (≥12 V standoff, lav lekkasje) fra RED og WS-BLK til GND ved loddepunktene.
```

**Bias.** Spolen «henger» på V_BIAS, så begge inngangene ligger midt i forsyningen.
Komparatoren ser bare spolespenningen, uten koblingskondensator. Spolens 2 kΩ gjør at
inngangene får nøyaktig samme DC-nivå.

**Klemming i løkke.** De antiparallelle diodene begrenser differansen til ca. ±0,4 V.
Klemmestrømmen går i løkken spole → R1 → diode → R2. Den går ikke inn i 1,8 V-skinnen, og
det er viktig: en buck i PFM kan ikke synke strøm, så en klemme mot VDD ville løftet
skinnen ved høy vind. Ved ±8 V er strømmen bare ≈8 µA.

**Filter.** R1 + R2 og C1 gir f_c ≈ 170 Hz. Det demper EMI kraftig og flater samtidig ut
amplitudestigningen med frekvensen:

| Frekvens | Signal etter filter |
|---|---|
| 5 Hz | 80 mV p-p |
| 50 Hz | 0,75 V p-p |
| over 170 Hz | ≈2,5 V p-p, klemt |

**Margin.** Laveste signal (80 mV p-p ved 5 Hz) møter en hysterese på 17 mV. Offset er
±3 mV typisk og ±15 mV maks. Komparatoren teller fortsatt ved 0,5 m/s, og propellterskelen
er 1,0 m/s.

**Forsinkelse.** TLV3691 har 24–45 µs propagasjonstid, som er uproblematisk ved 1 kHz.
Inngangsstrømmen er ≤100 pA ved 25 °C, så den gir neglisjerbar feil over 470 kΩ.

**Footprint for ekstra hysterese.** Legg inn plass for en motstand fra OUT til IN+
(DNP som standard), i tilfelle støy fra installasjonen krever mer hysterese.

**LPTIM-konfigurasjon.** To varianter bør testes på prototypen:

- **CKSEL=1, asynkron ekstern klokke.** LPTIM1 teller stigende flanker uten intern klokke.
  Glitchfilter er da ikke tilgjengelig.
- **CKSEL=0, COUNTMODE=1, LSE som kjerneklokke.** Gir digitalt glitchfilter på 2–8 LSE-tick
  (61–244 µs). Det er trygt under halvperioden ved 1 kHz (500 µs), og koster minimalt fordi
  LSE går uansett.

Felles for begge:

- Telleren leses to ganger til verdiene er like (RM0503 §27.4.14).
- De første 5 flankene etter at LPTIM aktiveres går tapt. Det spiller ingen rolle, fordi
  telleren aldri stoppes.
- Errata ES0602 §2.6.1 gjelder bare hvis LPTIM slås av og på.

**Feildeteksjon.** Stille vær og brudd i spolen ser like ut, altså ingen pulser. Ved
avspørring kan en test sende en liten strøm gjennom R1/spolen fra en GPIO og måle med ADC.
Brudd gir da full spenning. Testen er valgfri, men nyttig for service.

### 4.4 Komparator: ekstern eller intern?

| Alternativ | Strøm | Hysterese | Offset (maks) | Merknad |
|---|---|---|---|---|
| **TLV3691** (anbefalt) | 75 nA typ, 150 nA maks (25 °C), 200 nA maks (−40…125 °C) | 17 mV innebygd | ±15 mV | 0,9–6,5 V. Inngangsområdet går 0,1 V utenfor skinnene. SC70-5 |
| STM32U0 COMP1, ULP-modus | 400 nA typ / 600 nA maks | 8/15/27 mV valgbar | ±20 mV | Internt rutet til LPTIM1 IN1, sparer en komponent. Koster +0,33 µA |
| TS881 | 210–300 nA typ | ≈2,4 mV | | For lite hysterese |
| TLV7031 | 335 nA typ | 7 mV | | |

Velg TLV3691, og legg inn 0 Ω-alternativ slik at signalet kan rutes til COMP1-inngangene
(PA1/PC5 og PA0/PC4) som reserve.

---

## 5. Vindretning: potmeter

### 5.1 Måleprinsipp: pulset, ratiometrisk og to-kanals

- **Pulset eksitasjon.** 10 kΩ ved 1,8 V trekker 150–225 µA, langt over hele budsjettet.
  Eksitasjonen slås derfor på med en GPIO bare i ≈60 µs per måling. Det koster ≈13 nC per
  måling, eller ≈0,013 µA ved 1 Hz.
- **Ratiometrisk med to kanaler.** ADC-en måler både wiperen (GRN) og selve
  eksitasjonsnoden (WHT). Vinkelen er θ = 355° · V_SIG / V_EXC.
  - Spenningsfallet i GPIO-utgangen (≈5–10 mV ved 200 µA, temperaturavhengig) og
    variasjon i VDD faller ut.
  - Med én kanal mot VDD ville GPIO-fallet alene gi opptil ≈1–2° feil.
- **Kildeimpedans og tidskonstant.**
  - Wiperen har opptil ≈3 kΩ (R_pot/4). Den 1 kΩ seriemotstanden ligger på originalkortet
    som R1 og følger altså ikke med sensoren. Vi legger inn vår egen. I sum gir det opptil
    ≈4–5 kΩ.
  - Med 1 nF C0G på ADC-inngangen blir τ ≈ 5 µs. Det gir 12-bits innsvingning på ≈45 µs.
  - Kravet til ADC-sampletid ved 5 kΩ kildeimpedans er beskjedent.
- **Oppløsning og nøyaktighet.** 12 bit gir 0,09°. Linearitetskravet til potmeteret
  (0,25 %) tilsvarer ±0,9°. WMO krever ±5°.

### 5.2 Dødsonen (5° ved nord)

Wiperen flyter i dødsonen. Vi gjør som Young og klemmer signalet til eksitasjonsnivå:

- **Forlading.** Før hver måling drives ADC-pinnen kort høy, til samme nivå som EXC. Deretter
  settes den til analog inngang.
- **I aktivt område** overstyrer wiperen forladingen på mikrosekunder.
- **I dødsonen** blir noden liggende på EXC og leses som fullt utslag, altså ≈355–360°.
- **Svak pull-up.** En 10 MΩ fra SIG til EXC holder nivået. Den gir < 0,05 % lastfeil og
  trekker bare strøm mens eksitasjonen er på.
- **Valgfri deteksjon av dødsonen.** Mål to ganger, med forlading lav og høy. Ulikt
  resultat betyr flytende wiper, som kan flagges eller settes til 357,5°.

### 5.3 Kalibrering og firmware

- **Skala.** Fullt utslag tilsvarer 355°.
- **Nordoffset.** Offset kan konfigureres via Modbus-register og SDI-12 X-kommando. Vanen
  kan da rettes inn i programvaren i stedet for ved å vri på sokkelen.
- **Slitasje.** Et slitt potmeter gir støy. Firmware kan bruke median eller
  plausibilitetstest over 3 sampler, og flagge sprang som er større enn mekanisk mulig.
- **Feildeteksjon.**
  - V_EXC ≈ 0 under puls betyr kortslutning eller brudd i WHT.
  - V_SIG følger forladingen i hele omdreiningen betyr at GRN er brutt.

---

## 6. Digitale grensesnitt

### 6.1 Prinsipp: begge lytter, ingen brukervalg

- **Separate klemmer.** RS-485 (A/B) og SDI-12 (DATA) har hver sine klemmer, med felles
  VIN og GND.
- **Begge mottakerne er aktive** når V_COMM er oppe. Kortet svarer på det grensesnittet
  forespørselen kom på, så brukeren slipper å velge.
- **Ingen konflikt.** Det er separate fysiske linjer, og SDI-12-driveren er tri-state når
  den ikke sender.
- **Ingen lekkasje fra banken.** Kommunikasjonsdomenet er spenningsløst mellom
  avspørringene. 1,8 V-siden av nivåskifterne og transceiverens VIO forsynes fra en
  GPIO-styrt «1V8_COMM», som bare slås på når VIN er oppdaget. Dermed går det null strøm
  fra 1,8 V-skinnen inn i et spenningsløst 5 V-domene. TXU-delene trekker opptil
  1–1,5 µA når den andre forsyningen er 0 V, så denne gatingen er nødvendig.

### 6.2 RS-485 og Modbus RTU

| Valg | Begrunnelse |
|---|---|
| **TI THVD2410V** (anbefalt) | ±70 V bussfeilvern, så 12–24 V feilkoblet på A/B ødelegger ingenting. IEC 61000-4-2 ±15 kV kontakt. ±4 kV EFT. 1/8 enhetslast. VCC 3–5,5 V. **VIO 1,65 V–VCC** gir 1,8 V-logikk direkte, uten nivåskifter. Slew-begrenset til 250 kbit/s (SLR = VIO), som gir god EMC. 3,5 mA typ, men bare under avspørring |
| Alternativer | THVD2410 uten V har TTL-innganger (VIH 2 V) og trenger TXU0304. MAX33070E: ±65 V, uten VIO. LTC2865: ±60 V, VL-pinne |

- **VIO ≤ VCC.** VIO må aldri overstige VCC. 1V8_COMM slås derfor på først når V_COMM er
  bekreftet, og av straks VIN forsvinner. VIN-deteksjonen reagerer på µs, mens V_COMM bruker
  ms på å falle.
- **Terminering og failsafe.** 120 Ω terminering via loddebro (åpen som standard).
  Failsafe-bias (for eksempel 680 Ω) via loddebroer, forsynt fra V_COMM.
- **Ekstern TVS** på A/B tar surge-energien. Den skal være bidireksjonal med standoff
  ≥ 24–30 V, slik at en feilkobling til 16 V ikke trigger den. Transceiveren tåler ±70 V DC.
- **Firmware:**
  - Standard 19200 8E1 og adresse 1, konfigurerbart.
  - Rammeslutt finnes med USART receiver timeout (3,5 tegn).
  - DE styres i hardware (USART DEM).

### 6.3 SDI-12 (spesifikasjon v1.4)

Elektriske krav fra spesifikasjonen:

| Krav | Verdi |
|---|---|
| Nivåer | Marking (1): −0,5…1,0 V. Spacing (0): 3,5…5,5 V. Negativ logikk. Slew ≤ 1,5 V/µs |
| Kildemotstand når sensoren sender | > 1 kΩ og < 2 kΩ |
| Motstand til jord når den ikke sender | 160–360 kΩ, også i standby og når sensoren er uten strøm |
| Timing | Break ≥ 12 ms (< 6,5 ms skal ignoreres). 8,33 ms marking før adresse. Svar innen 15 ms etter siste stoppbit. Vekking innen 100 ms etter break |
| Format | 1200 baud, 7 databit, even parity, 1 stoppbit |
| Forsyning | 9,6–16 V ved inntil 0,5 A total sensorlast. Seriediode anbefales |
| Transientvern | Anbefalt (vedlegg A i spesifikasjonen) |

Krets basert på spesifikasjonens vedlegg A:

```text
 MCU USART_TX (TXINV) ─► TXU0101 (A: 1V8_COMM, B: V_COMM 5 V, OE fra MCU)
                          └─► 510 Ω ─┬───────────── 510 Ω ──┬──► SDI-12 DATA (klemme)
                                     │                      │
                     7,5 V zener ────┤                 TVS ≥18 V standoff
                     200 kΩ til GND ─┤                 (tar surge/ESD,
                     3,3 nF til GND ─┤                  leder ikke ved 16 V)
                                     │
 MCU USART_RX (RXINV) ◄─ TXU0101 (A: V_COMM, B: 1V8_COMM) ◄─ 10 kΩ ─┘
```

- **Kildemotstand og slew.** 510 + 510 Ω gir ≈1,0–1,1 kΩ kildemotstand. Sammen med 3,3 nF
  gir det ≈1,5 V/µs slew, slik spesifikasjonen krever.
- **Motstand til jord.** 200 kΩ ligger innenfor 160–360 kΩ og er der alltid, også uten strøm.
- **Feilkobling til 12–16 V.** Ytre 510 Ω og den indre 7,5 V-zeneren tar ≈17 mA og ≈0,15 W
  kontinuerlig. Bruk 1206-motstand og SOD-123-zener.
- **Uten strøm.** TXU0101 er høyimpedant når en av forsyningene er under 100 mV, så bussen
  belastes ikke.
- **Responstid.** MCU-en er alltid våken når VIN er til stede, så 15 ms svartid er enkelt å
  holde.

### 6.4 VIN-deteksjon

- **Deler fra V_COMM til EXTI-pinne.** Forslag 1 MΩ / 560 kΩ, som gir ≈1,8 V ved 5 V.
  Den trekker strøm bare når V_COMM er oppe.
- **Ved deteksjon:**
  1. MCU-en starter klokke og UART-er.
  2. Den slår på 1V8_COMM.
  3. Den regner ut statistikken.

---

## 7. Strømforsyning og energilager

### 7.1 Inngang, lader og kommunikasjonsforsyning

```text
VIN ─ PTC ≈0,1 A ─ polaritetsvern ─┬─ TVS (standoff 18–20 V) til GND
      (≥30 V)     (Schottky eller   ├─ LDO 5,0 V, 60 V-type ───────────────► V_COMM
                   ideell diode)    └─ LDO justerbar ≈6,0 V ─ R_lim 68–100 Ω ─ lavlekkasjediode ─► V_BANK ≈5,5 V
```

- **Lineær lader.** Inngangsenergi er ikke knapp i avspørringsvinduet, mens enkelhet,
  robusthet og lav støy teller. LDO-en bør tåle 60 V for å overleve surge bak TVS-en,
  for eksempel TI TPS7A16. LM317L-klassen (40 V) er et billigere alternativ.
- **Strømbegrensning.** R_lim begrenser startstrømmen til 55–80 mA. Med 60 × 47 µF/16 V
  (`calc/capbank.py`):
  - Tom bank til 5,2 V tar 0,4–0,7 s.
  - Påfyll fra 4,5 til 5,2 V etter 10 min tar 0,16–0,25 s.
  - Begge passer godt innenfor 3 s.
- **Effekt i R_lim og LDO.** Ved kaldstart og 16 V inn: ≈0,8 W i LDO og ≈0,4 W i R_lim i
  under 0,5 s. Velg pulstålende 1206/2010 eller to i serie.
- **Diode mot bakover-utlading.** Når VIN forsvinner, ville banken lades ut bakover gjennom
  LDO-en. En **lavlekkasjediode** (BAS116 eller BAV199, nA-klasse) hindrer det.
  - **Ikke bruk Schottky her.** Schottky har µA-lekkasje ved 80 °C.
  - Diodens fall (0,4–0,6 V over temperatur) gir ±0,1 V variasjon i toppspenningen.
- **Strøm fra loggeren.** Toppstrømmen er inntil ≈80 mA ved kaldstart, pluss ≈5–10 mA til
  kommunikasjon. SDI-12 tillater 0,5 A totalt på bussen. Ved påfyll er strømmen langt
  lavere.

### 7.2 Omformer fra bank til 1,8 V

| Alternativ | Iq | Virkningsgrad 1,8 V ut | Drift med 40 × 100 µF/10 V (25 °C / 80 °C typ) |
|---|---|---|---|
| **TPS62840 buck** (anbefalt) | 60 nA typ (≈0,2 µA ved 85 °C) | 77 % @ 1 µA og 86,5 % @ 10 µA (5 V inn) | **135 min / 12,7 min** (topp 5,5 V) |
| TPS7A02 LDO | 25 nA | 1,8/V_bank | 102 / 10,9 min |
| Direkte, uten regulator (≤ 3,6 V) | 0 | (MCU-strøm ≈ konstant) | 68 / 8,0 min (topp 3,6 V) |
| LTC3388 (Vin 2,7–20 V) | 720 nA | | 59 / 7,8 min. Iq spiser gevinsten av høy bankspenning |

TPS62840:

- **Spenning.** VIN 1,8–6,5 V, så banktoppen settes til ≈5,5 V med margin. VSET = GND gir
  1,8 V, og verdien leses bare ved oppstart.
- **MODE** settes lav (power save).
- **STOP-pinnen er ikke en lavstrømsmodus.** Den trekker 70 µA typ.
- **Kapsling.** HVSSOP-8 (DGR) er greit å lodde for hånd. SON-8 1,5 × 2 mm er alternativet.

**Hvorfor ikke 12–15 V bank?**

- **Krever bredere omformer.** Det trengs en omformer med bredt inngangsområde, og den beste
  vi fant (LTC3388) har 720 nA Iq. Ved 25 °C er det 3–4 ganger hele lasten.
- **Ingen garanti for spenning.** Inngangen kan være så lav som 9 V, så høyere bankspenning
  ville krevd en boost-lader.
- **Lite å hente per areal.** Høyere spenning gir mer energi per kondensator. Med samme
  dielektrikum styres energitettheten av feltstyrken, så gevinsten per kortareal er liten.

### 7.3 MLCC-banken: spenning, merkespenning og størrelse

`calc/capbank.py` integrerer reelle DC-bias-kurver fra Murata og Samsung (25 °C) ned til
1,95 V. Modellen tar med last, omformer og lekkasje, i tre lasthjørner. Lekkasjen bygger på
antatt «middels» IR·C, se 7.4.

![DC-bias](img/mlcc_dcbias.png)

![Energi per del](img/mlcc_energi_per_del.png)

Utdrag ved banktopp 5,5 V med TPS62840 og STM32U073. N er antall kondensatorer som trengs:

| Kondensator (data) | E per stk | Lekkasje per stk 25/80 °C (anslag) | N 15 min, 25 °C | N 15 min, 80 °C typ | N 30 min, 80 °C typ | Areal for N 15 min, 80 °C |
|---|---:|---:|---:|---:|---:|---:|
| 100 µF 6,3 V X5R 1206 (Murata GRM31CR60J107MEA8) | 0,60 mJ | 42 / 994 nA | 5 | 438 | lekkasjebegrenset | – |
| 220 µF 6,3 V X5R 1210 (Murata GRM32ER60J227ME05) | 1,19 mJ | 92 / 2187 nA | 3 | 517 | lekkasjebegrenset | – |
| **100 µF 10 V X5R 1210** (Murata GRM32ER61A107ME20) | 0,75 mJ | 17 / 395 nA | 4 | **53** | 236 | 864 mm² |
| 47 µF 10 V X5R 1206 (Murata GRM31CR61A476ME15) | 0,31 mJ | 8 / 185 nA | 9 | 140 | 704 | 1722 mm² |
| **47 µF 16 V X5R 1210** (Samsung CL32A476MOJNNNE) | 0,43 mJ | 3 / 72 nA | 6 | **55** | **144** | 896 mm² |
| 47 µF 16 V X5R 1206 (Murata GRM31CR61C476ME44) | 0,40 mJ | 3 / 72 nA | 7 | 60 | 158 | 738 mm² |
| 22 µF 25 V X7R 1210 (Murata GRM32ER71E226KE15) | 0,26 mJ | 0,6 / 14 nA | 10 | 77 | 170 | 1255 mm² |
| 22 µF 10 V X5R 0805 (Murata GRM21BR61A226ME44) | 0,17 mJ | 4 / 87 nA | 16 | 226 | 962 | 1740 mm² |
| 10 µF 10 V X5R 0603 (Murata GRM188R61A106ME69) | 0,05 mJ | 2 / 39 nA | 48 | 879 | – | 4131 mm² |

![Drift vs. antall](img/holdup_vs_antall.png)

**Svar på spørsmålene i kravgrunnlaget:**

1. **Hvilken bankspenning?**
   - Med TPS62840 blir toppen ≈5,5 V.
   - Fra 3,3 til 5,5 V øker brukbar energi per kondensator med 2–3×, fordi energien under
     1,95 V er utilgjengelig.
   - Energien er ½·C·V² bare for lineære kondensatorer. For X5R må C(V) integreres, og den
     faller kraftig med spenning.
2. **6,3 V, 10 V eller 16 V?** Ved 5,5 V:
   - **6,3 V-deler** står på 87 % av merkespenningen. Bare 25–33 % av kapasitansen er
     igjen, og lekkasjen blir høy fordi feltstyrken er høy. De blir lekkasjebegrenset ved
     80 °C, så de frarådes.
   - **10 V-deler** (55 %) gir mest energi per stykk. 100 µF i 1210 gir 0,75 mJ.
   - **16 V-deler** (34 %) gir ≈40 % mindre energi per stykk, men omtrent 5× lavere
     lekkasje i modellen. Det er det robuste valget hvis lekkasjen viser seg å være høy.
   - **Anbefaling:** 16 V, eventuelt 10 V, i 1210/1206. Velg endelig etter lekkasjemålingen
     i kapittel 13.
3. **Mange små eller få store?**
   - Energi per mm² og per krone ligger innen ca. 2× for 0805–1210.
   - Små deler gir 3–10× flere komponenter, med flere loddepunkter og høyere monteringskost.
   - Lekkasje følger kapasitans og **feltstyrke**, ikke antall. Mange små deler lekker ikke
     mer enn få store ved samme felt.
   - Små høy-CV-deler (0603/0805) har derimot tynnere lag og høyere felt ved samme spenning.
     Det gir mer DC-bias-tap og mer lekkasje.
   - **1206/1210 er det beste kompromisset.** Unngå 1812 og større på grunn av sprekkfare.
4. **Store kondensatorer er dyre.** Det stemmer per stykk, men ikke per mJ:
   - De indikative prisene gir 1–3 mJ/USD for alle aktuelle størrelser.
   - Prisene i `mlcc_parts.py` er grove anslag og ikke distributørpriser. **Legg inn reelle
     tilbud og kjør skriptet på nytt.**
5. **Leverandørforskjell.** «Samme» verdi kan variere 2×. For 22 µF 0805 ved 5 V er det
   10,2 µF fra Murata, 7,0 fra TDK og 6,4 fra Samsung. Dimensjoner etter kurven for eksakt
   MPN.
6. **Temperatur og aldring.**
   - Under bias er kapasitansendringen bare −5…+5 % ved 85 °C, men −8…−17 % ved −40…−55 °C.
     Kald ende er likevel ikke dimensjonerende, fordi lasten er svært lav der.
   - X5R eldes 1–6 %/dekade-time. Regn ≈5 % over levetiden.

**Forslag:**

- **STM32U073:** 60 × 47 µF/16 V X5R 1210 ved 5,5 V. Det gir ≈140 min ved 25 °C,
  ≈16 min ved 80 °C typisk og ≈6 min i maks-hjørnet. Arealet er ≈1000 mm², omtrent en
  fjerdedel av baksiden.
- **STM32L07x:** 25–30 stk gir det samme ved 80 °C typisk. Med 60 stk blir det ≈32 min ved
  80 °C typisk og ≈15 min i maks-hjørnet. Se kapittel 8.

![Utlading](img/utlading.png)

### 7.4 Lekkasje i MLCC: største ukjente

**Databladene garanterer svært lite.**

- Murata GRM og Samsung oppgir IR ≥ 50 Ω·F, målt etter 1 min ved merkespenning. For en
  100 µF/10 V-del betyr det inntil **20 µA**.
- TDK oppgir ≈100–500 Ω·F.
- Etter fuktighets- og levetidstest garanterer Murata bare 12,5–25 Ω·F.

**Reelle verdier er ukjente.** De er normalt 1–3 dekader bedre og avtar sterkt med lavere
feltstyrke. Vi fant ingen publiserte målinger for 10–100 µF-deler ved 25 og 85 °C.

**Modellen.** Den bruker IR·C = 10 000 s ved merkespenning og 25 °C (200 × datablad-minimum),
I ∝ V³ og én dekade per 40 °C. Følsomhetsanalysen (N for 15 min ved 5,5 V, typ 25 °C / typ
80 °C):

| Del | Ingen lekkasje | Lav (100 000 s) | Middels (10 000 s) | Høy (1 000 s) |
|---|---|---|---|---|
| 100 µF 6,3 V 1206 | 5 / 30 | 5 / 38 | 5 / 438 | 10 / umulig |
| 100 µF 10 V 1210 | 4 / 24 | 4 / 26 | 4 / 53 | 5 / umulig |
| 47 µF 16 V 1210 | 6 / 42 | 6 / 43 | 6 / 55 | 7 / umulig |
| 22 µF 25 V X7R 1210 | 10 / 70 | 10 / 71 | 10 / 77 | 11 / 179 |

**Konsekvens:**

- Er lekkasjen «lav» eller «middels», fungerer 10 V- og 16 V-deler godt.
- Er den «høy», er det bare 25 V X7R som holder ved 80 °C.
- **Lekkasjen må derfor måles tidlig** (testkupong, kapittel 13).

**Dielektrisk absorpsjon.** Banken toppes opp hvert 10. minutt med lite spenningssving. Da er
det absorpsjonsstrømmen fra svinget som teller, ikke 1-minutts lekkasjen fra full opplading.
Det trekker i positiv retning, men bør også måles.

**Alternativer til MLCC** er vurdert og forkastet:

- **EDLC-superkondensatorer** (for eksempel Seiko CPH3225A) dekker ikke −40…+80 °C
  (−20…+60 °C), og eldes ved høy temperatur.
- **Tantal og elektrolytt** har lekkasjespesifikasjon på 0,01·C·V-nivå (µA) og er dårlige ved
  −40 °C.
- **Film** har neglisjerbar lekkasje, men lav energitetthet ved ≤ 6 V.
- **MLCC er riktig valg**, forutsatt at lekkasjen ved 80 °C måles og godkjennes.

### 7.5 Overvåking av banken

- **Bryterstyrt spenningsdeler.** For eksempel 2 MΩ/1 MΩ med N-MOSFET på lavsiden, målt
  med ADC én gang i minuttet og ved avspørring. Uten bryter ville en deler på 2–3 MΩ alene
  trukket ≈2 µA.
- **Rapport til loggeren:**
  - V_BANK,
  - beregnet gjenværende drifttid,
  - fallhastighet mellom avspørringer. Den viser reell lekkasje og forbruk, og avslører
    aldring eller en sprukket kondensator før det blir datatap.

---

## 8. MCU-valg

### 8.1 Hovedfunn: lekkasjen i varm ende avgjør, ikke 25 °C-tallet

| MCU (1,8 V, RTC/LSE, full RAM) | 25 °C typ | 85 °C typ | 85 °C maks | RAM | Kilde |
|---|---|---|---|---|---|
| **STM32U073/U083**, Stop 2 | 0,825 µA | 9,7 µA | 24 µA | 40 kB | DS14548 tab. 40 (EN_ULP = 1, LPCAL = 1) |
| STM32U031, Stop 2 | 0,63 µA | 8,5 µA | 21 µA | 12 kB | DS14581 tab. 39 |
| STM32L412, Stop 2 | 1,0–1,2 µA | 8,9–9,5 µA | – | 40 kB | DS12469 tab. 43 |
| **STM32L07x**, Stop | 0,8 µA | ≈2,3 + RTC ≈ 2,7 µA (anslag) | ≈5,5 µA (anslag) | 20 kB | DS10685 tab. 5/37. Stop uten RTC er 2,25/4,9 µA ved 85 °C |
| STM32U073, Standby + SRAM2 (8 kB) | 0,25 µA | 2,0 µA | 5,0 µA | 8 kB | DS14548 tab. 41. LPTIM går ikke, så ekstern teller trengs |
| EFM32PG23, EM2 (PCNT teller i EM2) | 1,3–1,9 µA | ikke funnet | | 64 kB | datablad rev. 1.2 |
| MSPM0L1306, STANDBY1 | 1,0 µA | 2,4 µA | 5,9 µA | 4 kB | Ingen LSE-krystall, så tidsbasen er for unøyaktig |

Sum av MCU-strøm og 4 Hz vekking (`calc/energy_model.py`):

| Temperatur | U073 Stop 2 | U073 Standby + ekstern teller | L07x Stop (anslag) |
|---:|---:|---:|---:|
| 25 °C | 0,97 µA | 0,88 µA | 0,95 µA |
| 55 °C | 2,6 µA | 1,2 µA | 1,6 µA |
| 70 °C | 5,0 µA | 1,7 µA | 2,1 µA |
| 80 °C | **7,8 µA** (maks 19) | 2,3 µA (maks 4,9) | **2,6 µA** (maks 5,2) |

**Konsekvenser:**

- Ved 25 °C er alle like gode.
- Ved 80 °C står MCU-en i Stop 2 for over 90 % av forbruket med U073. Da trengs 2–3×
  større bank enn med L0 for samme drifttid.

### 8.2 Anbefaling

1. **Test begge kandidatene før skjemaet låses.** Det tar 1–2 dager og avgjør
   bankstørrelsen.
   - Mål Stop-strøm med RTC, og LPTIM som teller et 100 Hz-signal, på NUCLEO-U083RC og
     NUCLEO-L073RZ.
   - Mål ved 25, 60, 70 og 80 °C, i varmeskap og med Joulescope eller Otii.
   - Databladets maks-verdi er produksjonsgrense. Typiske eksemplarer ligger normalt
     nær typ.
2. **Kandidat A: STM32U073CBT6** (LQFP48, 128 kB flash, 40 kB SRAM, −40…85 °C).
   - Moderne og rimelig.
   - COMP1 er rutet internt til LPTIM1 (IN1, CKSEL = 1) og teller asynkront i Stop 2.
   - 4 USART og 3 LPUART. TXINV/RXINV på alle.
   - ADC fungerer på 1,8 V, men analogbryter-boosteren må være på under 2,4 V: ≤ 250 µA og
     ≤ 240 µs oppstart per måling.
   - Bruk LPTIM1 til telling. Dokumentene er uenige om LPTIM2/3 i Stop 2.
3. **Kandidat B: STM32L071CZT6 eller L072CZT6** (Cat. 5, LQFP48, 192 kB flash, 20 kB SRAM).
   - Moden familie.
   - Etter databladet ≈3× lavere Stop-strøm ved 80 °C.
   - 20 kB SRAM holder til ringbufferen (6–12 kB).
   - Sjekk pinnekompatibilitet med U0 i AN6091 (migrering L0 → U0). Er LQFP48-pinoutene
     kompatible nok, kan kortet ta begge.
4. **Standby med ekstern teller** (U0 i Standby, SRAM2 og en ekstern binærteller på
   1,8 V) gir også ≈2,3 µA ved 80 °C. Det er mer kompleks maskinvare, og hver vekking blir
   en reset (≈145 nC). Bare aktuelt hvis L0 ikke kan brukes.

### 8.3 Pinnebudsjett (LQFP48, foreløpig)

| Funksjon | Pinner |
|---|---|
| Komparatorutgang til LPTIM1_IN1 | 1 |
| Reserve: COMP1 INP/INM (PA1/PC5, PA0/PC4) | 2 |
| ADC: WD_SIG, WD_EXC, V_BANK (via bryter) | 3 |
| GPIO: WD_EXC_DRV, VBANK_DIV_EN, 1V8_COMM, VIN_DET (EXTI), SDI12_OE, COIL_TEST | 6 |
| USART1 RS-485: TX, RX, DE | 3 |
| USART2 SDI-12: TX, RX | 2 |
| LSE (PC14/PC15) | 2 |
| SWD (PA13/PA14), NRST, BOOT0 | 4 |
| Debug-UART (valgfri) | 2 |
| **Sum** | **≈25 av 44 I/O** |

LSE-krystall:

- Velg CL 4–7 pF og ESR ≤ 50 kΩ.
- U0 low drive klarer bare gm_crit ≤ 0,5 µA/V. Med en typisk 6 pF / 50 kΩ-krystall er det
  på grensen. Test oppstart ved −40 °C, og vurder medium-low drive (+65 nA).
- Ikke bruk PC13 til noe som toggler (errata ES0602 §2.1.1).

---

## 9. Strømbudsjett (STM32U073, 1,8 V, 4 Hz hastighet og 1 Hz retning)

Fra `calc/energy_model.py`:

| Post | typ 25 °C | typ 55 °C | typ 80 °C | maks 80 °C |
|---|---:|---:|---:|---:|
| MCU Stop 2 + RTC/LSE + LPTIM + SRAM | 825 nA | 2400 nA | 7690 nA | 19 080 nA |
| Vekking 4 Hz, ≈38 nC per gang (lese teller, lagre) | 150 nA | 150 nA | 150 nA | 230 nA |
| Retning 1 Hz, ≈128 nC per gang (booster, ADC, potmeter) | 128 nA | 128 nA | 128 nA | 194 nA |
| Bankspenning 1/min | 2 nA | 2 nA | 2 nA | 3 nA |
| Komparator TLV3691 | 75 nA | 89 nA | 100 nA | 200 nA |
| Bias-deler 2 × 22 MΩ | 41 nA | 41 nA | 41 nA | 41 nA |
| LPTIM og I/O-toggling | 4 nA | 4 nA | 4 nA | 20 nA |
| ESD-dioder på forspente nett | 1 nA | 8 nA | 45 nA | 136 nA |
| Diverse (PCB, avkobling) | 10 nA | 40 nA | 127 nA | 381 nA |
| **Sum 1,8 V-skinne** | **1,24 µA** | **2,86 µA** | **8,28 µA** | **20,3 µA** |
| Fra bank: TPS62840 Iq + diode | 60 nA | 116 nA | 202 nA | 473 nA |

- **Mot målet.** Kravet var ≤ 10 µA. Ved 25 °C ligger vi på ≈1,2 µA og er godt innenfor.
  Ved 80 °C dominerer MCU-lekkasjen fullstendig.
- **Retning ved 4 Hz** koster ≈+0,4 µA, nesten bare booster og vekking.
- **Vekking på 4 Hz** i stedet for 1 Hz koster +0,11 µA.
- **Energi over 15 min**, inkludert buckens tap: ≈2,5 mJ ved 25 °C og ≈16 mJ ved 80 °C
  typisk. Lekkasje i banken kommer i tillegg.

---

## 10. Vern: ESD, EMC og feilkobling

| Klemme | Trussel | Vern (forslag) |
|---|---|---|
| VIN | Omvendt polaritet, overspenning, surge, EFT, ledet RF | PTC ≈0,1 A (≥30 V). Schottky (SS16-klasse) eller P-FET for polaritet. TVS med standoff 18–20 V (SMBJ18A/20A). Ferritt + 100 nF. LDO-er som tåler 60 V |
| GND | Jordløft, surge-retur | Bred kobberflate. Surge ledes til TVS og jord uten å passere analogdelen |
| RS-485 A/B | Feilkobling til VIN (12–24 V), surge, ESD | THVD2410V (±70 V DC, ±15 kV IEC). Bidireksjonal TVS med standoff 24–30 V |
| SDI-12 DATA | Feilkobling til VIN, surge, ESD | 510 Ω + 7,5 V zener + 510 Ω (kontinuerlig 16 V OK). TVS med standoff ≥ 18 V ved klemmen |
| EARTH / skjerm | Statisk utladning fra sensorhodet (potmeter-drain), lynindusert surge | Egen EARTH-flate. Mot GND: plass til GDT (90 V) eller TVS, 1 MΩ ∥ 4,7 nF (2 kV), eller 0 Ω. Endelig valg etter EMC-test. Potmeterets drain-ledning (GND-punktet) kobles til EARTH, **ikke** til GND |
| Spole (RED, WS-BLK) | ESD fra propell, ±8 V ved 100 m/s | Bidireksjonal lavlekkasje-ESD-diode med standoff ≥ 12 V. Spoleledningene ligger på 0,9 V bias, så lekkasjen er i nA-området. Serie-R 470 kΩ |
| Potmeter (WHT, GRN, WD-BLK) | ESD fra fane og aksling | TPD1E01B04-klassen (±3,6 V, ≤ 10 nA). Linjene ligger på 0 V mellom målinger, så lekkasjen er null. 100 Ω i EXC og 1 kΩ i SIG (som R1 på originalen) |

**Feilkoblingsmatrise** (skal tåles uten skade):

- VIN ↔ GND byttet.
- VIN på A, B eller SDI-12.
- A ↔ B byttet. Gir ingen skade, bare ingen kommunikasjon.
- SDI-12 koblet til A eller B.
- VIN på EARTH. PTC-en løser ut hvis EARTH er koblet til GND.

**EMC:**

- Mål på EN 61326-1 industrimiljø, eller EN 61000-6-2/-6-4.
- Tester: IEC 61000-4-2 (±8 kV kontakt), -4-3, -4-4 (±2 kV), -4-5 (surge, nivå avtales) og
  -4-6.
- Young selv krever skjermet kabel og en ferrittkjerne (18500) for CE.

**Konformt belegg** er påkrevd, se kapittel 12.

---

## 11. Firmware: virkemåte og beregninger

### 11.1 Sampling (i Stop 2, uten ekstern strøm)

```text
Hvert 0,25 s (LPTIM2 eller RTC-vekking, LSE-basert, eksakt 8192 tick):
    n = les LPTIM1_CNT                    (les to ganger til like, asynkron teller)
    spd[i] = (n - n_forrige) mod 2^16     (uint8, metter ved 255 = 100 m/s)
    hvert 4. tick: retning
        forlad SIG-node -> EXC = 1 -> vent ~50 us (Stop/Sleep) -> ADC: SIG, EXC -> EXC = 0
        dir[j] = 4095 * SIG/EXC           (uint16)
    hvert 240. tick: mål V_BANK (bryterstyrt deler)
    tilbake til Stop 2
```

### 11.2 Ringbuffer

Ringbufferen dekker minst 12–15 min, slik at statistikken alltid kan regnes over de
*siste* 10 min ved avspørringstidspunktet. Loggerens intervall kan variere noe.

| Data | Format | 15 min |
|---|---|---|
| Hastighet, 4 Hz | uint8 (pulser per 0,25 s) | 3,6 kB |
| Retning, 1 Hz (eller 4 Hz) | uint16 | 1,8 kB (7,2 kB) |
| Flagg per sekund | uint8 (gyldig, lav bank, ADC-feil) | 0,9 kB |
| **Sum** | | **≈6–12 kB** |

### 11.3 Statistikk ved avspørring

Statistikken regnes når VIN dukker opp, og på nytt hvis kommandoen kommer > 1 s senere.
Med MCU-en på 16–56 MHz tar det noen få ms, så energi spiller ingen rolle her.

- **Middelhastighet**, 10 min og 2 min: Σ pulser / tid · 0,098. Skalart middel, som WMO krever.
- **3-s kast (WMO):** maks over k av (C[k] − C[k−12]) / 3 s · 0,098. C er kumulativ
  pulssum per 0,25 s, så beregningen er O(N). Firmware lagrer også retning og tidspunkt
  for kastet, og lull (minimum).
- **Middelretning:** enhetsvektor-middel. Formelen er θ̄ = atan2(Σ sin θᵢ, Σ cos θᵢ).
  sin/cos kommer fra en tabell indeksert med ADC-koden, så M0+ uten FPU gjør dette raskt.
  Vektormiddel (hastighetsvektet) kan leveres i tillegg.
- **Standardavvik for retning:** Yamartino,
  σθ = arcsin(ε)·(1 + 0,1547·ε³) med ε = √(1 − (S̄² + C̄²)).
- **Standardavvik for hastighet:** regnes på 1-s verdier, slik at kvantiseringsstøyen fra
  0,25-s verdier ikke blåser opp σ.
- **Stille:** retningen markeres som ugyldig når middelhastigheten er under terskel.
  Se kapittel 2.
- **Datatilgjengelighet:** antall gyldige sampler og prosent. Dekker kaldstart, tom bank og
  potmeterfeil.
- **Status:** bankspenning, intern temperatur, oppetid, kaldstartflagg og firmwareversjon.

### 11.4 Kommunikasjon

- **Begge grensesnittene er aktive samtidig.** Det trengs ikke noe brukervalg: kortet
  svarer på det grensesnittet forespørselen kom på. Valgt protokoll og adresse lagres i
  flash, og en eventuell «lås til protokoll» er bare en konfigurasjonsopsjon.
- **Modbus RTU:**
  - Standard 19200 8E1 og adresse 1, som Modbus-spesifikasjonen anbefaler. Konfigurerbart.
  - Rammeslutt finnes med USART-ens «receiver timeout» (3,5 tegn).
  - DE styres i hardware med USART-ens DE-funksjon.
- **SDI-12:**
  - 1200 baud 7E1, invertert logikk (USART TXINV/RXINV).
  - Break oppdages som rammefeil eller break-tegn, eventuelt med EXTI og timer.
  - Data er alltid klare. aM! svarer derfor «a000n», og aR0!–aR9! (kontinuerlig) kan brukes
    direkte.
  - Konfigurasjon gjøres med X-kommandoer.

---

## 12. Mekanikk og layout

- **Hull og loddepunkter beholdes.** Kortet får samme omriss og hullbilde. Loddepunktene for
  de interne ledningene ligger på samme sted og i samme rekkefølge, merket som originalen
  (GND, WS-BLK, WD-BLK, GRN, WHT, RED).
- **Rekkeklemme:** 6-polet skrueklemme med 5,0 mm pitch, som originalen. Den tåler
  vibrasjon i masten. Klemmene er VIN, GND, A, B, SDI-12 og EARTH.
  - Plugbar klemme gjør service enklere, men må ha skrueflens.
- **Soneinndeling:**
  - Venstre/nederst: VIN-vern og kommunikasjon, nær klemmen.
  - Midt: MLCC-banken på baksiden.
  - Øverst, nær loddepunktene: analog front-end og MCU.
  - Jordplan under analogdelen. VIN- og surgestrøm skal ikke gå forbi analogdelen.
- **MLCC-banken mot sprekkdannelse:**
  - Store MLCC-er sprekker ved bøying, vibrasjon og termosykling, og sprekker kan gi
    kortslutning.
  - Hold ≥ 5 mm fra skruehull og kortkant. Orienter kondensatorene parallelt med korteste
    kortkant.
  - Unngå 1812 og større.
  - Vurder soft-termination-typer.
- **Høyimpedante noder** (bias, komparatorinngang, 10 MΩ):
  - Legg guard-ring rundt nodene.
  - Hold avstand til VIN-, bank- og kommunikasjonsnett.
  - **Konformt belegg er påkrevd.** Junction-boksen får kondens, og fukt gir lekkasjeveier
    på MΩ-nivå. Velg for eksempel akryl eller uretan. Masker loddepunkter og klemme.
- **Målepunkter for µA-måling:**
  - 0 Ω eller loddebro i serie med 1,8 V-skinnen og i serie med banken, slik at en
    Joulescope/Otii/PPK2 kan kobles inn.
  - Testpunkter på V_BANK, 1V8, komparatorutgang og VIN-deteksjon.
- **Programmering:** SWD på Tag-Connect TC2030 eller 1,27 mm-header (SWDIO, SWCLK, NRST,
  1V8, GND). Valgfri debug-UART-pad.

---

## 13. Utfordringer: hva som må sjekkes nøyere

Listen er prioritert. De tre første avgjør bankstørrelse, kostnad og MCU-valg, og bør
avklares **før skjemaet låses**.

| # | Utfordring | Hvorfor viktig | Tiltak og test |
|---|---|---|---|
| 1 | **MCU-ens Stop-strøm ved 60–80 °C** | U073: 7,7 µA typ og 19 µA maks ved 80 °C, mot 0,8 µA ved 25 °C. Den dominerer energibudsjettet | Mål U083- og L073-Nucleo i varmeskap ved 25/60/70/80 °C, med RTC + LPTIM aktiv. Velg MCU ut fra målingen (kapittel 8.2) |
| 2 | **Lekkasje i MLCC ved 80 °C** | Databladene garanterer bare 50 Ω·F. Ved «høy» lekkasje blir 10 V- og 16 V-banker lekkasjebegrenset ved 80 °C (kapittel 7.4) | **Testkupong:** 10 stk av hver kandidat (100 µF/10 V, 47 µF/16 V, 22 µF/25 V X7R) per gruppe. Lad til 5,5 V, koble fra og logg spenningen med elektrometer eller høyimpedant buffer (> 10 GΩ) i 1–2 timer ved 25, 60 og 80 °C. Gjenta med 10-min påfyllssyklus for å se absorpsjonseffekten |
| 3 | **Drifttidskrav kontra temperatur** | 15 min ved 80 °C maks koster 3× mer bank enn ved 80 °C typ. 30 min koster 2–3× mer enn 15 min | Avklar kravet: 15 min ved 80 °C typ? 30 min ved 25 °C? Hvor ofte er boksen over 60 °C mens loggeren ikke spør? |
| 4 | **Spoleamplitude ved høy hastighet** | Etiketten gir 8 V p-p ved 500 Hz. Ved 100 m/s er ≈16 V p-p forventet | Mål med anemometerdrift 18802 (opp til 15 000 rpm ≈ 750 Hz ≈ 73 m/s) og ekstrapoler. Verifiser at klemme og filter fungerer |
| 5 | **Komparator: falske pulser ved stille vær** | Stille vær skal gi null pulser, også med RS-485-trafikk, EFT og RF på kabelen | Test med generator ned til 5 Hz / 80 mV gjennom 2 kΩ, og med støy. Kjør EMC-forhåndstest (-4-4, -4-6) med propellen låst og sjekk at telleren står stille |
| 6 | **ADC-booster ved VDDA < 2,4 V** | Påkrevd på U0 etter databladet: ≤ 250 µA og ≤ 240 µs per måling | Mål reell oppstartstid og strøm. Test nøyaktighet med og uten booster ved lang sampletid |
| 7 | **LSE-oppstart ved −40 °C** | Typisk 2 s oppstart. Low drive har liten margin | Velg krystall med lav CL og lav ESR. Test i fryser. Vurder medium-low drive (+65 nA) |
| 8 | **Kaldstart** | Tom bank gir ≈0,2–0,7 s før MCU-en kjører. Første kommando kan gå tapt | Ufarlig, fordi data uansett er ugyldige etter kaldstart. Loggeren gjør nye forsøk. Dokumenter atferden og flagg det i svaret |
| 9 | **SDI-12-timing og samtidige grensesnitt** | Svar innen 15 ms. Break-deteksjon. To UART-er aktive | Test mot ekte logger, for eksempel Campbell eller annen SDI-12-logger, og en SDI-12-verifier |
| 10 | **Sprekker i MLCC-banken** | 50–60 store MLCC-er på en mast med vibrasjon og termosykling. Én sprekk kan kortslutte banken | Følg layoutreglene i kapittel 12. Soft-termination finnes nesten ikke for høy CV ved ≥ 10 V (eneste funn: Murata GCJ32ER70J476KE01, 47 µF 6,3 V). Vurder å dele banken i grupper med egen sikring, men det gir tap. Kjør termosykling (−40/+80 °C, 100+ sykluser) på prototypen |
| 11 | **Fukt og kondens** | 22 MΩ-bias og 470 kΩ-innganger påvirkes av lekkasje på kortet | Konformt belegg, guard-ringer og test i fuktkammer. Vurder 2 × 10 MΩ bias (+50 nA) hvis det blir marginalt |
| 12 | **Jord og surge** | EARTH er koblet til den antistatiske monteringsposten. Lyn og statisk utladning går denne veien | Plass til GDT/TVS, RC eller 0 Ω mellom EARTH og GND. Velg etter surge-test |
| 13 | **Loggerens forsyning** | Opptil ≈80 mA ved kaldstart, pluss kommunikasjon | Sjekk loggerens kapasitet når flere sensorer deler forsyning. Juster R_lim |
| 14 | **Tilgjengelighet** | Flere MLCC-er er NRND (Murata GRM32ER61C476ME15, GRM32ER61E226KE15), og noen TDK-varianter er utgått | Velg aktive MPN-er med to kilder |
| 15 | **Potmeter: dødsone og slitasje** | Flytende wiper i 5°. Slitt potmeter gir støy | Test på vinkelbenk (18112): dødsone-deteksjon, støyfilter og nordoffset |

---

## 14. Komponentforslag (BOM-utkast)

| Funksjon | Forslag | Alternativ | Merknad |
|---|---|---|---|
| MCU | STM32U073CBT6 (LQFP48) | STM32L071CZT6 / L072CZT6 | Valg etter varmetest (kapittel 8.2) |
| 32 kHz krystall | CL 4–7 pF, ESR ≤ 50 kΩ, ±20 ppm | | Test oppstart ved −40 °C |
| Komparator | TI TLV3691 (SC70-5) | Intern COMP1 (0 Ω-valg) | 75 nA, 17 mV hysterese |
| Klemmedioder spole | 2 × BAS116 (antiparallelle) | BAS416 | Lav lekkasje |
| Buck 1,8 V | TI TPS62840 (DGR eller DLC) + 2,2 µH | MAX38640, TPS7A02 (LDO) | VSET = GND gir 1,8 V |
| MLCC-bank | Samsung CL32A476MOJNNNE, 47 µF 16 V 1210 (× ≈25–60) | Murata GRM32ER61A107ME20 (100 µF 10 V 1210), GRM32ER71E226KE15 (22 µF 25 V X7R) | Endelig valg etter lekkasjetest |
| Ladediode | Nexperia BAS116 | BAV199 | Ikke Schottky |
| Lader-LDO | TI TPS7A1601 (justerbar, 60 V) | LM317L | ≈6,0 V ut |
| LDO for kommunikasjon | TI TPS7A1650 (5,0 V, 60 V) | TPS7B6950 | |
| R_lim | 68–100 Ω, pulstålende 1206/2010 | | |
| RS-485 | TI THVD2410V | MAX33070E + TXU0304 | ±70 V, VIO |
| SDI-12 buffere | 2 × TI TXU0101 | SN74LVC1T45 | Ioff og VCC-isolasjon |
| SDI-12 vern | 2 × 510 Ω 1206, 7,5 V zener (SOD-123), 200 kΩ, 3,3 nF, TVS SMAJ18A-klasse | | Etter spesifikasjonens vedlegg A |
| VIN-vern | PTC ≈0,1 A / ≥30 V, SS16, SMBJ18A/20A, ferritt | P-FET som ideell diode | |
| RS-485 TVS | Bidireksjonal, standoff 24–30 V (SMBJ-klasse) | | |
| ESD potmeter | TI TPD1E01B04 (× 3) | | ≤ 10 nA |
| ESD spole | Bidireksjonal lavlekkasje, standoff ≥ 12 V (× 2) | | |
| Bryterstyrt deler | 2 MΩ + 1 MΩ + liten N-MOSFET med lav I_DSS | | |
| Rekkeklemme | 6-polet skrueklemme, 5,0 mm | Plugbar med skrueflens | VIN, GND, A, B, SDI-12, EARTH |
| Programmering | Tag-Connect TC2030-pads | 1,27 mm header | |

---

## 15. Neste steg

1. **Avklar** drifttidskravet ved høy temperatur (punkt 3 i kapittel 13), og hvilken
   logger og protokoll som brukes først.
2. **Varmetest av MCU** på U083- og L073-Nucleo (1–2 dager). Velg MCU.
3. **Testkupong for MLCC-lekkasje** med 3 kandidater ved 25, 60 og 80 °C. Velg
   kondensator og antall.
4. **Mål manglende mekanikk:** nedre hull, komponenthøyde, kabelnippel og plassering av
   loddepunktene.
5. **Mål spolesignalet** med anemometerdrift (amplitude, symmetri og støy).
6. **Skjema i KiCad**, i hierarkiske ark: Strøm, Bank, MCU, Hastighet, Retning, RS-485,
   SDI-12 og Vern. Deretter layout med sonene og reglene fra kapittel 12.
7. **Prototype og verifisering:** µA-måling over temperatur, WMO-statistikk mot referanse,
   SDI-12/Modbus mot ekte logger og EMC-forhåndstest.

---

## Vedlegg A: Beregningsskript (`calc/`)

| Skript | Innhold |
|---|---|
| `wind_sampling_sim.py` | Monte Carlo av turbulent vind, propellrespons og pulstog. Sammenligner telling og periodemåling ved 1 og 4 Hz mot det eksakte WMO-kastet. Lager `pulstelling_eksempel.png` |
| `freq_resolution.py` | Kvantisering per midlingsintervall og signalamplitude mot vindhastighet |
| `energy_model.py` | Strømbudsjett per post og temperaturhjørne. Sammenligner U073 Stop 2, U073 Standby og L07x |
| `mlcc_parts.py` | DC-bias-kurver (Murata/Samsung, 25 °C), indikative priser, areal og lekkasjemodell |
| `capbank.py` | Dimensjonering av banken: energi per del, antall for 15/30 min, lekkasjefølsomhet, MCU-valg, omformere og ladetid. Lager figurene i `docs/img/` |
| `block_diagram.py` | Blokkskjemaet |

Kjøres med Python ≥ 3.10:

```powershell
pip install -r calc/requirements.txt
```

```powershell
python calc/capbank.py
```

**Antakelser som bør oppdateres når data finnes:**

- priser (`mlcc_parts.PARTS[*].price`),
- lekkasje (`LEAK_TAU`, `DT_DECADE`, `M_VOLT`),
- målt MCU-strøm (`energy_model.STOP2_TYP/MAX`, `L0_STOP_*`),
- vekketid og strøm (`Params`).

**Kilder** (hentet 2026-12-01):

- R.M. Young 05103-90(N), manual og koblingsskjema.
- WMO-No. 8, bind I kapittel 5 og kapittel 1 vedlegg 1.A (2018-utgaven), bind V (2023).
- SDI-12 Specification v1.4 (sdi-12.org, 2023).
- ST: DS14548 (STM32U073), DS14463 (U083), DS14581 (U031), RM0503 rev. 4,
  ES0602 rev. 3, DS10685 (STM32L073), DS12469 (L412) og AN6091.
- TI: SLVSEC6D (TPS62840), SBOS694A (TLV3691), SLLSFO2B (THVD24xxV) og TXU0101–0304.
- Murata, TDK og Samsung: produktsider med DC-bias-data. Murata GRM-referanseark for IR.
