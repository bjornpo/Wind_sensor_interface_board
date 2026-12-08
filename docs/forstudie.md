# Forstudie: smart grensesnittkort for RM Young 05103 Wind Monitor

Versjon 0.8 · 2026-12-05 · grunnlag for skjema rev 0.4

Kortet skal erstatte junction box-kortet 05178A i RM Young 05103. Det skal:

- måle vindhastighet og vindretning etter WMO-No. 8,
- levere ferdig prosesserte verdier over RS-485 (Modbus RTU) og SDI-12,
- drives fra en MLCC-bank som lades når loggeren spør, eller kontinuerlig fra 9–28 V.

Dokumentet samler forslag til komponenter, beregninger, virkemåte og risiko.
Alle beregninger ligger som skript i [`calc/`](../calc), se vedlegg A.

**Endret i versjon 0.8 (skjema rev 0.4, ny plassering):**

- **Alle SMD-er på baksiden, gruppert etter funksjon.** Vernet står rett under
  klemmepinnene, og analogdelen ved sensorledningene. Forsyning, MCU og kommunikasjon står i
  nedre halvdel. Forsiden har bare klemme, loddepunkter, testpunkter, TC2030 og J102. Se 12.
- **Færre og mindre deler for å få plass:**
  - Fjernet: F101 (PTC i VIN), D104 (GDT), FB201 (VDDA går rett på +2V0) og C140
    (DMH-footprint).
  - F401/F402 (PTC) er byttet til 10 Ω 0603 (R408/R409). A/B tåler ikke lenger at VIN
    kobles feil til dem. Se 6.2.
  - D102 og D403 er SMAJ28CA (toveis, SMA). Omvendt VIN sperres nå av SS16 alene. Se 7.1.
  - D105 er NSI45020AT1G (SOD-123, 45 V) i stedet for NSIC2020JBT3G (SMB, 120 V). Se 7.1
    og 13.
  - BAV199 (to dioder i SOT-23) erstatter BAS116. D303 er begge spoleklemmene, og D103 bruker
    den ene dioden.
  - Mindre motstander:
    - R301, R302 og R113: 470 kΩ 0805, pulsfast.
    - R406: 1 kΩ 1210, 0,5 W.
    - R115: 0 Ω 0603.
    - R103 (DNP): 1 kΩ 0805.
- **J102:** to hull for en ekstern kondensator ved test (DMH eller annen). Se 12.
- **Ledningene bak kortet er ingen begrensning.** Hele området mellom loddepunktene og klemmen
  brukes. Analogdelen står rett under loddepunktene, og hele banken står samlet i én blokk
  under den. Bucken er lagt om etter databladet. Se 12.
- **Feilkobling** dimensjoneres nå for ≤ 24 V, og bare kortvarig.
- **Kommunikasjonsspesifikasjon** i [kommunikasjon.md](kommunikasjon.md): SDI-12-kommandoer,
  verdiliste, statusbyte og Modbus-registerkart. Kortet avgjør ikke lenger «stille»; det gjør
  loggeren ut fra middelhastigheten. Se 2 og 11.
- **Fastvarebeskrivelse** i [firmware.md](firmware.md) (utkast): klokker, pinner, sampling,
  ringbuffere, øyeblikksbilde ved avspørring, VIN-håndtering og trinn. Statistikken regnes nå
  fra et fryst bilde ved hver avspørring. Se 11.
  - **Med VIN står MCU-en i Sleep**, ikke Stop. Det er enklest og virker ved alle baudrater.
    Inngangsstrømmen blir ≈70–100 µA (usikker) mot ≈27 µA. Stop er reserve. Se 3, 6.2, 6.4
    og 9.2.
  - **Watchdog (IWDG) alltid på**, ≈0,4 µA (usikker). Se 9.1.
  - Modbus-unntak 01 og 02, adresse 0 ignoreres, serienummer i aI! og ttt opptil 8 s etter
    kaldstart. Se [kommunikasjon.md](kommunikasjon.md) v0.4.

**Endret i versjon 0.7 (skjema rev 0.4):**

- **VIN-deteksjon med komparator på V_COMM.** U104 (TLV3691, samme del som U301) driver
  VIN_DET (PA0) høy når VIN_P er over 6,75 V og lav under 6,65 V. I verste fall går den lav
  ved VIN ≈6,5 V og er sikkert høy fra VIN ≈7,6 V, så kortet kan oppgis for VIN fra ≈7,6 V.
  Bare intern hysterese; R114 er DNP. Før merket MCU-en at VIN forsvant først ved ≈4,5 V, da
  PG falt.
  - Ett signal, EXTI på begge flanker, og MCU-en kan svare med en gang (< 1 ms).
  - Kretsen forsynes fra V_COMM og trekker ingenting fra +2V0 eller banken.
  - En deler til ADC (VIN_SENSE) er beholdt som DNP for diagnostikk. Se 6.4.
- **Billigere 5 V-LDO.** ICW1261A50S3GQ1 (SOT-223, 65 V, Iq 2,3 µA, ≈0,36 $) erstatter
  TPS7A1650 (≈4,9 $). MCP1792T-5002H/DB passer på samme footprint og finnes hos DigiKey. C101
  er nå 4,7 µF 50 V 1210. Lader-LDO-en er TPS7A1601A. Se 7.1.
- **Lader med konstantstrømdiode.** onsemi NSIC2020JBT3G (20 mA, 120 V, SMB) erstatter
  1 kΩ-motstanden.
  - Tom → full tar ≈0,35 s ved alle VIN fra 9 til 28 V. Før tok det 1,8 s ved 9 V.
  - Laderen holder banken full ned til VIN ≈7,3 V.
  - 2512-plassen til motstanden er beholdt som R103 (DNP).
  - NSI45020A (SOD-123, 45 V) er vurdert og valgt bort. Se 7.1.
- **TVS-en på VIN sitter nå foran polaritetsdioden.** Da klemmes også negative surger, som før
  gikk rett på SS16. Kobles forsyningen omvendt, leder TVS-en, og PTC-en løser ut. Putene tar
  SMB eller SMC. Se 7.1 og 10.
- **Jord.** GND er bundet til EARTH ved klemmen (R115, 0 Ω 2512). RC-leddet 1 MΩ ∥ 4,7 nF er
  fjernet, og en GDT er DNP-valg for flytende GND. Se 10.1.
- **LSE.** Krystallen er nå i 3215 med CL 6 pF (Abracon ABS07-120). Den starter på high drive
  og går til medium-low etter oppstart. Forsterkningsmarginen blir ≈7 mot ST-kravet ≥ 5.
  Se 8.7.
- **BOM.** Egen fil, [`bom.md`](bom.md), med LCSC- og DigiKey-numre, pris og lager.
  - Like verdier er slått sammen: 16 × 100 nF, 6 × 10 µF og felles motstandsverdier.
  - PESD5V0S2BT (SOT-23) erstatter to TPD1E01B04 i X1SON, og BAS116 er nå i SOT-23.
  - Alt kan loddes for hånd.
- **Nye motstandsverdier.** Laderdeleren er 1 MΩ / 220 kΩ (6,62 V), VIN_DET-deleren
  1 MΩ / 680 kΩ og R405 (SDI-12) 220 kΩ.
- **Layout startet** (`pcb/tools/gen_pcb.py`): 4 lag, kortomriss, hull, keep-out og
  plassering. MLCC-banken står nå på forsiden, under loddepunktene, fordi ledningene opptar
  toppen av baksiden. DMH limes på forsiden. Se 12.

**Endret i versjon 0.6:**

- PTC (F401/F402, 0,1 A, 60 V, samme som F101) er tilbake i A og B, foran SM712. En
  feilkobling til 24–28 V løser ut PTC-en, men SM712 må tåle strømmen til da. Se 6.2.
- D403 på SDI-12 er nå bidireksjonal (SMAJ30CA). En omvendt feilkobling blir ikke lenger
  kortsluttet, og R406 og D402 tar ≈27 mA. Se 6.3.
- VIN-deteksjonen bruker PG-pinnen på 5 V-LDO-en U101 og en deler på 680 kΩ / 430 kΩ fra
  V_COMM. VIN_DET er høy når VIN er til stede, og PG trekker den lav ≈0,3 s etter at VIN
  forsvinner (før ≈1 s). Ingen transistor ligger mot feltet. Se 6.4.
- Bankovervåkingen (bryterstyrt deler, 7 deler) er fjernet. MCU-en måler i stedet VDD med
  VREFINT, og under ≈2 V følger VDD banken. Se 7.7.
- Spoleledningene har ingen egne ESD-deler. R301/R302 (470 kΩ, nå 1206) begrenser 8 kV ved
  berøring til ≤ 17 mA inn i D303/D304, C302 og klemmediodene i TLV3691. En TVS ville lekket
  gjennom R302 og biasdeleren på 11 MΩ og gitt offset på komparatoren. Se 4.3.
- **Bucken er nå TPS62842DGR (HVSSOP-8) på 2,0 V** (VSET 909 Ω), så den kan loddes for
  hånd. TPS62840 finnes bare i SON-8 1,5 × 2 mm (DLC) og WCSP, og TPS62842 har ikke 1,9 V.
  Skinnen heter nå +2V0. 2,0 V gir ≈11 % mer MCU-effekt enn 1,8 V (≈5 % mer enn 1,9 V).
  Drifttidene i kapittel 7–9 er fortsatt regnet ved 1,8 V. Se 7.2.
- VSET leses bare ved oppstart. Å trekke VSET til GND etter oppstart for å få 1,8 V går
  derfor ikke.
- Ladermotstanden står fortsatt foran LDO-en. En motstand etter LDO-en og myk start via FB
  er vurdert i 7.1.

**Endret i versjon 0.5:**

- Skjemaet er tegnet om med ledninger i signalretningen i stedet for bare nettetiketter.
  Arkene kobles med hierarkiske pinner, så toppsiden er et blokkskjema. Komparator,
  RS-485-transceiver, nivåskiftere og regulatorer har egne symboler. Arket Sensor har en
  tegning av 05103 (propell, magnet, spole og potmeter) som viser hvordan ledningene går.
- Laderen er forenklet: 1 kΩ (2512, 1 W) fra VIN foran lader-LDO-en i stedet for
  konstantstrøm (AL5809). Den virker ned til ≈7,6 V VIN. AL5809 trenger ≈2,5 V headroom og
  ville sluttet å virke rundt 9 V. Se 7.1.
- RS-485 uten PTC, bias og terminering. 10 kΩ over A–B holder linja definert når bussen
  ikke er koblet til. **Konsekvens:** A/B tåler ikke lenger feilkobling til 28 V, se 6.2.
- TLV3691-pinout rettet etter databladet: 1 IN+, 2 GND, 3 IN−, 4 OUT, 5 VCC.
- TPS7A1601 har VREF 1,193 V, så 1,1 MΩ / 243 kΩ gir 6,59 V.
- 1,9 V-siden av nivåskifterne heter nå VIO_COMM og forsynes fra PB2 via 100 Ω (R202).

**Endret i versjon 0.4:**

- MCU er bestemt: **STM32L071CZT6 med BOR på og 1,9 V-skinne** (TPS62840 VSET 909 Ω). Det
  trengs ingen ekstern spenningsvakt.
- 1,9 V gir ≈5 % mer effekt enn 1,8 V. Beregningene i kapittel 7–9 er fortsatt gjort ved
  1,8 V.
- Skjemaet er laget i KiCad, under `pcb/`:
  - fire ark (Power, MCU, Sensor, Comm), med prosjektsymboler i `WindBoard.kicad_sym`,
  - generert av `pcb/tools/gen_schematic.py` og kontrollert med `kicad-cli`: ERC og
    sammenligning av nettlisten.

**Endret i versjon 0.3:**

- MCU: STM32L07x anbefales etter sammenligning med STM32U073 (kapittel 8). Den bruker
  ≈2× mindre strøm ved 65 °C. Footprinten holdes kompatibel med U0.
- Komparator: ekstern TLV3691 er valgt.

**Endret i versjon 0.2:**

- Maks temperatur er senket fra +80 til +65 °C.
- Ny driftsmodus: kontinuerlig forsyning med maks 1 mA, og VIN 9–28 V (24 V batteribank).
  TVS-en klemmer først over 28 V.
- RS-485-transceiveren er byttet til MAX3471 (1,6 µA med mottaker på) på grunn av
  kontinuerlig drift.
- Banken lades til 6,2 V med konstantstrøm (20–30 mA) i stedet for gjennom en motstand.
- MLCC-lekkasjen er kalibrert mot målingen i KYOCERA AVX-artikkelen.
- Superkondensator (Murata DMH, −40…+85 °C) og referansedesign er vurdert.
- Intern komparator foreslås nå som standard. Lavere VDD enn 1,8 V er vurdert og forkastet.
- Mekaniske mål og plassering er lagt inn: alle SMD-komponenter på baksiden.

## Sammendrag

| Tema | Konklusjon |
|---|---|
| **Vindhastighet** | Frittløpende pulsteller (LPTIM) teller komparatorpulser i Stop og leses hvert 0,25 s. Det er nøyaktig metoden i WMO §5.8.3. Simulert feil i 3-s kast er ±0,014 m/s RMS, og 10-min middel blir eksakt. 1 Hz gir systematisk for lave kast. |
| **Front-end** | Ekstern nanopower-komparator TLV3691 (75 nA, 17 mV hysterese), med utgang til LPTIM1. Spolen forspennes til midtspenning, og det er differensiell klemming og RC-filter foran. Uavhengig av MCU-valget. Spolen kan gi ≈16 V p-p ved 100 m/s. |
| **Vindretning** | Pulset eksitasjon (≈60 µs), ratiometrisk måling på to ADC-kanaler og forlading for dødsonen. 1 Hz (WMO-praksis). |
| **Grensesnitt** | RS-485/Modbus via MAX3471 med 10 Ω og TVS (uten bias og terminering), på LPUART1 slik at den vekker MCU-en fra Stop. SDI-12 etter vedlegg A i spesifikasjonen. Begge lytter samtidig, så brukeren slipper å velge. |
| **Strømforbruk** | Ved 25 °C ≈1,2 µA. Ved 65 °C: ≈2,3 µA typ og ≈4,6 µA maks med STM32L07x, og ≈4,3 / 10,5 µA med STM32U073. **Kontinuerlig VIN: ≈70–100 µA totalt med MCU-en i Sleep (usikker, ≈2 mW ved 24 V)**, godt under 1 mA. Med Stop mellom rammene (reserve) ≈27 µA. |
| **Forsyning** | VIN 9–28 V (virker fra ≈7,6 V) med toveis TVS (standoff 28 V) foran polaritetsdioden. Konstantstrømdiode (20 mA), LDO på 6,62 V og lavlekkasjediode lader banken til ≈6,2 V (TPS62842 tåler 6,5 V nominelt). Toppstrømmen fra loggeren er ≤ 23 mA. Tom → full tar ≈0,35 s og påfyll ≈0,02 s ved alle VIN fra 9 til 28 V. En komparator på V_COMM (VIN_DET) melder fra når VIN_P faller under ≈6,65 V, og vekker MCU-en med en gang VIN kommer. |
| **Jord og lyn** | GND bindes til EARTH ved klemmen, og alle linjer klemmes med TVS til samme punkt. Skjermen jordes i begge ender, og loggeren bør ha overspenningsvern. R115 kan tas ut for å teste med flytende GND. |
| **Energilager** | **30 × 47 µF/16 V X5R 1210 ved 6,2 V** gir med STM32L07x ≈96 min ved 25 °C, ≈44 min ved 65 °C typ og ≈14 min i maks-hjørnet. Med U073 er tallene 95 / 25 / 7 min. Det tar ≈500 mm² på baksiden. Målt lekkasje er ≈10× lavere enn antatt i v0.1. |
| **Superkondensator** | Murata DMH (35 mF, 4,5 V, −40…+85 °C, 0,4 mm tykk) gir flere timers drift. Lekkasje, levetid og kaldstart (≈3 s til 2 V) må verifiseres. Den kan kobles til J102 på prototypen. CPH3225A tåler bare −20…+60 °C og passer ikke. |
| **MCU** | **STM32L071/L072 (L0 Cat. 5)** anbefales. Ved 65 °C bruker den ≈2× mindre strøm enn STM32U073 (2,3 mot 4,3 µA typ, 4,6 mot 10,5 µA maks). U0 er bedre på aktiv effektivitet, RAM, periferi, pris og levetid, men det betyr lite her. **Valgt: STM32L071CZT6 med BOR på og 2,0 V-skinne.** Det trengs ingen ekstern vakt, og det koster ≈0,7 µA og ≈11 % effekt. Footprinten holdes U0-kompatibel. Bekreftes med varmetest. |
| **Største ukjente** | (1) MLCC-lekkasje ved 65 °C. 25 °C-verdien er nå målt. (2) MCU-strøm ved 50–65 °C. (3) DMH-lekkasje og levetid, hvis superkondensator vurderes. |
| **Mekanikk og layout** | 4 lag, 51 × 77 mm. Hullene sitter 3,5 mm fra kanten (boss Ø7 mm). Alle SMD-er står på baksiden (≤ 6 mm, mindre ved skruehodene), gruppert etter funksjon: vern ved klemmen, analogdel ved sensorledningene, forsyning, MCU og kommunikasjon nederst. Forsiden har bare rekkeklemme, loddepunkter, testpunkter, TC2030 og to hull for ekstern kondensator. Keep-out bak er anslått og må måles. |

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

De interne ledningene kommer fra hullet øverst i boksen og loddes til en rad punkter øverst
på kortet: GND, WS-BLK, WD-BLK, GRN, WHT og RED.

- GND er ledningen fra potmeterets antistatiske «drain pad». Den går til EARTH GND og
  skal **ikke** kobles til signaljord.
- Spoleledningene er 22 AWG. Potmeterledningene er 28 AWG.

| Mål | Verdi |
|---|---|
| Kort | 51 × 77 mm |
| Monteringshull | 3 × M3 (originalskruer 4-40 × 5/16″), 3,5 mm fra kortkantene |
| Hullsentre (origo øvre venstre hjørne, sett forfra) | (3,5; 3,5), (47,5; 3,5) og (25,5; 73,5) mm. Topphullene får dermed CC 44 mm, som stemmer |
| Boss | Ø7 mm («boss thickness 8 mm» i målefila) |
| Fri høyde bak, mot boksveggen | 6 mm |
| Fri høyde foran, mot lokket | ≈15 mm |
| Hindringer bak | To skruehoder litt under midten (fester boksen), samt ledningshullet med tre skruer øverst i senter |
| Kabelnippel | Nederst i senter, ikke kritisk |

Anslag fra bildet `20261202_160113.jpg` (**må måles før layout**):

- **De to skruehodene** sitter ca. ±8 mm fra senterlinjen, altså x ≈ 17,5 og 33,5 mm. De
  ligger y ≈ 45–50 mm fra overkanten, har diameter ≈6–7 mm og er ≈2–3 mm høye. Lokal fri
  høyde bak blir dermed bare ≈3–4 mm.
- **Ledningshullet og de tre skruene** øverst i senter ligger bak den øvre delen av kortet,
  der ledningene kommer fram. Ledningene er ingen begrensning for plasseringen, men hold
  komponentene lave (SMD) der.

Eksisterende kabel har 5 ledere pluss skjerm (RED, WHT, GRN, BLK, BRN og SHIELD). Det nye
kortet trenger nøyaktig dette: VIN, GND, RS-485 A, RS-485 B, SDI-12 DATA og skjerm/EARTH.
**Eksisterende kabel kan dermed gjenbrukes.**

### 1.3 Krav vi designer mot

| Krav | Verdi | Kommentar |
|---|---|---|
| Temperatur, elektronikk | −40 … +65 °C (endret fra +80 °C) | Varm ende styrer fortsatt energibudsjettet |
| Ekstern forsyning | 9–28 V, enten ≈3 s hvert 10. minutt eller kontinuerlig | 24 V batteribank (maks 28 V) skal fungere |
| Strøm ved kontinuerlig VIN | ≤ 1 mA, helst mye lavere | ≈70–100 µA med MCU-en i Sleep (valgt), ≈27 µA med Stop (reserve). Se 9.2 |
| Drift uten strøm | ≥15 min (krav), anbefaler ≥30 min | 30 min tåler én tapt avspørring |
| Middelstrøm ved sampling | ≤10 µA (krav), mål < 3 µA ved 25 °C | Lavere strøm gir mindre bank |
| Grensesnitt | RS-485/Modbus RTU og SDI-12 | Begge lytter samtidig. Ingen brukervalg |
| Overspenning | TVS-en skal klemme først over 28 V | 16 V ville ikke forenklet noe vesentlig (7.1) |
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
| Stille | §5.1.2: «Calm» når middelvinden er under 1 kt. Retningen kodes da 00 | Loggeren avgjør stille ut fra middelhastigheten. Kortet leverer retning også i svak vind. Propellens egen terskel er 1,0 m/s |
| Variabel vind | §5.1.1: variasjon på 60–180° med fart under 1,5 m/s, eller variasjon over 180° | Rapporteres som min/maks-retning eller flagg (valgfritt) |
| Diskontinuitet | Luftfartsregel (ICAO/METAR), ikke i kapittel 5 | Valgfritt firmwareflagg. Ikke del av første versjon |

> Merk: WMO bind V §2.4.2 sier at kastsampler bør tas minst 4 ganger så ofte som sampler for
> middelverdier. Med telling dekkes dette automatisk, fordi alle middelverdier bygger på de
> samme pulstallene.

---

## 3. Systemarkitektur

![Blokkskjema](img/blokkskjema.png)

Kortet deles i fire spenningsdomener:

1. **VIN, 9–28 V.** Domenet er til stede kortvarig når loggeren spør, eller kontinuerlig. Det
   har inngangsvern og to lineære regulatorer:
   - 5,0 V for kommunikasjonsdelen (V_COMM),
   - en lader for banken (konstantstrømdiode foran en LDO).
   Iq er ≈2,3 µA for 5 V-LDO-en og ≈5 µA for laderen.
2. **V_COMM, 5 V.** Forsyner RS-485-transceiver, SDI-12-driver og 5 V-siden av
   nivåskifterne. Alle delene er valgt for µA-hvilestrøm, slik at kontinuerlig drift
   holder seg langt under 1 mA. Domenet kan ikke lekke fra banken.
3. **V_BANK, ≈2–6,2 V.** MLCC-banken. Den lades via en diode med lav lekkasje, som hindrer
   at banken lades ut bakover når VIN forsvinner.
4. **1,8 V, alltid på.** Leveres av en nanopower-buck fra banken. Domenet forsyner MCU,
   komparator, bias og pulset potmetereksitasjon. Alt i dette domenet teller i
   µA-budsjettet.

Driftsmoduser:

| Modus | Hva skjer |
|---|---|
| **Sampling** (uten VIN) | MCU står i Stop (L0) eller Stop 2 (U0). TLV3691 og LPTIM1 teller propellpulser uten CPU. RTC vekker MCU-en hvert 0,25 s. Den leser telleren og lagrer ett byte i ringbufferen. Hvert sekund måles i tillegg potmeteret, og hvert minutt VDD (VREFINT). |
| **Avspørring** (VIN kortvarig) | V_COMM kommer opp, og VIN-deteksjon gir EXTI-avbrudd. MCU-en regner ut WMO-statistikk (godt under 50 ms). Begge grensesnittene lytter. Laderen fyller banken (≈0,02 s). |
| **Kontinuerlig VIN** | Laderen holder banken full. MCU-en står i Sleep med begge UART-ene på og sampler som normalt. Inngangsstrømmen er ≈70–100 µA (usikker). Reserve: Stop mellom rammene, der LPUART1 vekker på startbit og et SDI-12-break vekker via EXTI (≈27 µA). |
| **Kaldstart** (tom bank) | Banken når 2 V på ≈0,1 s, slik at bucken og MCU-en starter. Full bank er nådd etter ≈0,3 s (30 stk, 25 mA). Kortet svarer, men rapporterer «ingen gyldige data» til bufferen har nok data. |
| **For lang pause** | Når banken faller under ≈2 V, slutter bucken å regulere og MCU-en går i BOR-reset. Data går tapt, og neste avspørring blir en kaldstart. Før dette markerer firmware data som «lav bank» ut fra VDD målt med VREFINT. |

---

## 4. Vindhastighet: frekvensmåling

### 4.1 Metodevalg: frittløpende pulstelling med avlesning hver 0,25 s

Signalet fra spolen gjøres om til pulser i en komparator med hysterese. Pulsene telles av
en **LPTIM med ekstern klokke**, som teller i Stop uten at CPU-en er våken. MCU-en vekkes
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
0,25-s-verdier, men trenger input capture i Stop. Gevinsten for WMO-størrelsene er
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

### 4.3 Analog front-end (valgt: ekstern TLV3691)

```text
  RED  (spole) ──[R1 470k]──┬────────┬─────────────► IN+ ┐
                            │        │                    │ TLV3691 @2,0 V
                         C1 1n C0G   D1 BAV199, antipar.  │ 75 nA, 17 mV hysterese ──► LPTIM1_IN1
                            │        │ (lavlekkasje)      │ push-pull
  WS-BLK (spole) ─[R2 470k]─┴────────┴──┬──────────► IN− ┘
                                        │
  V_BIAS ≈ 1,0 V ───────────────────────┘   (2 × 22 MΩ fra 2,0 V + 100 nF, ≈45 nA)
  ESD: ingen egne deler. R1/R2 (0805, pulsfaste) begrenser 8 kV til ≤ 17 mA inn i D1 og klemmediodene.
  Footprint (DNP) for ekstra hysterese: R fra OUT til IN+.
```

**Bias.** Spolen «henger» på V_BIAS, så begge inngangene ligger midt i forsyningen.
Komparatoren ser bare spolespenningen, uten koblingskondensator.

**Klemming i løkke.** De antiparallelle diodene begrenser differansen til ca. ±0,4 V.
Klemmestrømmen går i løkken spole → R1 → diode → R2, ikke inn i 2,0 V-skinnen. En buck i
PFM kan ikke synke strøm. Ved ±8 V er strømmen ≈8 µA.

**ESD på spolen (rev 0.3).** Spolen er DC-koblet til biasdeleren (11 MΩ) gjennom R2.

- **Hvorfor ikke TVS.** Lekkasjestrømmen I fra en TVS på hver spoleledning går gjennom R2.
  - Den gir en offset på ≈2 · I · 470 kΩ mellom inngangene: ≈9 mV ved 10 nA, mot 17 mV
    hysterese.
  - Den flytter biaspunktet ≈2 · I · 11 MΩ.
  - TVS-lekkasje er typisk noen nA ved 25 °C. Databladmaks er ofte 0,05–1 µA, og lekkasjen
    stiger med temperaturen.
  - Lekkasjen bestemmes av brikken (sperrespenning og areal), ikke av kapslingen.
- **Ingen egne deler.** Sensoren sitter rett ved kortet, så bare ESD ved berøring trengs.
  - R301/R302 på 470 kΩ begrenser en utladning på 8 kV / 150 pF (IEC 61000-4-2) til
    ≤ 17 mA i toppen (8,5 mA ved 4 kV). Den varer noen titalls µs.
  - Strømmen går gjennom D303 (BAV199, to dioder antiparallelt) til C302 (100 nF) og
    klemmediodene i TLV3691.
  - R301/R302 er 0805 av pulsfast type (Panasonic ERJ-P06). 8 kV over en 0805 kan slå over
    en vanlig tykkfilmmotstand. Viser ESD-testen overslag, brukes to 0603 i serie.
  - En kondensator på hver ledning (C306/C307, 47 nF, i et tidligere utkast) ga mer margin,
    men er tatt ut for å redusere BOM. Verifiseres med ESD-test på prototypen.

**Filter.** R1 + R2 og C1 gir f_c ≈ 170 Hz. Signalet blir 80 mV p-p ved 5 Hz, 0,75 V p-p ved
50 Hz og klemt (≈2,5 V p-p) over 170 Hz.

**Margin.** Laveste signal (80 mV p-p ved 5 Hz) møter en hysterese på 17 mV. Offset er
±3 mV typisk og ±15 mV maks. Komparatoren teller ned til ≈0,5 m/s, og propellterskelen er
1,0 m/s. Propagasjonstiden (24–45 µs) er uproblematisk ved 1 kHz.

**LPTIM-konfigurasjon.** To varianter bør testes:

- **CKSEL=1, asynkron ekstern klokke.** Teller stigende flanker uten intern klokke.
- **LSE som kjerneklokke.** Gir digitalt glitchfilter på 2–8 LSE-tick.

Felles for begge:

- Telleren leses to ganger til verdiene er like.
- De første flankene etter at LPTIM aktiveres går tapt, men telleren stoppes aldri.
- Begge MCU-familiene har LPTIM1 som teller eksternt i Stop: på L0 koster det 0,01 µA ved
  100 Hz (DS10685 tabell 41).

**Feildeteksjon.** Ved avspørring kan en test sende en liten strøm gjennom R1/spolen fra en
GPIO og måle med ADC. Brudd gir da full spenning.

### 4.4 Hvorfor ekstern komparator

| | TLV3691 (valgt) | Intern U0 COMP1 (ULP) | Intern L0 COMP1 / COMP2 |
|---|---|---|---|
| Strøm | 75 nA typ / 150 nA maks (200 nA over temperatur) | 400 / 600 nA | 160 / 260 nA, eller 0,5 / 2 µA (COMP2 slow) |
| Hysterese | 17 mV innebygd | Valgbar 8/15/27 mV | **Ingen** |
| Offset maks | ±15 mV | ±20 mV | ±10 mV (COMP1) / ±20 mV (COMP2) |

- **Fungerer med begge MCU-familier.** L0-komparatorene mangler hysterese.
- **Lavest strøm.**
- **Skilt fra CPU-ens forsyningsstøy.**

Prisen er én SC70-5 og at komparatorutgangen må rutes til en LPTIM1_IN1-pinne.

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
  - STM32L071 i LQFP48 har ingen VREF+-pinne, fordi VREF+ er koblet til VDDA internt.
    Eksitasjonen kan derfor ikke brukes som ADC-referanse, og de to kanalene måles etter
    hverandre.
- **Kildeimpedans og tidskonstant.**
  - Wiperen har opptil ≈3 kΩ (R_pot/4). Den 1 kΩ seriemotstanden ligger på originalkortet
    som R1 og følger altså ikke med sensoren. Vi legger inn vår egen. I sum gir det opptil
    ≈4–5 kΩ.
  - Med 1 nF C0G på ADC-inngangen blir τ ≈ 5 µs. Det gir 12-bits innsvingning på ≈45 µs.
    Det er hele oppvarmingstiden: eksitasjonen slås på, og ADC-en starter etter ≈50 µs.
  - **Hvorfor C0G.**
    - Lav dielektrisk absorpsjon (X7R ≈2,5 %). Spenningen kryper derfor ikke etter at
      eksitasjonen er slått på.
    - Ingen piezoeffekt fra mastvibrasjon.
    - Stabil kapasitans for ladningsdelingen med ADC-ens samplekondensator.
    - Ved 1 nF koster C0G det samme som X7R.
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
  kan da rettes inn i programvaren i stedet for ved å vri på sokkelen. Se
  [kommunikasjon.md](kommunikasjon.md), kapittel 4 og 5.
- **Slitasje.** Et slitt potmeter gir støy. Firmware kan bruke median eller
  plausibilitetstest over 3 sampler, og flagge sprang som er større enn mekanisk mulig.
- **Feildeteksjon.**
  - V_EXC ≈ 0 under puls betyr kortslutning eller brudd i WHT.
  - V_SIG følger forladingen i hele omdreiningen betyr at GRN er brutt.

---

## 6. Digitale grensesnitt

### 6.1 Prinsipp: begge lytter, ingen brukervalg

- **Separate klemmer.** RS-485 (A/B) og SDI-12 (DATA) har hver sine klemmer, med felles VIN
  og GND.
- **Begge mottakerne er aktive** når V_COMM er oppe. Kortet svarer på det grensesnittet
  forespørselen kom på.
- **Lav hvilestrøm.** Ved kontinuerlig VIN står alle kommunikasjonskretsene på hele tiden,
  derfor er alle valgt for µA-hvilestrøm.
- **Ingen lekkasje fra 2,0 V-skinnen.** 2,0 V-siden av nivåskifterne forsynes fra en
  GPIO-styrt «VIO_COMM», som bare er på når V_COMM er oppe. Dermed lekker ingenting fra
  2,0 V-skinnen inn i et spenningsløst 5 V-domene.

### 6.2 RS-485 og Modbus RTU

Kravet om ≤ 1 mA ved kontinuerlig forsyning endrer transceivervalget, fordi mottakeren må
stå på hele tiden.

| Transceiver | Strøm med mottaker på | Bussvern | Merknad |
|---|---|---|---|
| **ADI MAX3471** (anbefalt) | 1,6 µA typ (3,6 V) | Ikke feiltålende. Bare ekstern TVS, se under | 2,5–5,5 V. Maks 64 kbit/s, nok for 9600–38 400 baud. Halv dupleks, µMAX-8. I produksjon |
| MAX487E-klassen | ≈120 µA | ±15 kV ESD (E-versjon) | Innenfor 1 mA, men 75× mer |
| THVD2410V (v0.1) | 1,6–1,8 mA | ±70 V, IEC ±15 kV | For høy strøm ved kontinuerlig VIN. Fortsatt godt valg hvis bare avspørring brukes |

**Vern (v0.8):**

- 10 Ω 0603 i A og B (R408/R409), mellom klemmen og SM712 (D401).
  - Surgestrømmen går gjennom motstanden og inn i SM712. Motstanden tar en del av
    spenningen og må være pulsfast (for eksempel Panasonic ERJ-PA3).
  - Under sending gir 10 Ω bare ≈0,6 V fall ved 60 mA.
  - PTC-ene (F401/F402) er fjernet. De beskyttet uansett ikke SM712 mot et stivt batteri.
- TVS av SM712-klassen (−7/+12 V standoff) som passer RS-485-felles modus. Den tar ESD og
  surge.
- **12 V på A eller B** gir ingen strøm, fordi SM712 først leder ved ≈13,3 V.
- **VIN (≤ 24 V) på A eller B tåles ikke.**
  - SM712 leder og klemmer A/B ved ≈13–15 V, omtrent ved MAX3471s absolutte maks.
  - Strømmen blir ≈(24 − 14 V) / 10 Ω ≈ 1 A, altså ≈10 W i 0603-motstanden.
  - Motstanden brenner av og virker som sikring, eller SM712 svikter som kortslutning først.
  - Kortet må repareres (R408/R409 og kanskje D401), men resten av kortet er skjermet.
- **Full feiltoleranse** krever en feiltålende transceiver (THVD2410V, ±70 V), som bruker for
  mye strøm ved kontinuerlig VIN, eller en TBU (Bourns TBU-CA) i stedet for 10 Ω.

**Logikk:** MAX3471 kjører på V_COMM, med TXU0304 som nivåskifter: 3 kanaler A→B (DI, DE,
/RE) og 1 kanal B→A (RO).

**MCU-side:**

- **LPUART1 for RS-485.** Det er den eneste UART-en på U0 som kan vekke fra Stop 2, og L0 har nøyaktig én LPUART som vekker fra Stop.
  Med HSI16 som kjerneklokke vekker LPUART1 på startbit og tar imot første byte. Vekketiden
  er ≈12 µs, mot 52 µs bittid ved 19 200 baud.
- **Rammeslutt.** LPUART har ikke «receiver timeout», så 3,5 tegn finnes med IDLE og en timer.
- **Valgt med VIN: Sleep.** MCU-en står i Sleep så lenge VIN er der og tar imot med DMA og
  IDLE. Det er enklest og virker ved alle baudrater. MCU-en trekker ≈0,1–0,2 mA (usikker),
  som gir ≈70–100 µA på VIN, godt under 1 mA. Stop mellom rammene med vekking på startbit er
  reserve (≈27 µA). Se [firmware.md](firmware.md), kapittel 8.

**Terminering og failsafe (rev 0.2):**

- Ingen terminering på kortet. Ved ≤ 38 400 baud og korte kabler trengs den normalt ikke,
  og en loddebro er upraktisk i felt. Trengs terminering, settes den i masteren.
- Ingen bias-motstander. MAX3471 har «true fail-safe»-mottaker, så 0 V mellom A og B leses
  som hvile (høy).
- 10 kΩ over A–B (R401) holder differansen på 0 V når bussen ikke er koblet til, så
  mottakeren ikke plukker opp støy. 10 kΩ er valgt framfor 1 kΩ fordi den nesten ikke
  belaster masterens bias. 32 slike noder gir ≈310 Ω parallelt.

**Firmware:** 19200 8E1 og adresse 1. Adresse og baud (4800–115 200) kan endres, paritet er
fast. MAX3471 er bare spesifisert til 64 kbit/s, så 115 200 baud krever en annen transceiver.
Se [kommunikasjon.md](kommunikasjon.md).

### 6.3 SDI-12 (spesifikasjon v1.4)

| Krav | Verdi |
|---|---|
| Nivåer | Marking (1): −0,5…1,0 V. Spacing (0): 3,5…5,5 V. Negativ logikk. Slew ≤ 1,5 V/µs |
| Kildemotstand når sensoren sender | > 1 kΩ og < 2 kΩ |
| Motstand til jord når den ikke sender | 160–360 kΩ, også i standby og uten strøm |
| Timing | Break ≥ 12 ms (< 6,5 ms ignoreres). 8,33 ms marking. Svar innen 15 ms. Vekking innen 100 ms etter break |
| Format | 1200 baud, 7 databit, even parity, 1 stoppbit |
| Forsyning | 9,6–16 V ved inntil 0,5 A total sensorlast |

Krets etter vedlegg A i spesifikasjonen, tilpasset kortvarig feilkobling til ±24 V:

```text
 MCU USART2_TX (TXINV) ─► TXU0101 (A: VIO_COMM, B: V_COMM 5 V, OE fra MCU)
                          └─► 510 Ω ─┬──────── 1 kΩ (1210, 0,5 W) ───┬──► SDI-12 DATA
                                     │                                │
                     7,5 V zener ────┤                     TVS ±28 V (SMAJ28CA)
                     220 kΩ til GND ─┤
                     3,3–6,8 nF ─────┤
 MCU USART2_RX (RXINV) ◄─ TXU0101 (A: V_COMM, B: VIO_COMM) ◄─ 10 kΩ ─┘   (+ EXTI på RX for break)
```

- **Kildemotstand og slew.** Kildemotstanden blir 1,51 kΩ. Juster kondensatoren slik at slew
  målt på linjen blir ≤ 1,5 V/µs.
- **Motstand til jord.** 220 kΩ ligger innenfor 160–360 kΩ og er der alltid.
- **Feilkobling til +24 V.** Det gir ≈16,5 mA gjennom ytre 1 kΩ (≈0,27 W) og zeneren
  (≈0,12 W). Ytre TVS har standoff 28 V, så den leder ikke.
- **Omvendt feilkobling (−24 V).**
  - D403 er toveis (SMAJ28CA) og leder ikke.
  - D402 leder i lederetning, og R406 tar ≈23 mA, eller ≈0,54 W. Det er litt over 0,5 W
    for 1210, men tåles kortvarig.
  - En enveis TVS ville ledet i lederetning og kortsluttet kilden direkte, uten motstand.
- **Kontinuerlig drift.** Et break vekker MCU-en via EXTI på RX-pinnen. USART2 er klar lenge
  før kommandoen, som kommer tidligst 8,33 ms etter break.

### 6.4 VIN-deteksjon

**Problemet med bare PG (rev 0.3).**

- PG på U101 faller først når V_COMM er under ≈4,5 V, altså ved VIN_P ≈4,6 V.
- Har loggerens utgang litt kapasitans, synker VIN sakte. MCU-en står da aktiv og tapper
  banken lenge før den merker noe.
- Laderen slutter å dekke lasten allerede ved VIN ≈7,3 V, se 7.1. Det er der deteksjonen må
  slå til.

**Kretsen (rev 0.4): én komparator på V_COMM.**

U104 er en TLV3691, samme del som U301. Den forsynes fra V_COMM og sammenligner en deling av
VIN_P med en referanse fra V_COMM. Utgangen er push-pull og deles ned til ≈2,0 V for PA0.

| Ref. | Verdi | Funksjon |
|---|---|---|
| R112 / R113 | 2,2 MΩ / 470 kΩ fra VIN_P (R113 i 0805, samme del som R301/R302) | Deler VIN_P ned til + inngangen (≈× 0,18) |
| C142 | 1 nF C0G (samme del som C301) | Filter på + inngangen, τ = 0,39 ms |
| R114 | 22 MΩ fra utgangen til + inngangen, **DNP** | Valgfri ekstra hysterese, 5 V × 2,2 MΩ / 22 MΩ ≈ 0,5 V på VIN_P |
| R116 / R117 | 2,2 MΩ / 680 kΩ fra V_COMM | Referanse 1,18 V på − inngangen |
| C143 | 100 nF | Avkobling av U104 |
| R101 / R102 | 1 MΩ / 680 kΩ | Deler utgangen (VIN_OK, 5 V) ned til VIN_DET ≈2,0 V |

- **Terskler på VIN_P.** VIN_P ligger 0,2–0,45 V under VIN (SS16, fra µA til 20 mA og kulde).
  - Nominelt går VIN_DET høy over 6,75 V og lav under 6,65 V.
  - Hysteresen er bare den interne i TLV3691 (17 mV, ≈0,1 V på VIN_P). R114 (22 MΩ) er DNP og
    kan monteres hvis det trengs mer. Den gir 0,5 V ekstra og hever stigende terskel.
  - Spredning med 1 % motstander, Vos ±22 mV og hysterese 9–25 mV:
    - Monte Carlo (3σ, med temperaturdrift): stigende 6,55–6,95 V, fallende 6,45–6,85 V.
    - Verste fall med alle toleranser i samme retning: stigende 6,4–7,1 V, fallende 6,3–7,0 V.
  - Referansen følger V_COMM, og + inngangen følger VIN_P, så tersklene avhenger ikke av
    LDO-ens toleranse.
- **Laveste VIN.**
  - VIN_DET går lav senest ved VIN ≈6,5 V (6,3 V + 0,2 V i verste fall).
  - VIN_DET er sikkert høy fra VIN ≈7,6 V (7,1 V + 0,45 V i verste fall). Kortet kan derfor
    oppgis for VIN fra ≈7,6 V, mot 9 V før. Statistisk (3σ) holder ≈7,4 V.
  - Med 0,1 % på R112, R113, R116 og R117 (og R113 justert til ≈487 kΩ) krymper vinduet til
    ≈6,3–6,65 V på VIN_P. Da holder VIN ≈7,1 V også i verste fall.
  - Mellom VIN ≈6,5 og 7,3 V klarer ikke laderen å holde banken på 6,2 V, se 7.1. Banken blir
    stående lavere, ≈5,5 V ved VIN 6,5 V, og alt virker fortsatt. V_COMM holder 5 V til VIN_P
    ≈5,5–6 V.
- **Falske flanker.** Med ≈0,1 V hysterese kan VIN_DET gi noen ekstra flanker når VIN ligger
  rundt terskelen og har rippel. Det er ufarlig. Firmware bør kreve et stabilt nivå i noen ms
  før kommunikasjonsdelen slås av.
- **+ inngangen over V_COMM.** Ved VIN_P 28 V er + inngangen 4,9 V, og ved en surge på ≈45 V
  blir den ≈7,9 V. TLV3691 er laget for å unngå faseinvertering når inngangene går over
  forsyningen, og R112 begrenser strømmen i klemmedioden til ≈20 µA.
- **Reaksjonstid.** Filteret har τ = 0,39 ms, og komparatoren ≈30 µs.
  - Når VIN kommer, går VIN_DET høy 0,3–0,6 ms etter at VIN_P er oppe (12 V og 9 V), og EXTI
    vekker MCU-en med en gang.
  - Flanken kommer først når VIN_P er over terskelen, så firmware trenger ingen ADC-måling for å
    bekrefte den. MCU-en kan svare på avspørringen med en gang.
- **Ingen puls ved oppstart.** Referansen følger V_COMM uten filter, mens + inngangen ligger
  lavere (× 0,18 mot × 0,24) og er filtrert av C142. Utgangen holder seg derfor lav til VIN_P
  er over terskelen. Under ≈0,9 V V_COMM er TLV3691 udefinert, men utgangen kan ikke komme
  over V_COMM, og VIN_DET blir < 0,4 V.
- **Når VIN forsvinner.** V_COMM faller, utgangen går lav, og R102 holder PA0 lav. VIN_DET er
  dermed lav både når VIN er under terskelen og når den er helt borte.
- **Strøm.** Alt kommer fra VIN: 8,0 µA ved 9 V, 9,2 µA ved 12 V, 13,7 µA ved 24 V og 15,2 µA
  ved 28 V. Mesteparten går i inngangsdeleren (8,9 µA ved 24 V). +2V0 og banken leverer
  ingenting, fordi D103 sperrer og VIN_DET drives av komparatoren.
- **Hvorfor push-pull og deler, ikke open drain.**
  - Med open drain må pull-up-en gå til +2V0. Skal VIN_DET være lav når VIN er borte
    (komparatoren uten forsyning), må signalet være aktivt lavt. Da trekker pull-up-en strøm
    fra +2V0 hele tiden VIN er der.
  - En komparator uten forsyning har ESD-dioder fra utgangen til VCC. En pull-up til +2V0
    kunne da mate V_COMM bakover når VIN er borte.
  - Push-pull fra V_COMM inn i R101/R102 gir null strøm fra +2V0 i begge tilstander. Når VIN er
    borte, er hele kretsen på 0 V.
  - Høynivået er 1,98–2,07 V, innenfor VDD + 0,3 V. Står MCU-en uten forsyning (kaldstart) med
    VIN_DET høy, begrenser R101/R102 strømmen inn i pinnen til ≤ 5 µA.
- **Hvorfor ikke ADC eller transistor.**
  - Et utkast til rev 0.4 målte VIN med ADC (VIN_SENSE) og vekket med PG (VIN_DET). Det ga to
    signaler som kunne være uenige, og ADC-en måtte leses ved hver RTC-vekking (≤ 0,25 s
    reaksjonstid i Stop).
  - Med en transistor som terskel flytter V_BE (≈−2 mV/°C) terskelen fra ≈6,4 til ≈9,3 V over
    −40…+65 °C. TLV3691 har Vos ≤ ±22 mV over temperatur, som gir ±0,13 V på VIN_P.
- **VIN_SENSE (DNP).** R110/R111 (10 MΩ / 680 kΩ) og C141 (100 nF) fra VIN_P til PA7
  (ADC_IN7) er beholdt som DNP. Monteres de, kan firmware måle VIN for diagnostikk
  (VIN_P = 15,7 × Vadc). De trekker 2,2 µA ved 24 V. Deteksjonen trenger dem ikke.
- **Firmware.** EXTI på PA0, begge flanker.
  - Stigende flanke: slå på VIO_COMM, UART-ene og RS-485-mottakeren, og svar på avspørringen.
  - Fallende flanke: slå av kommunikasjonsdelen og gå over til bankdrift.
  - Stå i Sleep så lenge VIN er der, og i Stop uten VIN. Se [firmware.md](firmware.md),
    kapittel 8.

---

## 7. Strømforsyning og energilager

### 7.1 Inngang, lader og kommunikasjonsforsyning

```text
VIN ─┬─ SS16 ─ FB101 ─┬─ LDO 5,0 V, 65 V, Iq ≈2,3 µA (ICW1261) ────────────────────────► V_COMM
     │                  ├─ 2,2 MΩ / 470 kΩ ─ komparator U104 (på V_COMM) ────────────────► VIN_DET (PA0, EXTI)
     │                  └─ CCR 20 mA (NSI45020A) ─ LDO 6,62 V (TPS7A1601A) ─ BAV199 ─────► V_BANK ≈ 6,2 V
     └─ TVS SMAJ28CA (toveis) til GND (leder fra ≥ 31 V og klemmer ≈±45 V)
```

**28 V koster nesten ingenting.**

- LDO-ene tåler 60–65 V (ICW1261 65 V, TPS7A1601A 60 V).
- SMAJ28CA har standoff 28 V, begynner å lede ved ≥ 31 V og klemmer ≈45 V ved full surge.
  Alt bak tåler 60 V, unntatt CCR-en (45 V, se under).
- Lades 24 V-batteriet med 28,8–29,4 V, bør SMAJ30CA brukes.
- 16 V-klemming ville ikke forenklet noe og anbefales ikke.
- PTC-en (F101) er fjernet. Feil tilkobling er høyst 24 V og kortvarig, og den toveis
  TVS-en leder ikke ved det.

**5 V-LDO (rev 0.4): ICW1261A50S3GQ1.**

- 65 V absolutt maks og 2,2–60 V drift, så den tåler TVS-klemmingen (≈45 V) med margin.
- Iq 2,3 µA typ (3 µA maks), 150 mA, ±2 %, AEC-Q100 grad 1, SOT-223.
- Koster ≈0,36 $ hos LCSC mot ≈4,9 $ for TPS7A1650. Finnes ikke hos DigiKey.
- **Andrekilde:** Microchip MCP1792T-5002H/DB passer på samme footprint (1 VIN, 2 GND, 3 VOUT,
  tab GND) og finnes hos DigiKey. Den tåler 70 V, men Iq er 25 µA, som gir ≈23 µA mer ved
  kontinuerlig VIN.
- **C101.** ICW1261 krever ≥ 2,2 µF på inngangen. En 1 µF 50 V 1206 har mye mindre igjen ved
  28 V, så C101 er nå 4,7 µF 50 V X7R 1210.
- **Varme.** Sending på en terminert buss (≈60 mA) ved 28 V gir ≈1,4 W i LDO-en, men bare i
  noen ms. Ved 1 % sendetid blir snittet ≈14 mW.
- **Lader-LDO-en** er nå TPS7A1601A. Den har samme data som TPS7A1601, bedre EN-oppførsel og mer
  på lager. TPS7A1601DGNR passer på samme plass.

**Toveis TVS foran polaritetsdioden (v0.8).**

- D102 er SMAJ28CA (toveis, 400 W, SMA) og sitter rett på klemmen, foran SS16.
- **Omvendt tilkoblet forsyning (≤ 24 V):** TVS-en leder ikke, fordi den er toveis. SS16
  sperrer, og kortet trekker ingen strøm.
- **Negative surger** klemmes til ≈−45 V. Er VIN_P på 24 V samtidig, ser SS16 opptil
  ≈69 V i sperreretning, mer enn 60 V. Med en enveis TVS (rev 0.4) var det ≈25 V.
  - En 100 V Schottky i SMA (for eksempel SS110) på samme puter fjerner problemet.
  - Ellers må det surgetestes. Se 13.
- Trengs mer margin, er SMBJ28CA (600 W) neste steg, men den krever SMB-puter.

**Konstantstrømdiode foran LDO-en (rev 0.4).**

onsemi NSI45020AT1G er en strømregulator med to bein (CCR) i SOD-123. Den holder
20 mA ±15 % fra ≈1,8 V over seg og opp til 45 V. Til og med v0.7 var det NSIC2020JBT3G
(120 V, SMB). Tabellen under er regnet med kurven til NSIC2020JB.

- Under knekket oppfører den seg omtrent som en motstand på ≈50 Ω: 0,5 V gir ≈10 mA, og 1 V
  gir ≈15 mA. Den gir derfor minst like mye strøm som 1 kΩ ved alle VIN, og mye mer ved lav
  VIN.
- LDO-en bestemmer fortsatt sluttspenningen.

For 30 × 47 µF/16 V til 6,1 V, med 0,5 mA last (`calc/capbank.py`, `table_charging_vin_ccr`,
NSIC2020JB-kurven):

| VIN | Maks effekt i CCR | Strøm ved 6,1 V | Kaldstart 0 → 2 V | Tom → full (6,1 V), Ireg 23 / 20 / 17 mA | Påfyll 5,5 → 6,1 V |
|---:|---:|---:|---:|---:|---:|
| 9 V | 0,13 W | 17,8 mA | 0,15 s | 0,31 / 0,36 / 0,43 s | 0,02 s |
| 12 V | 0,20 W | 19,4 mA | 0,14 s | 0,30 / 0,35 / 0,41 s | 0,02 s |
| 24 V | 0,47 W | 20 mA | 0,14 s | 0,30 / 0,35 / 0,41 s | 0,02 s |
| 28 V | 0,57 W | 20 mA | 0,14 s | 0,30 / 0,35 / 0,41 s | 0,02 s |

- **Full bank ned til VIN ≈7,2–7,3 V** med 0,5–3 mA last. Under det blir banken stående
  lavere (≈5,5 V ved VIN 6,5 V), og alt virker fortsatt. VIN_DET går lav mellom VIN ≈6,5 og
  7,4 V, se 6.4.
- **NSI45020A i stedet for NSIC2020JB (v0.8).** Den er mye mindre og billigere
  (0,10–0,21 $ mot 0,44–0,56 $). Ulempene:
  - **Spenning.** Den tåler 45 V, og TVS-en klemmer til opptil ≈45 V ved full surge.
    - CCR-en ser VIN_P minus spenningen på C105.
    - Med full bank leverer CCR-en bare µA, og C105 ligger nær VIN_P. Da ser den nesten
      ingenting.
    - Mens banken lades, ligger C105 på ≈7 V, og CCR-en ser ≤ ≈38 V.
    - Bare de første ≈0,1 ms av en kaldstart, før C105 er ladet, kan den se ≈44 V.
  - **Kortsluttet bank** (for eksempel en sprukket MLCC) gir ≈0,54 W kontinuerlig ved 28 V.
    - SOD-123 tåler 142–315 mW ved 65 °C og ville nådd TJ ≈211 °C.
    - Kortet trekker da 20 mA til CCR-en svikter.
    - Kaldstarten (≈0,5 W i ≈0,2 s) klarer den (TJ ≈112 °C).
  - **Knekken er mykere:** 85 % strøm ved 1,8 V mot 1,45 V. Banken holdes full ned til
    ≈0,35 V høyere VIN enn i tabellen.
- **Kobber.** Gi D105 mest mulig kobber, helst ≥ 300 mm² (1 oz) med termiske vias til et
  plan. Det er den eneste delen på kortet som blir varm, og bare ved kaldstart eller feil.
- **Temperatur.** Strømmen stiger ≈3 mA ved −40 °C og faller tilsvarende i varme. Det påvirker
  bare ladetiden.
- **Toppstrøm fra loggeren:** ≤ 23 mA ved alle VIN, mot ≤ 27 mA med motstanden.
- **Reserve.** R103 (1 kΩ 0805, DNP) står parallelt med D105. Monter én av dem. 0805 holder
  bare for test ved VIN ≤ 12 V (≤ 9 mA, ≤ 76 mW). Tabellen nedenfor gjelder motstanden.
- **Presisjon.** Sluttspenningen bestemmes av LDO-en og diodefallet, ikke av CCR-en.
  - TPS7A1601A har VREF 1,194 V (1,169–1,217 V). 1 MΩ / 220 kΩ gir 6,62 V.
  - D103 (den ene dioden i BAV199, samme brikke som BAS116) faller ≈0,25–0,5 V ved µA–mA,
    med −2 mV/°C.
  - Banken blir ≈6,05–6,3 V over −40…+65 °C. Det holder seg under TPS62842s anbefalte
    maks på 6,5 V (absolutt maks 7 V).
- **Er 6,5 V greit?** Ja, men design for 6,2 V nominelt.
  - Banken er flere mF, så spisser når ikke bucken. Transienter fra VIN stoppes av TVS,
    CCR og LDO.
  - Energi per 47 µF/16 V-del: 0,43 mJ ved 5,5 V, 0,53 mJ ved 6,2 V (+23 %) og 0,56 mJ ved
    6,4 V (+30 %).
- **Plassering.** CCR-en står foran lader-LDO-en, ikke foran V_COMM. Da stjeler ikke
  RS-485-sending ladestrøm.
- **Kontinuerlig VIN.** Ladekjeden trekker bare LDO-Iq og vedlikeholdsstrøm til banken,
  se kapittel 9.

**Motstandsalternativet: R103, 1 kΩ foran LDO-en (rev 0.3).** Samme lastforhold
(`table_charging_vin_r`):

| VIN | Toppstrøm | Strøm ved 6,1 V | Kaldstart 0 → 2 V | Tom → full (6,1 V) | Påfyll 5,5 → 6,1 V |
|---:|---:|---:|---:|---:|---:|
| 9 V | 5,7 mA | 1,9 mA | 0,54 s | 1,8 s | 0,27 s |
| 12 V | 8,7 mA | 4,9 mA | 0,34 s | 0,97 s | 0,09 s |
| 24 V | 21 mA | 17 mA | 0,14 s | 0,35 s | 0,03 s |
| 28 V | 25 mA | 21 mA | 0,11 s | 0,29 s | 0,02 s |

Motstanden virker ned til ≈7,6 V og tar ≤ 0,73 W ved 28 V. Det tåler ikke 0805-utgaven, som
bare er for test ved VIN ≤ 12 V.

**Motstand etter LDO-en i stedet (vurdert i rev 0.3).**

- Da blir ladetiden uavhengig av VIN, men den blir lengre overalt.
- Drivspenningen er bare ≈6,0 V − V_BANK i stedet for VIN − V_BANK.
- Laststrømmen under avspørring går også gjennom motstanden.

Tall fra `calc/capbank.py` (`charge_time_r`), med 30 × 47 µF/16 V og 0,5 mA last:

| Motstand | Sluttspenning ved 0,5 mA | Toppstrøm | LDO-effekt ved 28 V | 0 → 5,4 V | 5,0 → 5,4 V |
|---|---:|---:|---:|---:|---:|
| 1 kΩ etter LDO | 5,49 V | 6 mA | 0,13 W | 3,9 s | 1,35 s |
| 470 Ω etter LDO | 5,75 V | 13 mA | 0,27 W | 1,3 s | 0,28 s |
| 220 Ω etter LDO | 5,88 V | 27 mA | 0,58 W | 0,56 s | 0,11 s |
| 1 kΩ foran LDO (rev 0.3), 9 V / 28 V | 6,1 V | 6 / 27 mA | ≈0 | 1,5 / 0,27 s | 0,14 / 0,02 s |

- For å slå dagens løsning ved 9 V trengs ≈220 Ω etter LDO-en.
- Da blir toppstrømmen 27 mA ved alle VIN, og varmen havner i LDO-en (MSOP-8) i stedet for
  i en 2512-motstand.
- Rev 0.4 bruker i stedet konstantstrøm foran LDO-en (over). Den gir ≈20 mA ved alle VIN,
  uten at varmen havner i LDO-en.

**Myk start via FB?**

- En kondensator fra OUT til FB (over R104) gir myk start med τ = R104 · C.
- Rampen er eksponentiell, så den virker som en motstand etter LDO-en: lavere topp, men
  tregere slutt.
- Den virker bare ved oppstart.
- CCR-en begrenser allerede toppstrømmen til ≤ 23 mA. Myk start er derfor ikke tatt med.

Sammenligningen fra v0.2, med motstand etter LDO-en og konstantstrøm, for referanse:

| Lademetode | Toppstrøm fra VIN | Kaldstart 0 → 2 V | Tom → full (6,1 V) | Påfyll 5,5 → 6,1 V |
|---|---:|---:|---:|---:|
| Motstand 68 Ω | 92 mA | 0,04 s | 0,24 s | 0,09 s |
| Motstand 100 Ω | 62 mA | 0,05 s | 0,36 s | 0,14 s |
| **Konstantstrøm 20 mA** | **20 mA** | 0,14 s | 0,35 s | **0,02 s** |
| Konstantstrøm 30 mA | 30 mA | 0,09 s | 0,23 s | 0,01 s |

### 7.2 Omformer fra bank til 1,8 V

| Alternativ | Iq | Virkningsgrad til 1,8 V | Vurdering |
|---|---|---|---|
| **TPS62840 buck** (anbefalt) | 60 nA typ (≈0,15 µA ved 65 °C) | 77 % @ 1 µA, 86,5 % @ 10 µA (5 V inn) | Best. VIN 1,8–6,5 V |
| TPS7A02 LDO | 25 nA | 1,8/V_bank | ≈25 % kortere drift enn bucken ved 5–6 V |
| Direkte, uten regulator (≤ 3,6 V) | 0 | (MCU-strøm ≈ konstant) | Bare halve spenningssvinget. ≈2× kortere drift |
| LTC3388 (Vin 2,7–20 V) | 720 nA | | Iq spiser gevinsten av høy bankspenning |

TPS62842DGR (rev 0.3):

- Samme familie og datablad som TPS62840 (SLVSEC6D), med samme Iq. Beregningene som nevner
  TPS62840, gjelder derfor også TPS62842.
- VSET = 909 Ω gir 2,0 V (GND gir 1,8 V). Verdien leses bare ved oppstart.
- MODE settes lav.
- **STOP-pinnen er ikke en lavstrømsmodus** (70 µA).
- **Kapsling.** TPS62840 (1,8–3,3 V) finnes bare i SON-8 1,5 × 2 mm (DLC) og WCSP, som er
  vanskelig å lodde for hånd.
  - HVSSOP-8 (DGR) finnes bare som TPS62841 (0,8–1,55 V) og TPS62842 (1,8 / 2,0 / 2,2 /
    2,4–3,6 V), se SLVSEC6D tabell 1.
  - Skjemaet bruker derfor TPS62842DGR på 2,0 V. 1,8 V ville ligget rett på grensen for L0
    med BOR på, og 1,9 V finnes ikke.
  - Termisk pute: et via på ≈1 mm under puten lar den loddes fra baksiden.
- **1,8 V etter oppstart?** VSET leses bare under oppstart (R2D-omformeren slås deretter av).
  - Å trekke VSET til GND etter oppstart endrer ingenting.
  - 1,8 V ville også ligge rett på grensen for L0 med BOR på.
  - Gevinsten ville uansett vært ≈5 %.

### 7.3 MLCC-banken: spenning, merkespenning og størrelse

`calc/capbank.py` integrerer reelle DC-bias-kurver (Murata og Samsung, 25 °C) ned til
1,95 V, med last, omformer og lekkasje (7.4) i tre hjørner.

![DC-bias](img/mlcc_dcbias.png)

![Energi per del](img/mlcc_energi_per_del.png)

Ved banktopp 6,2 V med TPS62840 og STM32U073. N er antall kondensatorer som trengs:

| Kondensator | E per stk | Lekkasje per stk 25/65 °C | N 15 min, 25 °C | N 30 min, 25 °C | N 15 min, 65 °C typ | N 30 min, 65 °C typ | N 15 min, 65 °C maks | Areal for N 30 min, 65 °C |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 100 µF 6,3 V X5R 1206 *ved 5,5 V* | 0,60 mJ | 4 / 42 nA | 5 | 9 | 18 | 39 | 155 | 480 mm² |
| 220 µF 6,3 V X5R 1210 *ved 5,5 V* | 1,19 mJ | 9 / 92 nA | 3 | 5 | 9 | 21 | 90 | 342 mm² |
| **100 µF 10 V X5R 1210** (GRM32ER61A107ME20) | 0,91 mJ | 2,4 / 24 nA | 3 | 6 | 11 | 23 | 54 | 375 mm² |
| 47 µF 10 V X5R 1206 (GRM31CR61A476ME15) | 0,37 mJ | 1,1 / 11 nA | 7 | 14 | 28 | 58 | 140 | 713 mm² |
| **47 µF 16 V X5R 1210** (CL32A476MOJNNNE) | 0,53 mJ | 0,4 / 4 nA | 5 | 10 | 19 | **37** | 67 | 603 mm² |
| 47 µF 16 V X5R 1206 (GRM31CR61C476ME44) | 0,49 mJ | 0,4 / 4 nA | 6 | 11 | 20 | 41 | 73 | 504 mm² |
| 22 µF 25 V X7R 1210 (GRM32ER71E226KE15) | 0,32 mJ | 0,1 / 1 nA | 8 | 16 | 30 | 60 | 98 | 978 mm² |
| 22 µF 10 V X5R 0805 (GRM21BR61A226ME44) | 0,21 mJ | 0,5 / 5 nA | 13 | 25 | 48 | 101 | 233 | 778 mm² |
| 10 µF 10 V X5R 0603 (GRM188R61A106ME69) | 0,06 mJ | 0,2 / 2 nA | 40 | 79 | 156 | 330 | 846 | 1551 mm² |

6,3 V-delene er vist ved 5,5 V, fordi 6,2 V er 98 % av merkespenningen og frarådes.

![Drift vs. antall](img/holdup_vs_antall.png)

**Svar på spørsmålene i kravgrunnlaget:**

1. **Bankspenning.** 6,2 V gir 23 % mer energi enn 5,5 V og holder seg innenfor TPS62840.
2. **6,3 V, 10 V eller 16 V?**
   - **16 V** (eller 10 V) i 1206/1210.
   - 6,3 V-deler kan ikke lades til 6,2 V. De har dessuten lite kapasitans igjen og høyere
     lekkasje.
   - 10 V-deler gir mest energi per stykk.
   - 16 V-deler er mest robuste hvis lekkasjen ved 65 °C viser seg å være høyere enn målt
     ved 25 °C.
3. **Mange små eller få store?**
   - Energi per mm² og per krone ligger innen ca. 2× for 0805–1210.
   - Lekkasje følger kapasitans og **feltstyrke**, ikke antall. Mange små deler lekker ikke
     mer, men små høy-CV-deler har tynnere lag og høyere felt.
   - **1206/1210 er det beste kompromisset.** Unngå 1812 og større på grunn av sprekkfare.
4. **Pris.** Per mJ ligger alle størrelser på ca. 1–3 mJ/USD. Prisene i `mlcc_parts.py` er
   grove anslag, så legg inn reelle tilbud og kjør skriptet på nytt.
5. **Leverandørforskjell.** «Samme» verdi kan variere 2×. Dimensjoner etter kurven for eksakt
   MPN.
6. **Temperatur og aldring.**
   - Under bias er kapasitansendringen −5…+5 % ved 85 °C og −8…−17 % ved −40…−55 °C.
   - X5R eldes 1–6 %/dekade-time.

**Forslag:**

- **30 × 47 µF/16 V X5R 1210 ved 6,2 V.** Med STM32U073 gir det ≈95 min ved 25 °C, ≈25 min
  ved 65 °C typ og ≈7 min i maks-hjørnet. Arealet er ≈500 mm² (på forsiden, se 12), og indikativ
  kostnad ≈6 USD.
- **Med STM32L07x** gir ≈20 stk 30 min ved 65 °C typ.
- **100 µF/10 V 1210** kan halvere antallet hvis lekkasjetesten ved 65 °C er god.

![Utlading](img/utlading.png)

### 7.4 Lekkasje i MLCC: nå delvis målt

**Databladene garanterer svært lite.** Murata GRM og Samsung oppgir IR ≥ 50 Ω·F etter 1 min
ved merkespenning. For en 100 µF/10 V-del betyr det inntil 20 µA.

**Måling i KYOCERA AVX-artikkelen** («Energy Storage Capacitor Technology Comparison and
Selection», tabell 6, 25 °C):

- Testobjektet var 10 × 100 µF/6,3 V X5R 1206, ladet til 5,07 V.
- Spenningen var 4,84 V etter 30 min og 2,90 V etter 72 timer.
- **Det gir ≈3–4 nA per kondensator** ved ≈5 V, inkludert dielektrisk absorpsjon. Det er
  ≈10 000× bedre enn datablad-minimum og ≈10× bedre enn «middels» i v0.1.
- Superkondensatormodulen i samme test (2 × 1 F i serie) falt fra 5,06 til 4,59 V på 30 min
  (≈130 µA) og til 2,62 V på 72 timer (≈5 µA i snitt).

**Modellen.** Den bruker nå målingen som «lav» (typisk), med 10× og 100× som pessimistiske
nivåer. Temperaturavhengigheten (én dekade per 40 °C, altså ×10 ved 65 °C) er fortsatt en
antakelse.

Følsomhet, N for 15 min ved 6,2 V (typ 25 °C / typ 65 °C):

| Del | Ingen lekkasje | Lav (målt) | Middels (10×) | Høy (100×) |
|---|---|---|---|---|
| 100 µF 6,3 V 1206 | 4 / 14 | 4 / 16 | 4 / 38 | 10 / umulig |
| 100 µF 10 V 1210 | 3 / 11 | 3 / 11 | 3 / 16 | 5 / umulig |
| 47 µF 16 V 1210 | 5 / 18 | 5 / 19 | 5 / 21 | 6 / 61 |
| 22 µF 25 V X7R 1210 | 8 / 30 | 8 / 30 | 8 / 32 | 9 / 48 |

**Konsekvens.**

- Med målt lekkasje betyr den lite (≤ 10 %).
- 16 V- og 25 V-deler tåler til og med 100× høyere lekkasje.
- Gjenstår: mål ved 65 °C (kapittel 13).

### 7.5 Superkondensator: har vi oversett noe?

**Hvorfor finnes det ingen ferdig løsning?** Batteriløse IoT-produkter høster stort sett
energi kontinuerlig (sol, RF, vibrasjon). De trenger enten noen µJ eller hele joule:

- µJ dekkes av MLCC, for eksempel NFC-sensorer og høstende brytere.
- Joule dekkes av superkondensatorer, og de er nesten alltid spesifisert for
  forbrukertemperatur.

Vårt behov ligger mellom disse: titalls mJ, lange pauser, −40…+65 °C og 10+ års levetid.
Der er utvalget lite.

| Kandidat | Data | Vurdering |
|---|---|---|
| Seiko **CPH3225A** (og CPH3225A-2K) | 11 mF, 3,3 V, 3,2 × 2,5 × 0,9 mm, ESR 160 Ω. **−20…+60 °C** | Dekker verken −40 eller +65 °C. «-2K» ser ut til å være en pakkevariant av samme del. CPX3225A (ESR 25 Ω) mangler oppgitt temperaturområde |
| Murata **DMH** (DMHA14R5V353M4ATA0) | 35 mF, 4,5 V, **−40…+85 °C**, 20 × 20 × 0,4 mm, ESR 0,3 Ω | **Interessant.** Lekkasje er ikke oppgitt (DMT-serien: < 5 µA etter 96 h ved 4,2 V) |
| Kyocera AVX BestCap, CAP-XX, Eaton | Noen har −40 °C | Større og dyrere |
| Li-ion-kondensator, CeraCharge, faststoffbatteri | | Tåler ikke lading ved −40 °C |

**Murata DMH ladet til 4,2 V** (`calc/capbank.py`):

- Brukbar energi er ≈240 mJ, omtrent 15× MLCC-banken.
- Drifttid ved 25 °C / 65 °C typ / 65 °C maks:
  - 0,5 µA lekkasje: 16 h / 5,5 h / 2,5 h.
  - 5 µA lekkasje: 3,7 h / 2,4 h / 1,6 h.

**Ulempene med DMH:**

- **Kaldstart tar ≈2,8 s til 2 V ved 25 mA** (≈6 s til full). Første avspørring etter lang
  pause kan derfor gå tapt. 50–60 mA ladestrøm halverer tiden.
- **Levetid og lekkasje ved 65 °C er ukjent.** Tommelfingerregel: levetiden dobles per 10 °C
  og per 0,2 V derating.
- **Mekanikk.** Tynn laminatkapsling, så feste, vibrasjon og loddemetode (reflow?) må
  sjekkes.
- **Lavere bankspenning.** Banken begrenses til 4,2 V, og lader-LDO-en må settes lavere med
  et motstandsvalg.

**Anbefaling:**

- MLCC er fortsatt hovedløsningen: robust, ingen slitasje og nå målt lekkasje ved 25 °C.
- Prototypen har **J102**, to hull for en ekstern kondensator parallelt med banken, se 12.
  Der kan en DMH kobles til ved test. Ladespenningen velges med R105 (6,2 V MLCC / 4,2 V
  DMH). Da kan begge testes.

### 7.6 Referansedesign for MLCC-bank

Vi fant ingen referansedesign fra TI eller ADI med en MLCC-bank som hovedlager. Det
nærmeste er:

- **TI PMP9753 / TIDU628.** Energibuffer med TPS62740 og superkondensator for trådløse
  sensornoder.
- **TI TIDUAD2.** Samme buffer, med TPS61291.
- **Silicon Labs.** Whitepaper om energihøstende Ambient-IoT-referansedesign
  (kondensatorbank, superkondensator, faststoff-Li).
- **KYOCERA AVX-artikkelen** (i `background/`). Den mest relevante sammenligningen av
  MLCC-, tantal- og superkondensatorbanker, med målinger.
- **Forskning på batteriløse systemer.** For eksempel CapDYN, med rekonfigurerbare
  kondensatorbanker.

Strukturen vi foreslår, med motstandsbegrenset lader, lavlekkasjediode, nanopower-buck og
MLCC-bank, er enkel og vanlig. Det kritiske er dimensjonering og lekkasje, ikke kretsen.

### 7.7 Overvåking av banken (fjernet i rev 0.3)

- **Fjernet.** Den bryterstyrte delingen i rev 0.2 (2 MOSFET-er, 4 motstander og
  1 kondensator) er tatt ut. Systemet går uansett til banken er tom, så delingen ga bare
  diagnostikk.
- **Slutten oppdages likevel.**
  - Under ≈2,1 V går bucken i 100 %-modus, og VDD følger banken.
  - MCU-en måler VDD med VREFINT én gang i minuttet, som koster noen nC.
  - Ved VDD < ≈1,9 V går den i en definert tilstand før BOR-reset.
- **Test og feilsøking.** TP103 (V_BANK) og 0 Ω-lenken R107 for strømmåling er beholdt.
- **Rapport til loggeren:**
  - 2-min og 10-min snitt mangler (statusbit) når banken har gått tom,
  - driftstid siden oppstart.

  Bankspenning og fallhastighet er ikke lenger tilgjengelig.

---

## 8. MCU-valg: STM32L0 eller STM32U0?

Kandidatene er STM32L071CZT6 / L072CZT6 (L0 Cat. 5) og STM32U073CBT6 (U0). Begge er
Cortex-M0+ i LQFP48.

Kilder:

- DS10685 (STM32L073, samme Cat. 5-brikke som L071/L072),
- DS14548 (STM32U073),
- AN6091 (ST: migrering fra L0 til U0).

### 8.1 Hvilestrøm over temperatur: det som avgjør her

| Tilstand ved 1,8 V | 25 °C typ / maks | 55 °C typ / maks | 85 °C typ / maks |
|---|---:|---:|---:|
| U073 Stop 2 med RTC/LSE og BOR (alltid på) | 0,825 / 2,05 µA | 2,4 / 6,05 µA | 9,7 / 24 µA |
| L07x Stop, alle klokker av, BOR av (DS10685 tabell 37) | 0,43 / 1,0 µA | 0,735 / 2,5 µA | 2,25 / 4,9 µA |
| L07x tillegg: RTC + LSE low drive (tabell 41, 25 °C) | +0,27 µA | | |
| L07x tillegg: BOR/PVD (tabell 41, 25 °C) | +0,7 µA | | |

ST skriver selv i AN6091: «On STM32L0 devices, consumption rises very slowly over the
temperature, whereas on STM32U0 devices it increases significantly for the highest
temperature range.»

**Hele budsjettet** (1,8 V-skinne med TLV3691, `calc/energy_model.py`):

| MCU | 25 °C | 40 °C | 50 °C | 65 °C typ | 65 °C maks |
|---|---:|---:|---:|---:|---:|
| STM32U073 | 1,24 µA | 1,84 µA | 2,46 µA | 4,32 µA | 10,5 µA |
| **STM32L07x, BOR av** | 1,21 µA | 1,51 µA | 1,77 µA | **2,27 µA** | **4,57 µA** |
| STM32L07x, BOR på | 1,91 µA | 2,28 µA | 2,57 µA | 3,11 µA | 5,65 µA |

**Konsekvens for banken** (47 µF/16 V 1210 ved 6,2 V, `calc/capbank.py`):

| MCU | N 30 min, 25 °C | N 15 min, 65 °C typ | N 30 min, 65 °C typ | N 15 min, 65 °C maks | 30 stk: 25 °C / 65 °C typ / 65 °C maks |
|---|---:|---:|---:|---:|---|
| STM32U073 | 10 | 19 | 37 | 67 | 95 / 25 / 7 min |
| **STM32L07x, BOR av** | 10 | 11 | 21 | 32 | **96 / 44 / 14 min** |
| STM32L07x, BOR på | 15 | 14 | 28 | 38 | 63 / 33 / 12 min |

L0-tallene ved 65 °C er interpolert mellom databladets 55 °C- og 85 °C-punkter, og
RTC-tillegget er antatt konstant over temperatur.

### 8.2 Hva STM32U0 gjør bedre (og hva det betyr her)

| Egenskap | STM32U073 | STM32L07x (Cat. 5) | Betydning for oss |
|---|---|---|---|
| Aktiv effektivitet | 52 µA/MHz (while(1)), 78 µA/MHz CoreMark. ULPMark-CP 407 | 93 og 216 µA/MHz. ULPMark-CP ≈207 (L05/L06) | Liten. MCU-en er våken < 0,1 % av tiden, og beregningen ved avspørring drives av VIN |
| Maks klokke | 56 MHz | 32 MHz | Ingen |
| BOR | Alltid på og inkludert i 0,825 µA. VDD ≥ 1,71 V | Koster +0,7 µA. Med BOR på kreves VDD ≥ 1,8 V ved oppstart (BOR0 stigende maks 1,80 V) | **U0 enklere ved 1,8 V.** L0 trenger BOR av + ekstern vakt, eller 2,0 V-skinne |
| Hvile ved romtemperatur med BOR | 0,825 µA | ≈1,4 µA | U0 bedre under ≈35–40 °C, men det er ikke der banken dimensjoneres |
| Standby / Shutdown | 75 / 53 nA | 290 nA / finnes ikke | Brukes ikke i vår arkitektur |
| SRAM / flash | 40 kB / opptil 256 kB | 20 kB / opptil 192 kB, **+ 6 kB data-EEPROM** | Begge holder (buffer 6–12 kB). EEPROM er et pluss for L0 til konfigurasjon |
| LPTIM / LPUART / USART | 3 / 3 / 4 | 1 / 1 / 4 | Vi bruker nøyaktig 1 / 1 / 1. U0 gir reserve, L0 ingen |
| Intern komparator | Valgbar hysterese | Uten hysterese | Uten betydning, siden vi bruker TLV3691 |
| ADC | 2,5 Msps, 1,62 V. Booster ≤ 250 µA / 240 µs per måling under 2,4 V | 1,14 Msps, 1,65 V (standardkanaler 1,75 V). Ingen booster | L0 litt enklere og billigere per retningsmåling |
| Vekking fra Stop | ≈12 µs fra flash | 5 µs ved 0,7–1 mA | L0 litt bedre |
| Pris, levetid, økosystem | Lansert 2024, typisk rimeligere, lengst gjenstående tilgjengelighet. ST anbefaler U0 for nye design. STM32CubeU0 | Moden (2014), typisk dyrere, fortsatt i produksjon. Mange eksempler og kjent errata | **U0 bedre.** Sjekk ST-levetidslisten og distributørpris |
| Sikkerhet | SESIP3/PSA-sertifisert. AES (U083) | AES (L08x) | Uten betydning her |
| Pinout LQFP48 | | AN6091 tabell 8: pinne 1 VLCD ↔ VBAT, pinne 36 VDD ↔ VDDUSB. NRST/BOOT0 er multiplekset med GPIO på U0 | Med pinne 1 og 36 koblet til VDD kan samme footprint i prinsippet ta begge. ADC-kanalnumrene er ulike. AN6091 advarer om at Cat. 5 har pinoutavvik, så **verifiser pinne for pinne** |

### 8.3 Anbefaling

1. **Velg STM32L07x (L071CZT6, eller L072CZT6 hvis USB ønskes).** Med maks 65 °C og krav om
   drift uten strøm gir den ≈1,8× lengre drift ved 65 °C typ og ≈2× i maks-hjørnet, mot
   lik drift ved 25 °C. Det tilsvarer 15–35 færre kondensatorer for samme mål.
2. **BOR-løsning.** Alternativ b er enklest, uten ekstra komponent. Alternativ a gir lavest
   strøm:
   - **a) BOR av + ekstern nanopower-spenningsvakt.** Bruk option byte, eller bestill
     «D»-varianten (VDD 1,65–3,6 V, BOR av). Vakten er av TPS3839-klassen (≈150 nA) med
     terskel ≈1,65–1,7 V, koblet til NRST. Det er nesten like lavt som BOR av, og gir
     definert reset når banken går tom.
   - **b) BOR på og 2,0 V-skinne** (TPS62842DGR, VSET 909 Ω). Koster ≈0,7 µA og ≈11 % mer
     effekt, men er fortsatt bedre enn U0 i varm ende.
   - **I firmware:** ingen flash- eller EEPROM-skriving når banken er lav.
     - Under ≈2,1 V følger VDD banken.
     - Ved VDD < ≈1,9 V (målt med VREFINT) går MCU-en i en definert tilstand, for eksempel
       Standby med vekking på VIN, i stedet for å kjøre videre på synkende spenning.
3. **Hold layouten U0-kompatibel** (LQFP48, pinne 1 og 36 til VDD, kompatible
   alternative funksjoner). Da kan U0 settes inn hvis pris eller tilgjengelighet endrer seg,
   eller hvis temperaturkravet senkes.
4. **Bekreft med varmetest** før skjemaet låses: NUCLEO-L073RZ mot NUCLEO-U083RC ved 25,
   50 og 65 °C, med RTC og LPTIM-telling aktiv.

### 8.4 Lavere forsyningsspenning enn 1,8 V?

- **MCU-grensen.** L0 og U0 krever 1,65–1,71 V eller mer (L0 med BOR: 1,8 V). TPS62840 har
  1,8 V som laveste utgang (TPS62841 dekker 0,8–1,55 V).
- **Mulig gevinst.** Strømmen er nesten uavhengig av VDD (intern regulator), så effekten
  skalerer med VDD. Fra 1,8 til 1,2 V ville spart ≈33 %. Det krever nisje-MCU-er som går ned
  mot 0,9–1,2 V, typisk 8-bit og med svakere periferi.
- **Banken tappes ikke lavere av den grunn.** Det er bucken (VIN min 1,8 V) som setter
  nedre grense. Under 1,95 V ligger bare ≈10–15 % av energien.
- **Konklusjon:** ikke verdt det. MCU-valget i varm ende gir mer.

### 8.5 Pinnebudsjett (LQFP48, foreløpig)

| Funksjon | Pinner |
|---|---|
| TLV3691-utgang til LPTIM1_IN1 | 1 |
| ADC: WD_SIG, WD_EXC, VIN_SENSE (valgfri, DNP) (VDD via VREFINT internt) | 3 |
| GPIO: WD_EXC_DRV, VIO_COMM, VIN_DET (EXTI), SDI12_OE, COIL_TEST | 5 |
| LPUART1 RS-485: TX, RX, DE (eller GPIO) | 3 |
| USART2 SDI-12: TX, RX (RX også EXTI) | 2 |
| LSE (PC14/PC15) | 2 |
| SWD, NRST (+ spenningsvakt), BOOT0 | 4 |
| Debug-UART (valgfri) | 2 |
| **Sum** | **≈22 av ≈37–44 I/O** |

- **VIN_DET** ligger på PA0 (WKUP1, ADC_IN0) og drives av komparatoren U104. I Stop brukes
  EXTI på begge flanker.
  - Signalet er aktivt høyt, så WKUP1 (stigende flanke) vekker også fra Standby når VIN
    kommer.
  - Flanken trenger ingen bekreftelse. Den kommer først når VIN_P er over ≈6,75 V, se 6.4.
- **LSE-krystall:** se 8.7.

### 8.6 Andre leverandører

Tabellen viser datablad-verdier for den dypeste modusen som beholder 32 kHz-krystall, RTC og
RAM. Kortverdiene og driftstiden kommer fra `calc/energy_model.py` og `calc/capbank.py`,
med TLV3691 og 30 × 47 µF/16 V ved 6,2 V.

| MCU (kjerne) | Søvn, 25 °C typ | Søvn, 85 °C typ / maks | Brown-out ved 1,8 V | Pulstelling i søvn | Kortet: 25 / 65 typ / 65 maks | Drift: 25 / 65 typ / 65 maks |
|---|---|---|---|---|---|---|
| STM32U073 (M0+) | 0,83 µA inkl. BOR | 9,7 / 24 µA | Ja, alltid på | LPTIM | 1,24 / 4,32 / 10,5 µA | 95 / 25 / 7 min |
| STM32L07x, BOR av (M0+) | 0,43 + 0,27 (RTC) | 2,25 / 4,9 + RTC | Nei. Trenger ekstern vakt eller BOR på | LPTIM | 1,21 / 2,27 / 4,57 µA | 96 / 44 / 14 min |
| STM32L07x, BOR på (2,0 V-skinne)¹ | ≈1,4 | ≈3,2 / ≈5,8 | Ja | LPTIM | 1,91 / 3,11 / 5,65 µA | 63 / 33 / 12 min |
| Renesas RL78/G23 (16-bit RL78) | 0,33 + LVD 0,02 | 1,76 / 20 | Ja. LVD stiger ved 1,64–1,74 V og koster 0,02 µA | TAU klokket fra fSUB i sub-clock HALT | 0,76 / 1,53 / 10,7 µA | 145 / 60 / 7 min |
| Renesas RA2L1 (Cortex-M23) | 0,30 + 0,11 (RTC) | 2,0 + RTC / 20 | LVD er ikke inkludert, og terskelen er ikke funnet | AGT som hendelsesteller (må bekreftes) | 0,82 / 1,72 / 10,7 µA | 136 / 55 / 7 min |
| TI MSPM0L2228 (M0+) | 2,3 (3,3 V, inkl. BOR) | 4,7 / 8,3 | Ja, 1,48–1,61 V | TIMx på 32 kHz (må bekreftes) | 2,71 / 4,20 / 7,27 µA | 46 / 25 / 10 min |
| TI MSP430FR2433 / FR5994 | 1,16 (2 V) / 1,0, inkl. SVS | 3,21 / 4,5, maks ikke oppgitt | **Nei.** SVS stiger ved opptil 1,99 V, så skinnen må være ≈2,2 V | Timer_A på TACLK, uten intern klokke | – | – |

¹ Strøm og drifttid er regnet ved VDD 1,8 V. 2,0 V-skinnen gir ≈11 % mer effekt.

Kilder:

- RL78/G23: R01DS0395EJ0200 §2.3.2.
- RA2L1: R01DS0385EJ0170, tabell 2.12.
- MSPM0L2228: SLASF94A §7.5.2.
- MSP430FR2433: SLASE59F §5.7. MSP430FR5994: SLASE54.

EFM32PG23, AVR DD, PIC18-Q84 og RE01 er ikke vurdert, fordi vi ikke fikk tak i databladverdiene.

**Konklusjon:**

- **Renesas har lavest typisk strøm.** RL78/G23 og RA2L1 bruker ≈1,6× mindre enn L0 ved
  25 °C og ≈1,3–1,5× mindre ved 65 °C. RL78 har i tillegg en LVD som virker ved 1,8 V og
  koster ≈0,02 µA.
- **Garantert maks ved 85 °C er svak.** Renesas oppgir ≈20 µA, omtrent som U073, mens L0
  ligger på 4,9 µA.
  - Dimensjoneres banken etter maks-hjørnet, vinner L0.
  - Dimensjoneres den etter typiske verdier pluss måling, vinner Renesas.
- **MSP430FR passer ikke.** SVS krever ≈2,2 V-skinne, og den er ikke bedre enn L0 i varm ende.
- **MSPM0L2228 passer ikke.** BOR er enkel ved 1,8 V, men strømmen er ≈2× høyere enn L0 både
  ved 25 og 65 °C.
- **Anbefaling:** STM32L07x med intern BOR og 2,0 V-skinne er enkleste robuste løsning.
  Ønsker man å bytte økosystem, er Renesas RA2L1 det mest interessante alternativet (ARM,
  1,6–5,5 V, 32 kB SRAM). Den bør i så fall være med i varmetesten (EK-RA2L1).

### 8.7 LSE-krystall og drivstyrke

**Kort svar.** Velg en krystall med lav CL og lav ESR, og kjør LSE-driveren ett hakk over
laveste nivå. Det koster anslagsvis under 0,1 µA og gir god margin for kald oppstart.

**Hvorfor krystaller sliter i kulde.**

- En 32 kHz-oscillator starter bare hvis forsterkeren gir mer forsterkning (gm) enn krystallen
  taper (gmcrit).
- ESR stiger i kulde. Med liten margin starter oscillatoren sakte, eller ikke i det hele tatt,
  ved −40 °C.

**ST-kravet (AN2867 §3.4).**

- Kravet: gmcrit = 4 · ESR · (2πf)² · (C0 + CL)², og forsterkningsmarginen gm / gmcrit skal
  være ≥ 5.
- STM32L0 oppgir Gm_crit_max (= gm / 5) for hvert drivnivå (DS10690, tabell 45).
- Tabellen viser margin = 5 · Gm_crit_max / gmcrit:

| LSEDRV | Gm_crit_max | ABS07-120 (6 pF, ESR 55–60 kΩ, gmcrit ≈0,48–0,53 µA/V) | NX3215SE (6 pF, ESR 40 kΩ, gmcrit ≈0,33–0,36) | Vanlig 7 pF / 70 kΩ (gmcrit ≈0,76–0,80) |
|---|---:|---|---|---|
| 00 low | 0,5 µA/V | ≈4,7–5,2: for lite | ≈7–7,5 | ≈3: for lite |
| 01 medium-low | 0,75 µA/V | **≈7–8** | ≈10–11 | ≈4,7–4,9: for lite |
| 10 medium-high | 1,7 µA/V | ≈16–18 | ≈24–26 | ≈11 |
| 11 high | 2,7 µA/V | ≈26–28 | ≈38–41 | ≈17–18 |

**Valg (rev 0.4).**

- **Krystall:** Abracon ABS07-120-32.768KHZ-T (3215, CL 6 pF, ESR ≤ 60 kΩ). Den er på lager
  hos både LCSC og DigiKey. NDK NX3215SE (ESR 40 kΩ) gir mer margin, men er bare på lager hos
  DigiKey nå.
- **Fotavtrykk:** endret fra 2012 til 3215. 3215-krystaller har lavere ESR og er lettere å
  lodde.
- **Lastkondensatorer:** 6,8 pF C0G. Med ≈2,5 pF strøkapasitet gir det CL ≈ 3,4 + 2,5 ≈ 5,9 pF.
- **Drivstyrke:**
  - Start på high (11) for rask og sikker oppstart, og sett medium-low (01) etter LSERDY.
  - AN4467 og ST (RM0377 §7.2.5) sier at LSEDRV kan endres mens LSE går. Bekreft i RM0377 før
    firmware skrives.
  - Viser kuldetesten at medium-low er for svakt, brukes medium-high hele tiden (margin ≈16).

**Hva koster sterkere driv?**

- ST oppgir bare low drive for L071: 0,11 µA ved 1,8 V (DS10690, tabell 40). Strøm per drivnivå
  står ikke i databladet.
- gm øker fra low via medium-low og medium-high til high: 2,5 / 3,75 / 8,5 / 13,5 µA/V
  (AN2867, tabell 5). Hvis driverstrømmen skalerer med gm, koster medium-low ≈0,05 µA mer,
  medium-high ≈0,25 µA og high ≈0,5 µA. Det er et anslag og må måles på prototypen.
- Til sammenligning bruker hele kortet ≈1,2 µA ved 25 °C og ≈3 µA ved 65 °C. Medium-low
  koster altså under 5 %.

**Layout og test.**

- Krystallen skal sitte nær PC14/PC15, med jordet guard rundt og ingen signaler under.
  Konformt belegg hindrer fuktlekkasje, som demper oscillatoren.
- Test kaldstart ved −40 °C i fryser, 20–50 starter på medium-low, og mål starttiden (typisk
  2 s).

---

## 9. Strømbudsjett

### 9.1 Sampling fra banken (STM32U073, 1,8 V, 4 Hz hastighet og 1 Hz retning)

| Post | typ 25 °C | typ 50 °C | typ 65 °C | maks 65 °C |
|---|---:|---:|---:|---:|
| MCU Stop + RTC/LSE + LPTIM + SRAM | 825 nA | 2009 nA | 3823 nA | 9577 nA |
| Vekking 4 Hz (≈38 nC per gang) | 150 nA | 150 nA | 150 nA | 230 nA |
| Retning 1 Hz (≈128 nC per gang) | 128 nA | 128 nA | 128 nA | 194 nA |
| VDD-måling (VREFINT) 1/min | 2 nA | 2 nA | 2 nA | 3 nA |
| Komparator TLV3691 | 75 nA | 86 nA | 93 nA | 200 nA |
| Bias-deler 2 × 22 MΩ | 41 nA | 41 nA | 41 nA | 41 nA |
| LPTIM og I/O-toggling | 4 nA | 4 nA | 4 nA | 20 nA |
| ESD-dioder på forspente nett | 1 nA | 6 nA | 16 nA | 48 nA |
| Diverse (PCB, avkobling) | 10 nA | 32 nA | 63 nA | 190 nA |
| **Sum 1,8 V-skinne, TLV3691** | **1,24 µA** | **2,46 µA** | **4,32 µA** | **10,5 µA** |
| **Sum 1,8 V-skinne, STM32L07x (BOR av)** | 1,21 µA | 1,77 µA | 2,27 µA | 4,57 µA |
| Fra bank: TPS62840 Iq + diode | 60 nA | 104 nA | 145 nA | 458 nA |

Watchdogen (IWDG med LSI) er ikke med i tabellen. Den er alltid på og legger til ≈0,4 µA
(usikker). Se [firmware.md](firmware.md), kapittel 10.

### 9.2 Kontinuerlig VIN (inngangsstrøm, typ)

| Post | 25 °C | 65 °C |
|---|---:|---:|
| Lader-LDO Iq (TPS7A1601A) | 5,0 µA | 5,0 µA |
| Vedlikeholdsstrøm til banken (MCU, buck, lekkasje) | 0,5 µA | 1,6 µA |
| LDO 5 V Iq (ICW1261) | 2,3 µA | 2,3 µA |
| VIN-deteksjon: inngangsdeler 2,2 MΩ + 470 kΩ (8,9 µA ved 24 V), referanse (1,7 µA), utgangsdeler (3,0 µA) og TLV3691 | 13,7 µA | 13,7 µA |
| MAX3471 med mottaker på | ≈3 µA | ≈3 µA |
| Nivåskiftere (TXU0304 + 2 × TXU0101) | ≈2 µA | ≈2 µA |
| TVS på VIN (anslag) | 0,5 µA | 0,5 µA |
| **Sum (24 V)** | **≈27,0 µA** | **≈28,1 µA** |

Ved 25 °C blir det 22,5 µA (≈0,27 mW) ved 12 V, 27,0 µA (≈0,65 mW) ved 24 V og 28,5 µA
(≈0,80 mW) ved 28 V, godt under kravet på 1 mA. Bare inngangsdeleren til komparatoren ligger
direkte på VIN_P. Resten går gjennom lineære LDO-er og er nesten uavhengig av VIN. Med THVD2410V
ville summen blitt ≈1,8 mA. Inngangsdeleren kan gjøres høyohmigere for å spare noen µA, mot mer
følsomhet for fukt og lekkasje. Strøm under sending,
≈25–60 mA på en terminert buss, kommer i tillegg, men bare i millisekunder.

**Tabellen gjelder MCU-en i Stop mellom rammene (reserven).** Valgt er Sleep med VIN
([firmware.md](firmware.md), kapittel 8). MCU-en trekker da ≈0,1–0,2 mA ved 2,0 V (usikker).
Gjennom bucken og laderen blir det ≈40–75 µA ekstra på VIN, så summen blir ≈70–100 µA. Det
måles i trinn 5 i firmware.md.

---

## 10. Vern: ESD, EMC og feilkobling

| Klemme | Trussel | Vern (forslag) |
|---|---|---|
| VIN (9–28 V) | Omvendt polaritet (≤ 24 V), overspenning, surge, EFT, ledet RF | Toveis TVS SMAJ28CA rett på klemmen, foran SS16, så begge polariteter klemmes. SS16 sperrer omvendt polaritet. Ferritt + 100 nF. LDO-er som tåler 60 V, og konstantstrømdiode (45 V) foran lader-LDO-en |
| GND | Jordløft, surge-retur | Bundet til EARTH ved klemmen (R115, 0 Ω 0603). Surgestrømmen går fra klemmen via TVS-ene og R115 ut på EARTH, langs kortkanten og utenom MCU og analogdel |
| RS-485 A/B | Surge, ESD (feilkobling til VIN tåles ikke) | 10 Ω 0603 (pulsfast) i A og B, og SM712-klasse TVS foran MAX3471, se 6.2 |
| SDI-12 DATA | Kortvarig feilkobling til VIN (±24 V), surge, ESD | 510 Ω + 7,5 V zener + 1 kΩ (1210). Toveis TVS SMAJ28CA ved klemmen |
| EARTH / skjerm | Statisk utladning fra sensorhodet, lynindusert surge | Bundet til GND ved klemmen (R115). R115 kan tas ut for å teste med flytende GND. Se 10.1 |
| Spole (RED, WS-BLK) | ESD ved berøring, ±8 V ved 100 m/s | Ingen egne deler: serie-R 470 kΩ (0805, pulsfast) begrenser til ≤ 17 mA inn i BAV199 og TLV3691, se 4.3 |
| Potmeter (WHT, GRN, WD-BLK) | ESD | PESD5V0S2BT (SOT-23, to kanaler, toveis 5 V). 100 Ω i EXC og 1 kΩ i SIG |

**Feilkoblingsmatrise.** Feilkobling er høyst 24 V og kortvarig. Dette skal tåles uten
skade:

- VIN ↔ GND byttet. SS16 sperrer, og den toveis TVS-en leder ikke.
- VIN på SDI-12, også med omvendt polaritet.
- A ↔ B byttet. Gir ingen skade, bare ingen kommunikasjon.
- SDI-12 koblet til A eller B.

Dette tåles ikke:

- **VIN på A eller B.** R408/R409 (10 Ω 0603) brenner av, og SM712 kan svikte, se 6.2.
- **VIN på EARTH.** Med R115 montert kortslutter det loggerens forsyning til GND.
  - Loggerens sikring eller strømgrense må ta det, og R115 (0603) brenner av.
  - Er PLS-ens 0 V jordet, skjer det samme via mastejorden uansett hva kortet gjør.

**EMC:**

- Mål på EN 61326-1 industrimiljø.
- Tester: IEC 61000-4-2 (±8 kV kontakt), -4-3, -4-4, -4-5 og -4-6.
- **Konformt belegg** er påkrevd (kapittel 12).

### 10.1 Jord, EARTH og lyn

**Hva skjer ved et nedslag i nærheten?**

- Lynstrømmen går i jorda og løfter potensialet rundt masta i forhold til loggerens jord, ofte
  med flere kV i noen µs.
- Magnetfeltet induserer i tillegg spenning i kabelsløyfen.
- Kabelen bærer loggerens potensial opp til kortet. Sensorhodet, masta og EARTH-ledningen følger
  mastejorda.
- Det som dreper sensorer, er spenningen *mellom* disse to.

**Tre strategier:**

| Strategi | Hvordan | Ved lyn | Ved normal drift | Vurdering |
|---|---|---|---|---|
| **A. GND bundet til EARTH ved klemmen** (valgt) | 0 Ω fra GND til EARTH. Alle linjer klemmes med TVS til samme punkt | Kort, sensor og mast har samme potensial. TVS-ene ved klemmen tar surgen, og den går tilbake i kabelen mot loggeren | Jordsløyfe hvis loggerens 0 V også er jordet | Enklest og mest robust. Standard praksis: utjevning ved inngangen (IEC 62305-4) |
| **B. Flytende GND** (bare for test) | R115 tas ut. GDT-plassen (D104) er fjernet for å spare plass | Kortet flyter, og ved et jordløft over ≈2 kV slår det over et tilfeldig sted, som med RC-leddet i rev 0.3 | Ingen jordsløyfe | Bare for å finne ut om jordstrømmer forstyrrer SDI-12. Trengs B i drift, må en GDT inn igjen |
| **C. Galvanisk isolasjon** | Isolert DC/DC og isolatorer | Tåler kV mellom sidene | Ingen sløyfe | Koster mA i hvilestrøm, og sensorhodet ligger uansett på mastepotensial. Passer ikke her |

**Rev 0.3 brukte RC-leddet 1 MΩ ∥ 4,7 nF (2 kV).** Det var det dårligste valget for lyn.

- Kortet flyter, så ved et jordløft over ≈2 kV slår det over et tilfeldig sted. Det er gjerne
  gjennom sensorhodet eller kondensatoren.
- RC-leddet er derfor fjernet.

**Hva med PLS-siden?** GND og jord er ofte, men ikke alltid, koblet sammen der. Med strategi A
gjelder:

- **PLS-ens 0 V er flytende:** ingen sløyfe. Kortet gir PLS-en et jordreferansepunkt via masta.
- **PLS-ens 0 V er jordet:** det blir en jordsløyfe gjennom GND-lederen.
  - RS-485 er differensiell og tåler −7…+12 V fellesmodus. SDI-12 tåler noen hundre mV.
  - Det er bare et problem ved store jordstrømmer. Da må strategi B, med GDT, vurderes.

**Hva beskytter best mot lyn?** I rekkefølge etter effekt:

1. **Installasjonen.**
   - Skjermet kabel, med skjermen koblet til EARTH ved sensoren og til jord ved loggeren.
     Jording i begge ender skjermer best mot lyn.
   - Kabelen legges langs masta og helst nedgravd eller i metallrør.
   - Kort og direkte jordforbindelse fra masta til jordspyd, og felles jord for mast og logger
     hvis det er mulig.
2. **Overspenningsvern (SPD) ved loggeren** på alle ledere. Det beskytter loggeren og begrenser
   hva kabelen kan føre med seg.
3. **På kortet:**
   - GND bundet til EARTH ved klemmen, og alle linjer klemt med TVS til samme punkt.
   - Seriemotstand foran følsomme deler: 10 Ω i A og B, 1 kΩ i SDI-12 og 470 kΩ på spolen.
     VIN har ingen seriemotstand.
   - TVS foran polaritetsdioden, så også negative surger klemmes.
   - Kort og bred kobberforbindelse fra TVS-ene til R115 og EARTH. Surgestrømmen skal gå langs
     kortkanten ved klemmen, ikke under MCU-en eller den analoge delen.
   - D102 og D403 er SMA (400 W) for å spare plass. Større TVS gir mer margin, men krever
     større puter (SMBJ28CA, 600 W).

**Kostnaden ved strategi A:** VIN feilkoblet til EARTH kortslutter loggerens forsyning via R115,
se feilkoblingsmatrisen.

---

## 11. Firmware: virkemåte og beregninger

Detaljert virkemåte står i [firmware.md](firmware.md). Dette kapitlet er grunnlaget.

### 11.1 Sampling (i Stop, uten ekstern strøm)

```text
Hvert 0,25 s (RTC-vekking, LSE-basert, eksakt 8192 tick. L071 har bare LPTIM1):
    n = les LPTIM1_CNT                    (les to ganger til like, asynkron teller)
    spd[i] = (n - n_forrige) mod 2^16     (uint8, metter ved 255 = 100 m/s)
    hvert 4. tick: retning
        forlad SIG-node -> EXC = 1 -> vent ~50 us (Stop/Sleep) -> ADC: SIG, EXC -> EXC = 0
        dir[j] = 4095 * SIG/EXC           (uint16)
    hvert 240. tick: mål VDD med VREFINT (slutten av bankenergien)
    tilbake til Stop
```

### 11.2 Ringbuffer

Ringbufferen dekker minst 12–15 min, slik at statistikken alltid kan regnes over de
*siste* 10 min ved avspørringstidspunktet. Loggerens intervall kan variere noe.

| Data | Format | 15 min |
|---|---|---|
| Hastighet, 4 Hz | uint8 (pulser per 0,25 s) | 3,6 kB |
| Retning, 1 Hz | uint16 (0xFFFF = ugyldig sample, ingen egen flaggbuffer) | 1,8 kB |
| **Sum** | | **5,4 kB** |

### 11.3 Statistikk ved avspørring

Statistikken regnes ved hver avspørring, fra et fryst øyeblikksbilde av bufferne (se
[firmware.md](firmware.md), kapittel 6). Med MCU-en på 16 MHz tar det noen få ms, og VIN
dekker energien.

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
- **Stille:** avgjøres av loggeren. Kortet leverer retning også i svak vind. Se kapittel 2.
- **Datatilgjengelighet:** antall gyldige sampler og prosent. Dekker kaldstart, tom bank og
  potmeterfeil.
- **Status og diagnose:** statusbyte, intern temperatur, driftstid, rå potmeterverdi og
  propellfrekvens. Lull og kastretning rapporteres ikke i første versjon. Se
  [kommunikasjon.md](kommunikasjon.md).
- **Varsel om sensorfeil:** ut fra standardavvikene over 10 min. Retningen varierer mens
  hastigheten står stille gir WS_WARN. Hastigheten varierer mens retningen står stille gir
  WD_WARN. Står begge stille, er det vindstille.

### 11.4 Kommunikasjon

Kommandoer, verdiliste, skalering og registerkart står i [kommunikasjon.md](kommunikasjon.md).

- **Begge grensesnittene er aktive samtidig.** Det trengs ikke noe brukervalg: kortet
  svarer på det grensesnittet forespørselen kom på. Adressene lagres i EEPROM.
- **Modbus RTU:**
  - Standard 19200 8E1 og adresse 1, som Modbus-spesifikasjonen anbefaler. Adresse og baud
    kan endres, paritet er fast.
  - RS-485 ligger på LPUART1, som vekker fra Stop på startbit (reserven).
  - Rammeslutt (3,5 tegn) finnes med IDLE og en timer.
  - DE styres i hardware hvis LPUART-en støtter det, ellers med GPIO.
  - Med VIN står MCU-en i Sleep og tar imot med DMA. Stop mellom rammene er reserve.
- **SDI-12:**
  - 1200 baud 7E1, invertert logikk (USART TXINV/RXINV).
  - Break oppdages som rammefeil eller break-tegn, eventuelt med EXTI og timer.
  - Data er nesten alltid klare. aM! svarer derfor «a0004». Etter start svarer den med antall
    sekunder som gjenstår (1–8, LSE må starte først), og sender service request når 3-s
    snittet er klart.
  - Konfigurasjon gjøres med X-kommandoer.

---

## 12. Mekanikk og layout

Layouten er startet i `pcb/pcb.kicad_pcb`. Skriptet `pcb/tools/gen_pcb.py` lager kortomriss,
hull, keep-out, lagoppsett, nettklasser og plassering fra nettlisten. Rutingen gjøres for hånd
i KiCad. Skriptet nekter å overskrive et kort som har baner, med mindre det kjøres med
`--force`. DRC er ren, med unntak av forbindelsene som ikke er rutet ennå.

Koordinatene er i mm fra øvre venstre hjørne, sett forfra (fra siden med rekkeklemmen).

- **Kortet.** 51 × 77 mm, 1,6 mm tykt, hjørneradius 3 mm.
  - Hullsentre: (3,5; 3,5), (47,5; 3,5) og (25,5; 73,5).
  - Bak: keep-out Ø8 mm for bossene (Ø7 mm). Foran: Ø7 mm for skruehodene (4-40 pan head).
- **4 lag:** signal (forside), forsyning, GND-plan, signal (bakside).
  - **Helt GND-plan rett over baksiden**, der kretsen står. ESD og surge fra klemmen får kort
    returvei til TVS-ene og EARTH, og planet skjermer 10–22 MΩ-nodene (spolebias og
    komparatorinngangene) mot bucken og kommunikasjonen.
  - Alle SMD-ene står på baksiden. Med 2 lag måtte jordplanet deles opp av baner, og det
    er det vi vil unngå her.
  - Forsyningslaget tar V_BANK, +2V0 og V_COMM som flater.
  - Merkostnaden er liten for et så lite kort.
- **Forsiden** (≈15 mm fritt) har bare hull og puter, ingen SMD:
  - **Loddepunkter** for de seks interne ledningene øverst, y = 4 mm og 5 mm deling, i samme
    rekkefølge som på originalkortet: EARTH, WS-BLK, WD-BLK, GRN, WHT og RED. Ledningene kommer
    gjennom hullene bakfra og loddes på forsiden. Hullene er 0,9 mm (22 AWG).
  - **Rekkeklemmen** J101 midt på, med pinne 1 (VIN) ved (12,8; 33) og 5,08 mm deling.
    Ledningene går inn nedenfra (mot H3) og skruene er på toppen, sjekket i 3D-visning.
    Merkingen under er VIN, GND, A, B, SDI-12 og EARTH.
  - **Testpunkter** i én rad under klemmen (y = 45), merket med funksjon: VIN (VIN_P),
    5V (V_COMM), BANK, 2V0 og GND til venstre, PA9, PA10 og CMP (komparatorutgangen) til
    høyre.
  - **J102 (EXT C)**, to hull med 2,54 mm deling nede til venstre, ved (2,0; 69). Her kan en
    ekstern kondensator (for eksempel DMH) kobles parallelt med banken ved test. Pluss er
    øverst. Ikke montert.
  - **TC2030** (J201) nede til høyre, ved (45,5; 71).
- **Baksiden: alle SMD-er** (maks 6 mm). Delene er gruppert etter funksjon:
  - Feltlinjene og vernet ligger ved klemmen.
  - Analogdelen ligger ved sensorledningene.
  - Forsyning, MCU og kommunikasjon ligger lengst unna, i nedre halvdel.

  Sett forfra, ovenfra og ned:
  - **y 6–17, sensor, rett under loddepunktene.**
    - Spole-front-end (R301/R302, D303, U301, C301–C303 og R303–R305) under EARTH og
      WS-BLK. CMP_P og CMP_N går som to parallelle «skinner», med C301 og D303 stående
      på tvers. Da krysser de høyimpedante nodene aldri hverandre. RED hentes fra J301 på
      forsiden.
    - Potmeterdelen (D305, R306–R309, C304 og C305) rett under GRN og WHT.
  - **y 17–31, hele MLCC-banken** (30 × 1210) i én blokk på 8 × 4, med 4,8 × 3,4 mm deling.
    De to tomme plassene er hjørnene i øverste rad.
    - Annenhver kolonne er snudd 180°, så like nett står mot hverandre: V G | G V | V G …
    - To naboputer kan da dele én via til VBANK-flaten (In1) eller GND-planet (In2).
  - **y 33–41, inngangsvern rett under klemmepinnene.** Hver del står ved sin pinne:
    - D101 og D102 ved VIN, med FB101 helt til venstre.
    - R408/R409 og D401 (SM712) ved A og B.
    - D403 og R406 ved SDI-12.
    - R115 ved EARTH.
  - **y 41–70, venstre side.** VIN-deteksjon (U104), så laderen (D105, U102 og D103), så
    bucken (U103 og L101).
  - **y 47–67, midten.** MCU-en (U201), med krystallen (Y201) på oversiden, vekk fra bucken,
    og avkoblingen rundt.
  - **y 41–67, høyre side.** 5 V-LDO (U101), så SDI-12 (U403/U404, D402 og R403–R407), så
    RS-485 (U401/U402).
  - **Keep-out for komponenter** (regelområder i KiCad, baner og via er tillatt): skruehodene
    i midten, r = 4,5 mm rundt (18,6; 45,7) og (32,4; 45,7). Ledningene bak kortet er ingen
    begrensning.
- **Bucken (TPS62842) er plassert etter databladet** (SLVSEC6D, 11.1):
  - U103 er snudd slik at VIN, EN og GND vender mot venstre, og SW, VOS og VSET mot høyre
    (mot MCU-en).
  - Inngangskondensatoren C107 står rett over VIN og GND (≈2 mm). Databladet kaller dette den
    viktigste plasseringen.
  - L101 står rett ved SW (≈2 mm). Utgangskondensatoren C108 står ved utgangen til L101.
  - VOS går rett opp til C108, bort fra SW-banen.
  - R108 (VSET) står ved pinne 4, og R107/R109 (0 Ω målepunkter) før og etter.
  - Bucken står nederst til venstre, ≈50 mm fra spole-front-enden og ≈8 mm fra MCU-en.
- **Banken og bøyning.** Kortet holdes i tre hull, og klemmen står midt imellom. Når
  klemmeskruene trekkes til, bøyer kortet seg langs y.
  - Kondensatorene ligger derfor med lengdeaksen langs x, på tvers av bøyningen.
  - Støtt kortet under klemmen ved montering.
  - Vurder MLCC med myk terminering.
  - Å snu kondensatorene 90° gjør ikke rutingen enklere. Hver kondensator kobles bare med via
    til planene, og signalene fra analogdelen kan gå på forsiden (F.Cu), som er nesten tom.
- **Nettklasser (bane / avstand):**
  - Power 0,5 / 0,15 mm.
  - Field (feltnett mot klemmen og loddepunktene) 0,4 / 0,25 mm.
  - HighZ (10–22 MΩ) 0,2 / 0,25 mm.
  - Default 0,2 / 0,15 mm.
  - 0,25 mm er det pinnene med 0,65 mm deling tillater. Med konformt belegg krever IPC-2221
    0,13 mm opp til 50 V.
- **Gjenstår før ruting:**
  - **Mål skruehodene bak kortet.** De er bare anslått fra bildet, ±2 mm.
  - 27 referanser i de tetteste områdene står bare på Fab-laget. Flytt dem for hånd hvis de
    skal på silketrykket.
- **Ved ruting:**
  - D105 (CCR, SOD-123) får mest mulig kobber, helst ≥ 300 mm² med termiske vias til et plan.
    Se 7.1.
  - TVS-ene, R115 og EARTH kobles med kort og bred kobber rett under klemmen. Da går
    surgestrømmen ikke gjennom resten av kortet.
  - Legg guard-ring rundt de høyimpedante nodene.
  - **Konformt belegg er påkrevd**, fordi boksen får kondens. Masker loddepunkter, klemme,
    J102 og TC2030.
  - R107 og R109 (0 Ω) er målepunkter for strømmen i banken og på +2V0.
  - **Bucken:**
    - Kort og bred SW-bane fra pinne 2 til L101.
    - GND-flate på baksiden under U103 som binder C107-GND, pinne 8, pinne 3 (MODE), den
      termiske puten og C108-GND. Legg flere vias til GND-planet, også i den termiske puten.
    - Ingen andre signaler under SW-noden.
  - **Banken:** én via per par av like puter, til VBANK-flaten og GND-planet.
  - **Signaler fra analogdelen** (COMP_OUT, WD_SIG, WD_EXC_DRV og WD_EXC_SENSE) og RED fra
    J301 kan gå på forsiden.

---

## 13. Utfordringer: hva som må sjekkes nøyere

| # | Utfordring | Hvorfor viktig | Tiltak og test |
|---|---|---|---|
| 1 | **MCU-ens Stop-strøm ved 50–65 °C** | L0-valget bygger på datablad: ≈1,8 µA for L0 mot ≈3,8 µA for U073 typ ved 65 °C | Varmetest av L073- og U083-Nucleo før skjemaet låses. Test BOR-løsningen (av + vakt, eller på + 2,0 V) |
| 2 | **MLCC-lekkasje ved 65 °C** | 25 °C er nå målt (≈3–4 nA per 100 µF). Temperaturfaktoren er antatt | Testkupong med 10 stk per kandidat, ladet til 6,2 V. Logg spenningen med høyimpedant buffer ved 25 og 65 °C, også med 10-min påfyllssyklus |
| 3 | **Drifttidskrav kontra temperatur** | 30 min ved 65 °C krever ≈2× bank mot 15 min | Avklar kravet |
| 4 | **Superkondensator (DMH)**, hvis den vurderes | Lekkasje, levetid ved 65 °C, kaldstart og mekanikk er ukjent | Koble en DMH til J102 på prototypen. Mål lekkasje over tid og ved 65 °C, og test vibrasjon |
| 5 | **Spoleamplitude** | ≈16 V p-p ved 100 m/s er forventet | Mål med anemometerdrift 18802 opp til 15 000 rpm |
| 6 | **Komparator: falske pulser ved stille vær** | 17 mV fast hysterese | Propell låst, CPU- og UART-aktivitet, EFT og RF på kabelen: telleren skal stå stille. Footprint for ekstra hysterese |
| 7 | **RS-485 med MAX3471** | Ikke feiltålende i seg selv. Enkeltkilde. VIN på A/B brenner R408/R409 | Test surge og ESD med 10 Ω (pulsfast 0603) + SM712. Trengs feiltoleranse: TBU, eller THVD2410V hvis kontinuerlig drift ikke trengs |
| 8 | **Vekking fra Stop på LPUART1** | Gjelder bare reserven (Stop med VIN). Valgt er Sleep med VIN, så første byte går ikke tapt | Testes bare hvis reserven bygges. Ved 115 200 er én bit (8,7 µs) kortere enn vekketiden (≈12 µs) |
| 9 | **ADC-booster ved VDDA < 2,4 V** | ≤ 250 µA og ≤ 240 µs per måling | Mål. Test nøyaktighet med og uten booster |
| 10 | **LSE-oppstart ved −40 °C** | Margin ≈7 ved medium-low (ST krever ≥ 5) | ABS07-120 (6 pF). Start på high, så medium-low. Test i fryser, se 8.7 |
| 11 | **CCR-en (D105, NSI45020A i SOD-123)** | 45 V maks mot ≈45 V TVS-klemming. 0,54 W kontinuerlig hvis banken kortsluttes, som SOD-123 ikke tåler ved 65 °C | Mest mulig kobber. Surgetest med tom og full bank. Mål temperatur ved kaldstart. NSIC2020JBT3G (SMB, 120 V) er reserven, men krever større puter |
| 12 | **SDI-12-timing og slew** | Svar innen 15 ms. Slew ≤ 1,5 V/µs | Test mot ekte logger. Juster 3,3–6,8 nF |
| 13 | **Sprekker i MLCC-banken** | Vibrasjon, termosykling og bøyning når klemmeskruene trekkes til (banken står rett ved klemmen) | Lengdeakse langs x. Støtt kortet ved skruing. Vurder myk terminering. Termosykle prototypen |
| 14 | **Fukt og kondens** | 22 MΩ-noder | Konformt belegg, fuktkammer |
| 15 | **Jord og surge** | EARTH er koblet til monteringsposten. R115 (0 Ω 0603) og R408/R409 (10 Ω 0603) tar surgestrømmen | GND bundet til EARTH (R115). Surgetest, og sjekk at 0603-delene overlever, se 10.1 |
| 16 | **Mekanikk** | Skruehodene er bare anslått fra bildet | Mål posisjon, diameter og høyde |
| 17 | **Tilgjengelighet** | ICW1261 finnes bare hos LCSC (MCP1792 er reserve hos DigiKey). DigiKey mangler 47 µF 1210. MAX3471 er enkeltkilde | Bestill tidlig, kjøp banken hos LCSC. Se [`bom.md`](bom.md) |
| 18 | **Potmeter: dødsone og slitasje** | Flytende wiper i 5° | Test på vinkelbenk |
| 19 | **VIN_DET-terskel** | Bare intern hysterese (≈0,1 V). Vinduet er 6,3–7,1 V på VIN_P i verste fall med 1 % motstander | Mål terskelen og se etter pendling på prototypen. 0,1 % på R112, R113, R116 og R117 gir ≈6,3–6,65 V. R114 kan monteres for mer hysterese, se 6.4 |
| 20 | **SS16 (D101) ved negativ surge** | Toveis D102 klemmer til ≈−45 V. Med 24 V på VIN_P ser SS16 opptil ≈69 V i sperreretning (maks 60 V) | Bytt til 100 V Schottky i SMA (for eksempel SS110), eller surgetest. Se 7.1 |

---

## 14. Komponentforslag (BOM-utkast)

Full stykkliste med bestillingsnumre, pris, lager og håndlodding står i [`bom.md`](bom.md).

| Funksjon | Forslag | Alternativ | Merknad |
|---|---|---|---|
| MCU | STM32L071CZT6 (LQFP48, 192 kB flash, 20 kB SRAM, 6 kB EEPROM) | STM32L071CBT6 (128 kB, billigere og bedre på lager), STM32U073CBT6 | Bekreftes med varmetest |
| Spenningsvakt | Ingen: BOR på + 2,0 V-skinne (1,9 V i v0.4–v0.5) | Nanopower-vakt (TPS3839-klassen) med BOR av | |
| Komparator | 2 × TI TLV3691 (SC70-5): U301 for spolen, U104 for VIN-deteksjon | – | 75 nA, 17 mV hysterese |
| 32 kHz krystall | Abracon ABS07-120 (3215, CL 6 pF) + 2 × 6,8 pF C0G | NDK NX3215SE (6 pF, ESR 40 kΩ) | LSEDRV medium-low, se 8.7 |
| Klemmedioder spole | BAV199 (SOT-23, to dioder, koblet antiparallelt) | 2 × BAS116 | |
| Buck 2,0 V | TPS62842DGR (HVSSOP-8) + 2,2 µH | TPS62840DLC (SON-8 1,5 × 2 mm) på 1,9 V, MAX38640 | VSET 909 Ω. Kan loddes for hånd |
| MLCC-bank | 30 × Murata GRM32ER61C476KE15L (47 µF 16 V 1210) | Samsung CL32A476KOJNNNE, Murata GRM32ER61A107ME20 (100 µF 10 V 1210) | Endelig valg etter lekkasjetest |
| Superkondensator (valgfri) | Murata DMHA14R5V353M4ATA0 | | Ekstern på J102, prototype |
| Ladediode | BAV199 (SOT-23, én diode brukt), samme del som spoleklemmen | BAS116 | Ikke Schottky |
| Lader | NSI45020AT1G (CCR 20 mA, 45 V, SOD-123) + TPS7A1601ADGNR (6,62 V, 1 MΩ / 220 kΩ) | 1 kΩ 0805 (R103, DNP, bare VIN ≤ 12 V). NSIC2020JBT3G (120 V, SMB). TPS7A1601DGNR | Mest mulig kobber, se 13 |
| LDO for kommunikasjon | ICW1261A50S3GQ1 (5 V, 65 V, Iq 2,3 µA, SOT-223) | MCP1792T-5002H/DB (samme footprint, Iq 25 µA) | C101 4,7 µF 50 V 1210 |
| RS-485 | ADI MAX3471 + 2 × 10 Ω 0603 (pulsfast) + SM712-klasse TVS + 10 kΩ over A–B | THVD2410V (kun avspørring), TBU i stedet for 10 Ω | Tåler ikke VIN på A/B |
| Nivåskiftere | TXU0304 (RS-485) + 2 × TXU0101 (SDI-12) | SN74LVC1T45 | Ioff og VCC-isolasjon |
| SDI-12 vern | 510 Ω, 7,5 V zener (SOD-123), 1 kΩ 1210 (0,5 W), 220 kΩ, 3,3–6,8 nF, TVS SMAJ28CA (toveis) | | ±24 V kortvarig |
| VIN-vern | SMAJ28CA (toveis) foran SS16, ferritt BLM18PG221 | SS110 (100 V) i stedet for SS16, se 13 | Ingen PTC |
| ESD potmeter | PESD5V0S2BT (SOT-23, to kanaler) | | |
| VIN-deteksjon | TLV3691 (U104) på V_COMM: 2,2 MΩ / 470 kΩ fra VIN_P, referanse 2,2 MΩ / 680 kΩ, utgang 1 MΩ / 680 kΩ til PA0. Bare intern hysterese | VIN_SENSE: 10 MΩ / 680 kΩ til ADC (DNP). 22 MΩ hysterese (R114, DNP) | Ingen strøm fra +2V0 |
| Jord | R115 0 Ω 0603 mellom GND og EARTH | Tas ut for test med flytende GND | Se 10.1 |
| Rekkeklemme | 6-polet skrueklemme, 5,0 mm | Plugbar med skrueflens | Forsiden |
| Programmering | Tag-Connect TC2030 | 1,27 mm header | Forsiden |
| Ekstern kondensator | J102, to hull med 2,54 mm deling (ikke montert) | | For DMH eller annen test |

---

## 15. Neste steg

1. **Mål mekanikken:** skruehodene (posisjon, diameter, høyde).
2. **Varmetest av MCU** på L073- og U083-Nucleo ved 25, 50 og 65 °C (1–2 dager), for å
   bekrefte L0-valget.
3. **Testkupong** for MLCC-lekkasje ved 25 og 65 °C, og eventuelt DMH.
4. **Mål spolesignalet** med anemometerdrift.
5. **Avklar** drifttidskravet ved 65 °C og om kontinuerlig drift med RS-485 er et reelt
   krav. Avgjør MAX3471 eller THVD2410V.
6. **Skjema i KiCad:** rev 0.4 finnes (fire ark under `pcb/`). Gå gjennom VERIFY-punktene
   i symbolbeskrivelsene, særlig MAX3471-pinouten og viaet under den termiske puten på
   TPS62842DGR.
7. **Layout:** kortomriss, hull, keep-out og plassering er lagt inn. Alle SMD-er står på
   baksiden, gruppert etter funksjon, se 12. Mål mekanikken bak kortet før ruting.
8. **Bestill deler med lite lager nå**, særlig ICW1261 (bare LCSC) og MAX3471, se [`bom.md`](bom.md).
9. **Prototype og verifisering:** µA-måling over temperatur, WMO-statistikk mot referanse,
   SDI-12/Modbus mot ekte logger og EMC-forhåndstest.

---

## Vedlegg A: Beregningsskript (`calc/`)

| Skript | Innhold |
|---|---|
| `wind_sampling_sim.py` | Monte Carlo av turbulent vind, propellrespons og pulstog. Telling og periodemåling ved 1 og 4 Hz mot det eksakte WMO-kastet |
| `freq_resolution.py` | Kvantisering per midlingsintervall og signalamplitude mot vindhastighet |
| `energy_model.py` | Strømbudsjett per post og temperatur. Intern eller ekstern komparator, sammenligning av MCU-moduser, og kontinuerlig VIN |
| `mlcc_parts.py` | DC-bias-kurver (Murata/Samsung), indikative priser, areal og lekkasjemodell kalibrert mot KYOCERA AVX |
| `capbank.py` | Dimensjonering av banken ved 6,2 V og 65 °C, lekkasjefølsomhet, MCU og komparator, motstand mot konstantstrøm ved lading, laderen med 1 kΩ (rev 0.3) og med konstantstrømdiode (rev 0.4) foran LDO-en, og superkondensator. Lager figurene i `docs/img/` |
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
- lekkasjens temperaturfaktor (`DT_DECADE`),
- målt MCU-strøm (`energy_model.STOP2_TYP/MAX`, `L0_STOP_*`),
- superkondensatorens lekkasje (`capbank.SUPERCAPS`).

**Kilder** (hentet 2026-12-01/02):

- R.M. Young 05103-90(N), manual og koblingsskjema.
- WMO-No. 8, bind I kapittel 5 og kapittel 1 vedlegg 1.A (2018-utgaven), bind V (2023).
- SDI-12 Specification v1.4 (sdi-12.org, 2023).
- ST: DS14548 (STM32U073), DS14463 (U083), DS14581 (U031), RM0503 rev. 4, ES0602 rev. 3,
  DS10685 (STM32L073), DS12469 (L412) og AN6091.
- TI: SLVSEC6D (TPS62840), SBOS694A (TLV3691), SLLSFO2B (THVD24xxV), TXU0101–0304,
  TIDU628, TIDUAD2.
- ADI: MAX3471 (analog.com/en/products/max3471).
- LDO-er: Hefei Aichuang (ICW) ICW1261-Q1 rev. 1.0, Microchip DS20006229D (MCP1792), TI
  TPS7A16 og TI E2E om TPS7A16A.
- Murata, TDK og Samsung: produktsider med DC-bias-data. Murata GRM-referanseark for IR.
  Murata DMHA14R5V353M4ATA0 (datablad).
- Seiko Instruments: CPH3225A (micro battery/EDLC-katalog 2023).
- D. West, U. Margieh, KYOCERA AVX: «Energy Storage Capacitor Technology Comparison and
  Selection» (`background/energy-storage-capacitor-technology.pdf`).
