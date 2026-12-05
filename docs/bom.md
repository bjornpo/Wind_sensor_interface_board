# BOM: grensesnittkort for RM Young 05103, skjema rev 0.4

Pris og lager er hentet **4.–5. desember 2026**. Priser er i USD, uten mva. og frakt.

- **LCSC:** tallene er lest direkte på lcsc.com.
- **DigiKey:** digikey.com stoppet nettleseren med en Cloudflare-sjekk. Tallene kommer derfor
  fra serverhentede sider der verdiene er hentet ut av et sammendrag. De er merket **(s)** og
  må sjekkes på produktsiden før bestilling.

Delene som kom inn med forstudie v0.8 (komponentbytte for plass) er ikke prissjekket ennå.
De er merket «ikke hentet».

Pris «1 / 10+» er stykkpris ved 1 og ved 10 eller flere. Der LCSC har minstekvantum (5+, 50+
eller 100+), står det i parentes. **Fet 0** betyr at delen er tom på lager.

## Sammendrag

| | LCSC | DigiKey |
|---|---:|---:|
| Komponenter per kort, ved 10 kort | **≈20 $** | **≈51 $** |
| Største post | MLCC-banken 5,4 $ | MLCC-banken ≈19 $ (og tom på lager) |
| Nest største | STM32L071CZT6 4,3 $ | MAX3471 8,9 $ |

Kretskort, frakt og minstekvantum for motstander kommer i tillegg. LCSC selger 0603-motstander i
strimler på 100, ≈0,2–0,4 $ per verdi.

- **43 unike bestillingslinjer** monteres. Det er sju DNP-plasser. J201, J102, testpunktene og
  ledningshullene har ingen deler.
- **Alt kan loddes for hånd.** Det er ingen SON-, DFN-, X1SON- eller WCSP-kapsler igjen. Se
  [Håndlodding](#håndlodding).
- **Kjøp fra LCSC.** DigiKey er dobbelt så dyr og mangler flere deler akkurat nå, se
  [Lagerrisiko](#lagerrisiko).

## Stykkliste

Motstander er Yageo RC0603FR-07 (1 %, 0603) når ikke annet står. Alle 100 nF er samme 50 V
X7R-del, og alle 10 µF er samme 16 V X5R 0805-del.

### IC-er

| Ref. | Ant. | Funksjon | Kapsel | MPN | LCSC: kode · lager · pris 1 / 10+ | DigiKey: PN · lager · pris 1 / 10 | Lodding |
|---|---:|---|---|---|---|---|---|
| U201 | 1 | MCU | LQFP-48, 0,5 mm | STM32L071CZT6 | C503094 · 73 · 4,98 / 4,27 | 497-17498-ND · 13 620 · 5,84 / 4,43 (s) | Middels |
| (alt.) | | MCU, 128 kB flash | LQFP-48 | STM32L071CBT6 | C79758 · 1 686 · 3,53 / 3,08 | ikke sjekket | Middels |
| U101 | 1 | LDO 5 V, 65 V, Iq 2,3 µA | SOT-223 | ICW1261A50S3GQ1 | C19271479 · 4 505 · 0,36 / 0,355 | Finnes ikke | Lett |
| (alt.) | | LDO 5 V, 70 V, Iq 25 µA, samme footprint | SOT-223 | MCP1792T-5002H/DB | C622663 · **9** · 1,14 | MCP1792T-5002H/DBCT-ND · 51 882 · 0,45 (s) | Lett |
| U102 | 1 | LDO, justerbar, 60 V | MSOP-8 med pute | TPS7A1601ADGNR | C6886485 · 602 · 2,79 / 2,38 | 296-TPS7A1601ADGNRCT-ND · 4 214 · 3,45 / 2,59 (s) | Middels |
| (alt.) | | Samme, eldre versjon | MSOP-8 med pute | TPS7A1601DGNR | C55770 · **11** · 3,60 / 2,90 | 296-30203-1-ND · **0** (2 500 ventet 10.12.2026) · 4,12 / 3,12 (s) | Middels |
| U103 | 1 | Buck 2,0 V | HVSSOP-8 med pute | TPS62842DGRR | C2873354 · 36 497 · 0,46 / 0,41 | 296-TPS62842DGRRCT-ND · 10 585 · 2,34 / 1,73 (s) | Middels |
| U104, U301 | 2 | Komparator (VIN-deteksjon, spole) | SC-70-5 | TLV3691IDCKR | C180352 · 5 472 · 0,82 / 0,67 | 296-37910-1-ND · 62 953 · 1,36 / 0,99 (s) | Middels |
| U401 | 1 | RS-485 | MSOP-8 | MAX3471EUA+ (T) | C27462 (+T) · 4 758 · 2,62 / 2,21 | MAX3471EUA+-ND · 6 710 · 11,35 / 8,89 (s) | Middels |
| U402 | 1 | Nivåskift, 4 kanaler | TSSOP-14 | TXU0304PWR | C4364118 · 2 401 · 0,64 / 0,55 | 296-TXU0304PWRCT-ND · 10 044 · 0,99 / 0,71 (s) | Middels |
| U403, U404 | 2 | Nivåskift, 1 kanal | SC-70-6 | TXU0101DCKR | C5217868 · 7 478 · 0,50 / 0,42 | 296-TXU0101DCKRCT-ND · 27 036 · 0,77 / 0,55 (s) | Middels |

### Dioder og vern

| Ref. | Ant. | Funksjon | Kapsel | MPN | LCSC | DigiKey | Lodding |
|---|---:|---|---|---|---|---|---|
| D105 | 1 | Konstantstrøm 20 mA, 45 V | SOD-123 | NSI45020AT1G (onsemi) | ikke hentet | ikke hentet | Lett |
| D101 | 1 | Schottky 60 V, 1 A | SMA | SS16-E3/61T | C183023 · 39 935 · 0,086 (5+) / 0,069 (50+) | SS16-E3/61TGICT-ND · 97 297 · 0,49 / 0,30 (s) | Lett |
| D102, D403 | 2 | TVS 28 V, toveis | SMA | SMAJ28CA-13-F | ikke hentet | ikke hentet | Lett |
| D103, D303 | 2 | Lavlekkasjediode, to i serie | SOT-23 | BAV199,215 (Nexperia) | ikke hentet | ikke hentet | Lett |
| D305 | 1 | ESD, dobbel, toveis 5 V | SOT-23 | PESD5V0S2BT,215 | C49338 · 12 690 · 0,082 (5+) / 0,064 (50+) | 1727-3840-1-ND · **0** (ventet 2.6.2027) · 0,66 / 0,41 (s) | Lett |
| D401 | 1 | TVS RS-485 (−7/+12 V) | SOT-23 | SM712-02HTG (Littelfuse) | C172881 · 59 590 · 0,31 (5+) / 0,24 (50+) | PN ikke funnet, ≈1,36 (s) | Lett |
| D402 | 1 | Zener 7,5 V | SOD-123 | MMSZ5236BT1G | C82324 · 22 510 · 0,038 (10+) | MMSZ5236BT1GOSCT-ND · **54** · 0,18 / 0,11 (s) | Lett |

### Spoler, ferritter og krystall

| Ref. | Ant. | Funksjon | Kapsel | MPN | LCSC | DigiKey | Lodding |
|---|---:|---|---|---|---|---|---|
| FB101 | 1 | Ferritt 220 Ω | 0603 | BLM18PG221SN1D | C80165 · 70 250 · 0,015 (50+) | 490-5221-1-ND · 103 178 · 0,14 / 0,10 (s) | Middels |
| L101 | 1 | 2,2 µH | 2016 (0806) | DFE201610E-2R2M=P2 | C337891 · 2 745 · 0,13 (5+) / 0,10 (50+) | 490-17728-1-ND · 547 · 0,25 / 0,21 (s) | Krevende |
| Y201 | 1 | 32,768 kHz, CL 6 pF | 3215 | ABS07-120-32.768KHZ-T | C1985240 · 6 719 · 0,61 / 0,49 | 535-11937-1-ND · 60 405 · 0,94 / 0,82 (s) | Middels |
| (alt.) | | 32,768 kHz, CL 6 pF, ESR 40 kΩ | 3215 | NX3215SE-32.768K-STD-MUA-19 | C5702384 · **0** · 1,37 | 644-STDMUA19-32.768KCT-ND · 16 471 · 0,96 / 0,83 (s) | Middels |

### Kondensatorer

| Ref. | Ant. | Verdi | Kapsel | MPN | LCSC | DigiKey | Lodding |
|---|---:|---|---|---|---|---|---|
| C110–C139 | 30 | 47 µF 16 V X5R | 1210 | GRM32ER61C476KE15L | C77101 · 123 430 · 0,25 (5+) / 0,21 (50+) / 0,18 (150+) | 490-6539-1-ND · **0** (1 000 ventet 21.4.2027), NFND · 1,35 / 0,88 (s) | Lett |
| (alt.) | | 47 µF 16 V X5R | 1210 | CL32A476KOJNNNE | C2932477 · 8 656 · 0,38 / 0,28 | 1276-3376-1-ND · **0** · 0,87 / 0,55 (s) | Lett |
| C103, C106–C108, C204, C205 | 6 | 10 µF 16 V X5R | 0805 | CL21A106KOQNNNE | C1713 · 224 520 · 0,094 (20+) | Utgått hos DigiKey, og det samme gjelder GRM21BR61C106KE15L (s). Velg en annen 10 µF 16 V X5R 0805 der | Lett |
| C102, C104, C109, C143, C201–C203, C206, C207, C302, C303, C401–C405 | 16 | 100 nF 50 V X7R | 0603 | CL10B104KB8NNNC | C1591 · 741 100 · 0,0065 (100+) | 1276-1000-1-ND · **0** (restordre) · 0,10 / 0,032 (s) | Middels |
| C101 | 1 | 4,7 µF 50 V X7R | 1210 | CL32B475KBUYNNE | C170099 · 65 105 · 0,12 (5+) / 0,096 (50+) | ikke sjekket | Lett |
| C105 | 1 | 1 µF 50 V X7R | 1206 | CL31B105KBHNNNE | C1848 · 283 340 · 0,050 (10+) | 1276-1068-1-ND · **0** · 0,17 / 0,10 (s). GRM31CR71H105KA61L: 247 284 på lager (s) | Lett |
| C142, C301, C304, C305 | 4 | 1 nF C0G | 0603 | CL10C102JB8NNNC | C163508 · 107 900 · 0,009 (50+) | 1276-1091-1-ND · 1 002 · 0,11 / 0,037 (s) | Middels |
| C406 | 1 | 3,3 nF C0G | 0603 | GRM1885C1H332JA01D | C77036 · 3 850 · 0,023 (50+) | 490-6385-1-ND · 55 306 · 0,11 / 0,059 (s) | Middels |
| C208, C209 | 2 | 6,8 pF C0G | 0603 | CL10C6R8CB8NNNC | C318672 · 52 400 · 0,0042 (100+) | 110 335 på lager (s). PN og pris ikke hentet | Middels |

### Motstander

| Ref. | Ant. | Verdi | MPN | LCSC: kode · lager · pris (100+) | DigiKey: PN · lager · pris 1 / 10 |
|---|---:|---|---|---|---|
| R101, R104, R403 | 3 | 1 MΩ | RC0603FR-071ML | C105578 · 3 266 600 · 0,0020 | 311-1.00MHRCT-ND · 1 293 034 · 0,10 / 0,028 (s) |
| R102, R117 | 2 | 680 kΩ | RC0603FR-07680KL | C137690 · 327 000 · 0,0028 | 311-680KHRCT-ND · **0** (ventet 21.12.2026) (s) |
| R106, R405 | 2 | 220 kΩ | RC0603FR-07220KL | C123420 · 694 800 · 0,0031 | 311-220KHRCT-ND · 62 872 (s) |
| R309 | 1 | 10 MΩ | RC0603FR-0710ML | C114606 · 3 273 000 · 0,0024 | 311-10.0MHRCT-ND · 283 288 (s) |
| R303, R304 | 2 | 22 MΩ 5 % | 0603WAJ0226T5E (UNI-ROYAL) | C33143 · 5 200 · 0,0052. Yageo RC0603JR-0722ML er tom hos LCSC | 13-RC0603JR-0722MLCT-ND (Yageo) · 23 053 · 0,17 / 0,086 (s) |
| R112, R116 | 2 | 2,2 MΩ | RC0603FR-072M2L | C137747 · 4 800 · 0,0031 | ikke sjekket |
| R108 | 1 | 909 Ω | RC0603FR-07909RL | C137673 · 3 600 · 0,0030 | 311-909HRCT-ND · 83 155 (s) |
| R201, R401, R407 | 3 | 10 kΩ | RC0603FR-0710KL | C98220 · 2 111 500 · 0,0023 | 311-10.0KHRCT-ND · 1 437 507 (s) |
| R202, R306 | 2 | 100 Ω | RC0603FR-07100RL | C105588 · 6 405 500 · 0,0021 | 311-100HRCT-ND · 483 063 (s) |
| R307, R308 | 2 | 1 kΩ | RC0603FR-071KL | C22548 · 10 379 100 · 0,0036 | 311-1.00KHRCT-ND · 179 060 (s) |
| R402 | 1 | 100 kΩ | RC0603FR-07100KL | C14675 · 7 648 400 · 0,0019 | 311-100KHRCT-ND · **0** (ventet 21.12.2026) (s) |
| R404 | 1 | 510 Ω | RC0603FR-07510RL | C114670 · 68 900 · 0,0019 | 311-510HRCT-ND · 53 075 (s) |
| R107, R109, R115 | 3 | 0 Ω | RC0603JR-070RL | C95177 · 1 592 300 · 0,0018 | ikke hentet |
| R113, R301, R302 | 3 | 470 kΩ, 0805, pulsfast | ERJ-P06F4703V (Panasonic) | ikke hentet | ikke hentet |
| R406 | 1 | 1 kΩ 0,5 W, 1210 | RC1210FR-071KL | ikke hentet | ikke hentet |
| R408, R409 | 2 | 10 Ω, 0603, pulsfast | ERJ-PA3F10R0V (Panasonic) | ikke hentet | ikke hentet |

### Mekanikk

| Ref. | Ant. | Funksjon | MPN | LCSC | DigiKey | Lodding |
|---|---:|---|---|---|---|---|
| J101 | 1 | Skrueklemme, 6-polet, 5,08 mm | Phoenix MKDS 1,5/ 6-5,08 (1715763) | Ikke på LCSC. Tilsvarende: DORABO DB128V-5.08-6P-GN-S, C2915642 · 35 704 · 0,59 / 0,51. Sjekk at den passer fotavtrykket | Ikke funnet i søket | Lett (THT) |

### Ikke montert (DNP) og uten del

| Ref. | Hva | Merknad |
|---|---|---|
| R103 | 1 kΩ 0805 (RC0805FR-071KL) | Motstandsalternativ til D105, bare for test ved VIN ≤ 12 V. Monter én av dem |
| R105 | 1,69 MΩ (RC0603FR-071M69L) | Bare med DMH-superkondensator på J102. LCSC C482647 · 1 600. DigiKey 4 038 (s) |
| R305 | 10 MΩ | Ekstra hysterese på komparatoren, hvis testen viser behov |
| R114 | 22 MΩ 5 % (samme del som R303/R304) | Ekstra hysterese på VIN-deteksjonen (0,5 V), hvis prototypen pendler |
| R110, R111, C141 | 10 MΩ, 680 kΩ (0603), 100 nF | VIN_SENSE: måling av VIN med ADC (PA7), bare for diagnostikk. Samme deler som i stykklisten |
| J102 | Stiftlist 1 × 2, 2,54 mm, eller ledninger rett i hullene | Ekstern kondensator ved test, for eksempel Murata DMHA14R5V353M4ATA0. Ikke i BOM |
| J201, TP101–TP301, J301–J306, H1–H3 | Tag-Connect-puter, testpunkter, ledningshull, monteringshull | Ingen del å kjøpe |

## Er noe unødvendig dyrt?

| Del | Pris (LCSC / DigiKey) | Vurdering |
|---|---|---|
| **MLCC-banken, 30 × 47 µF** | 5,4 / ≈19 $ | Den er selve energilageret og kan ikke kuttes uten å korte driftstiden. Kjøp den hos LCSC. DigiKey har ingen 47 µF 16 V 1210 X5R på lager nå. |
| **MAX3471** | 2,2 / 8,9 $ | Den eneste RS-485-transceiveren funnet som mottar med ≈1,6 µA. Alternativene trekker mA ved kontinuerlig VIN. Behold den, men kjøp hos LCSC. |
| **TPS7A1601A** (U102) | 2,4 / 2,6 $ | 60 V og justerbar. U101 er byttet fra TPS7A1650 (4,9 $) til ICW1261 (0,36 $). En fast 6,6 V-LDO med 60 V og µA-Iq er ikke funnet. |
| **STM32L071CZT6** | 4,3 / 4,4 $ | **Anbefaler STM32L071CBT6.** Den har samme pinner og kapsel, med 128 kB flash i stedet for 192 kB. Den koster ≈1,2 $ mindre, og LCSC har 1 686 mot 73 på lager. Modbus, SDI-12 og måling får god plass i 128 kB. Bekreft RAM og EEPROM i databladet før bytte. |
| **TPS62842** | 0,41 / 1,73 $ | Bare dyr hos DigiKey. |

Resten koster under 1 $ per linje.

## Gjenbruk av verdier (gjort i rev 0.4)

- **100 nF:** 16 stk, én del (CL10B104KB8NNNC, 50 V). C206 er endret fra 10 nF, og C102 bruker
  samme del.
- **10 µF 16 V 0805:** 6 stk, én del. Erstatter 2,2 µF, 4,7 µF, 1 µF og tre forskjellige 10 µF
  (C103, C106, C107, C108, C204 og C205).
- **Ferritter:** bare FB101 (BLM18PG221, 0603) er igjen. FB201 er fjernet i v0.8.
- **Motstander:**
  - 1 MΩ dekker R101, R104 og R403.
  - 680 kΩ dekker R102 og R117 (og R111, DNP).
  - 220 kΩ dekker R106 og R405. R405 er endret fra 200 kΩ; SDI-12 krever 160–360 kΩ.
  - 10 MΩ dekker R309 (og R110, DNP).
  - 2,2 MΩ dekker R112 og R116, og 470 kΩ 0805 (pulsfast) dekker R113, R301 og R302.
  - 0 Ω 0603 dekker R107, R109 og R115.
  - Laderdeleren er endret fra 1,1 MΩ / 243 kΩ til 1 MΩ / 220 kΩ (6,62 V).
  - Utgangsdeleren for VIN_DET er endret fra 680 kΩ / 430 kΩ til 1 MΩ / 680 kΩ.
- **Komparator:** U104 (VIN-deteksjon) er samme TLV3691 som U301, og C142 er samme 1 nF C0G.
- **Dioder:**
  - BAV199 (to dioder i SOT-23) erstatter tre BAS116. D303 er begge spoleklemmene, og D103
    bruker den ene dioden.
  - D102 og D403 er samme SMAJ28CA.
- **ESD på potmeteret:** én PESD5V0S2BT (SOT-23, to kanaler) erstatter to TPD1E01B04 (X1SON
  0,6 × 1 mm).
- **Jord:** RC-leddet 1 MΩ ∥ 4,7 nF (2 kV 1808) mellom GND og EARTH er fjernet, se forstudien
  kapittel 10. Referansene R114 og C142 brukes nå i VIN-deteksjonen.

Mer å hente er det lite av. De resterende enkeltverdiene har egne krav: 909 Ω (VSET), 22 MΩ
(bias), 470 kΩ 0805 pulsfast (ESD), 510 Ω (SDI-12), 1 kΩ 1210 (feilkobling), 10 Ω pulsfast
(RS-485) og 100 kΩ (DE nede med lekkasje).

## Lagerrisiko

| Del | Status 4.12.2026 | Tiltak |
|---|---|---|
| **ICW1261A50S3GQ1** (U101) | LCSC 4 505, ikke hos DigiKey | MCP1792T-5002H/DB på samme footprint (DigiKey 51 882) |
| TPS7A1601ADGNR (U102) | LCSC 602, DigiKey 4 214 | Greit. TPS7A1601DGNR passer også (LCSC 11, DigiKey 0) |
| STM32L071CZT6 | LCSC 73, DigiKey 13 620 | Bytt til L071CBT6 (LCSC 1 686) |
| 47 µF 16 V 1210 | LCSC 123 430 (Murata), DigiKey 0 for både Murata og Samsung | Kjøp hos LCSC |
| 10 µF 16 V 0805 | Samsung-delen er utgått hos DigiKey | Kjøp hos LCSC, eller velg en annen 0805-del hos DigiKey |
| PESD5V0S2BT | DigiKey restordre til juni 2027 | LCSC 12 690 |
| MMSZ5236BT1G | DigiKey 54 | LCSC 22 510 |
| NSI45020AT1G, BAV199, SMAJ28CA, ERJ-P06/ERJ-PA3 | Ikke sjekket | Vanlige deler. Sjekk lager før bestilling |

## Håndlodding

Alt kan loddes for hånd med vanlig loddebolt, fluss og pinsett. Det er ingen SON-, DFN-,
X1SON- eller WCSP-kapsler igjen.

| Grad | Deler | Råd |
|---|---|---|
| **Lett** | 1206, 1210, SOT-23, SOT-223 (U101), SOD-123, SMA og 0805 | |
| **Middels** | 0603, SC-70-5/6 (U104, U301, U403, U404), TSSOP-14 (U402), MSOP-8 (U401), LQFP-48 0,5 mm (U201), krystall 3215 (Y201) | Drag-lodding med mye fluss på LQFP og TSSOP. Fortinn den ene puten først på krystallen. |
| **Middels, med pute under** | U102 (MSOP-8 med pute) og U103 (HVSSOP-8 med pute) | Legg 3–5 vias, eller ett hull på 0,8–1,0 mm, i den termiske puten. Da kan puten loddes fra baksiden med loddebolt. Alternativt brukes varmluft eller varmeplate. |
| **Krevende** | L101 (DFE201610E, 2,0 × 1,6 mm, terminaler under) | Fortinn putene, legg på fluss og bruk varmluft. Gjør putene litt lengre enn spolen i layouten, så de kan nås med loddebolt. |
