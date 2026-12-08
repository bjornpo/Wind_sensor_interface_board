# Kommunikasjon: SDI-12 og Modbus RTU

Versjon 0.4 · 2026-12-08 · utkast

Punkter merket **(usikker)** er forklart i kapittel 6.

## 1. Oversikt

| | SDI-12 | Modbus RTU (RS-485) |
|---|---|---|
| Standardadresse | `0` | 1 |
| Format | 1200 baud, 7E1 (fast) | 19 200 baud, 8E1. Paritet er fast |
| Adresse endres med | `aAb!` | Register 301 med opplåsing, eller `aXM` over SDI-12 |
| Baud endres med | – | Register 302 med opplåsing, eller `aXM` over SDI-12 |
| Retningsoffset settes med | `aXD+nnn.n!` | Register 303 med opplåsing |

- Begge grensesnittene er aktive samtidig og leverer de samme målingene.
- **Retningsoffset er felles.** Settes den på ett grensesnitt, gjelder den på begge.
- Modbus kan ikke endre noe på SDI-12.
- Konfigurasjonen lagres i EEPROM.

## 2. Måleverdier

- **3 s:** glidende snitt som oppdateres hvert 0,25 s.
- **2 min og 10 min:** glidende snitt over perioden rett før avspørringen.
- **Retning:** vektormiddel (enhetsvektor). Retningsoffset er lagt til.
- **Kast:** høyeste 3-s snitt de siste 10 min.
- **Standardavvik:** hastighet av 1-s verdier, retning etter Yamartino.

| Nr | Måling | Enhet | Oppløsning | SDI-12 | Modbus float | Modbus int |
|---|---|---|---|---|---|---|
| 1 | Vindhastighet, 3 s | m/s | 0,01 | aM! aD0! | 0 | 100 |
| 2 | Vindretning, 3 s | ° | 0,1 | aM! aD0! | 2 | 101 |
| 3 | MCU-temperatur | °C | 0,1 | aM! aD0! | 4 | 102 (int16) |
| 4 | Status (kapittel 3) | – | 1 | aM! aD0! | 6 | 103 |
| 5 | Vindhastighet, 2 min | m/s | 0,01 | aM1! aD0! | 8 | 104 |
| 6 | Vindretning, 2 min | ° | 0,1 | aM1! aD0! | 10 | 105 |
| 7 | Vindhastighet, 10 min | m/s | 0,01 | aM1! aD0! | 12 | 106 |
| 8 | Vindretning, 10 min | ° | 0,1 | aM1! aD0! | 14 | 107 |
| 9 | Kast, 10 min | m/s | 0,01 | aM1! aD1! | 16 | 108 |
| 10 | Standardavvik hastighet, 10 min | m/s | 0,01 | aM1! aD1! | 18 | 109 |
| 11 | Standardavvik retning, 10 min | ° | 0,1 | aM1! aD1! | 20 | 110 |
| 12 | Driftstid siden oppstart | s | 1 | aM2! aD0! | 22 | 111 |
| 13 | Potmeter, rå verdi | 0–1 | 0,0001 | aM2! aD0! | 24 | 112 |
| 14 | Propellfrekvens, 3 s | Hz | 0,1 | aM2! aD0! | 26 | 113 |

- **Modbus int** er heltall = verdi / oppløsning. Alle er uint16, unntatt temperaturen
  (int16). Eksempel: 4,32 m/s = 432.
- **Modbus float** er IEEE 754 float32 i to registre, høyt ord først (ABCD).
- **Driftstiden** stopper på 65 534 s (`0xFFFE`, ≈18 t), på begge grensesnittene.
- **Rå potmeterverdi** er SIG/EXC, før skala og offset.

**Manglende eller ugyldig måling:**

| SDI-12 | Modbus float | Modbus uint16 |
|---|---|---|
| `+999.9` | NaN (`0x7FC00000`) | `0xFFFF` |

Temperaturen (int16) bruker `0x8000`, men den måles ved hver avlesning og mangler i praksis
aldri.

## 3. Statusbyte

| Bit | Verdi | Navn | Betyr |
|---|---|---|---|
| 0 | 1 | WS_WARN | Mulig feil på vindhastigheten |
| 1 | 2 | WD_WARN | Mulig feil på vindretningen |
| 2 | 4 | SNITT2_MANGLER | 2-min snitt finnes ikke (for lite data, for eksempel etter kaldstart) |
| 3 | 8 | SNITT10_MANGLER | 10-min snitt finnes ikke |
| 4 | 16 | SYSTEMFEIL | Intern feil, for eksempel ugyldig konfigurasjon i EEPROM. Standardverdier brukes |
| 5–7 | – | – | Reservert, alltid 0 |

**WS_WARN og WD_WARN** vurderes over hele 10-min perioden, ut fra standardavvikene
(Nr 10 og 11):

| Hastighet (σ) | Retning (σ) | Tolkning | Bit |
|---|---|---|---|
| Står stille (< ≈0,05 m/s) | Varierer (> ≈10°) | Propell eller spole er trolig feil | WS_WARN |
| Varierer (> ≈0,3 m/s) | Står stille (< ≈1°) | Vane eller potmeter er trolig feil | WD_WARN |
| Står stille | Står stille | Vindstille | – |
| Varierer | Varierer | Normal | – |

- Grensene er forslag og settes ved test **(usikker)**.
- Verdiene leveres som målt også når et varsel er satt.
- Mangler 10-min snittet, er begge bitene 0.

## 4. SDI-12

| Kommando | Svar | Funksjon |
|---|---|---|
| `?!` | `a` | Adressespørring (bare én sensor på bussen) |
| `a!` | `a` | Bekreft aktiv |
| `aI!` | `a14VVVVVVVVMMMMMMfffSSSSSSSS` | Identifikasjon. Leverandør V og modell M er **(usikker)** |
| `aAb!` | `b` | Ny SDI-12-adresse `b` |
| `aM!`, `aMC!` | `attt4` | Måling Nr 1–4. `aMC!` gir CRC i svarene |
| `aM1!`, `aMC1!` | `a0007` | Måling Nr 5–11 |
| `aM2!`, `aMC2!` | `a0003` | Måling Nr 12–14 |
| `aD0!`, `aD1!` | `a<verdier>` | Hent verdier, se tabellen i kapittel 2 |
| `aXD!` | `a+ooo.o` | Les retningsoffset |
| `aXD+nnn.n!` | `a+ooo.o` | Vanen peker nå mot nnn.n°. Kortet regner ut og lagrer ny offset |
| `aXV!` | `a+h.h+f.ff` | Maskinvare- og fastvareversjon |
| `aXR!` | `a` | Omstart etter svaret |
| `aXM!` | `a+ddd+b` | Les Modbus-adresse og baudkode |
| `aXM+ddd+b!` | `a+ddd+b` | Sett Modbus-adresse (1–247) og baudkode (kapittel 5) |

- **Ventetid (ttt) for aM!.** Svaret er normalt `a0004`: data er klare med en gang.
  - Etter start svarer kortet med sekundene som gjenstår til 3-s snittet er klart, for
    eksempel `a0024`. Krystallen (LSE) må starte først, så ttt kan bli opptil 8 s (`a0084`).
  - Når 3-s snittet er klart, sender kortet service request (`a`). Det kan komme før ttt.
- **Serienummeret (S) i aI!** er 8 heksadesimale tegn, regnet fra MCU-ens unike ID. Det er
  fast for hvert kort.
- **aM1! og aM2! venter aldri.** Snitt som mangler, leveres som `+999.9`.
- **`aXD+nnn.n!` svarer `+999.9`** hvis offset ikke kan settes.
- Alle svar slutter med `<CR><LF>`. Det er utelatt i eksemplene.

```text
0M!          ->  00004
0D0!         ->  0+4.32+213.5+21.4+0
0M1!         ->  00007
0D0!         ->  0+4.01+210.2+3.87+208.9
0D1!         ->  0+7.65+0.82+12.4
0M2!         ->  00003
0D0!         ->  0+3600+0.6014+44.1

0MC!         ->  00004                 med CRC
0D0!         ->  0+4.32+213.5+21.4+0DGH

0M!          ->  00024                 kaldstart: 2 s igjen
             ->  0                     service request
0D0!         ->  0+4.32+213.5+21.4+12  status 12: 2-min og 10-min mangler

0XD+270.0!   ->  0+82.7                ny offset, gjelder også på Modbus
0XM+5+2!     ->  0+5+2                 Modbus-adresse 5, 9600 baud
```

## 5. Modbus RTU

**Funksjonskoder:** 03 og 04 (les, samme kart), 06 og 16 (skriv).

**Adresser** er protokolladresser (0-basert). Register 40001 + adresse i «4xxxx»-notasjon.

| Adresse | Navn | Type | Tilgang | Innhold |
|---|---|---|---|---|
| 0–27 | Måleverdier | float32 | R | Nr 1–14, se kapittel 2 |
| 100–113 | Måleverdier | uint16/int16 | R | Nr 1–14, se kapittel 2 |
| 200 | HW_REV | uint16 | R | Maskinvarerevisjon × 10 (rev 0.4 = 4) |
| 201 | FW_VER | uint16 | R | Fastvareversjon × 100 (1.03 = 103) |
| 202–203 | TEST_F | float32 | R | Alltid 123,456 (`0x42F6E979`) |
| 204–205 | TEST_NAN | float32 | R | Alltid NaN (`0x7FC00000`) |
| 300 | UNLOCK | uint16 | W | `0xA55A` låser opp 301–303 i 30 s |
| 301 | MB_ADR | uint16 | R/W, låst | Modbus-adresse 1–247. Standard 1 |
| 302 | MB_BAUD | uint16 | R/W, låst | Baudkode, se under. Standard 3 |
| 303 | WD_KAL | uint16 | W, låst | Retningen vanen peker mot nå × 10. Kortet regner ut ny offset, som `aXD+` |
| 304 | WD_OFFSET | uint16 | R | Retningsoffset × 10 |

| Baudkode | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| Baud | 4800 | 9600 | 19 200 (standard) | 38 400 | 57 600 **(usikker)** | 115 200 **(usikker)** |

- **Endre adresse, baud eller offset:** skriv `0xA55A` til 300, og deretter 301, 302 eller
  303 innen 30 s.
  - Låsen lukkes etter én skriving.
  - Ny adresse og baud gjelder etter at svaret er sendt.
- **Øyeblikksbilde.** Måleverdiene (0–27, 100–113) leses fra et fryst bilde. Nytt bilde tas
  når en forespørsel leser register 0 eller 100, eller når bildet er eldre enn 5 s. Les derfor
  blokken fra register 0 eller 100, så kommer alle delene fra samme bilde.
- **Adresse 0 (kringkasting) ignoreres.** Kortet svarer ikke og utfører ingenting.

| Unntak | Når |
|---|---|
| 01 | Ukjent funksjonskode (alt annet enn 03, 04, 06 og 16) |
| 02 | Register som ikke finnes i kartet, også om bare en del av området mangler |
| 03 | Ugyldig verdi, eller skriving til 301–303 uten opplåsing |
| 06 | Måleverdier (0–27, 100–113) lest før 3-s snittet er klart, 3–8 s etter start. Spør igjen |

```text
Les Nr 1–4 som float (4,32 m/s, 213,5°, 21,4 °C, status 0):
->  01 03 00 00 00 08 44 0C
<-  01 03 10 40 8A 3D 71 43 55 80 00 41 AB 33 33 00 00 00 00 92 6D

Les Nr 1–4 som heltall (432, 2135, 214, 0):
->  01 03 00 64 00 04 05 D6
<-  01 03 08 01 B0 08 57 00 D6 00 00 70 AC

Samme, før 3-s snittet er klart etter start:
<-  01 83 06 C1 32

Les testflyttallet (123,456):
->  01 03 00 CA 00 02 E4 35
<-  01 03 04 42 F6 E9 79 80 0B

Sett adresse 5:
->  01 06 01 2C A5 5A B2 94          lås opp
->  01 06 01 2D 00 05 D8 3C          ny adresse, gjelder etter svaret
```

## 6. Åpne punkter

- **57 600 og 115 200 baud.**
  - MAX3471 er bare spesifisert til 64 kbit/s, så 115 200 er utenfor databladet og krever en
    annen transceiver. 57 600 må testes med lang kabel.
  - MCU-en står i Sleep så lenge VIN er der, så vekketiden fra Stop begrenser ikke baudraten.
- **Grensene for WS_WARN og WD_WARN** settes ved test. En vane som står i dødsonen i
  10 min, kan gi WD_WARN, men det er lite sannsynlig med vanlig turbulens.
- **aI!:** leverandør (8 tegn) og modell (6 tegn) er ikke bestemt.
- **SDI-12 v1.4:** grensen på 35 tegn per aD-svar bør sjekkes mot spesifikasjonen. Lengste
  svar her er 26 tegn.
