# Fastvare: virkemåte

Versjon 0.2 · 2026-12-08 · utkast. Åpne punkter fra 0.1 er avklart, se kapittel 14

Dokumentet beskriver hva fastvaren skal gjøre, før koden skrives. Måleverdier, kommandoer og
registre står i [kommunikasjon.md](kommunikasjon.md). Bakgrunn og strømbudsjett står i
[forstudie.md](forstudie.md), kapittel 4, 5, 9 og 11.

- **(forslag)** må vi bli enige om før koden skrives.
- **(usikker)** må sjekkes i RM0377 eller DS10685, eller måles.

## 1. Oversikt

- **MCU:** STM32L071CZT6. Cortex-M0+ uten FPU, maks 32 MHz, 20 kB RAM, 192 kB flash og 6 kB
  data-EEPROM. VDD 2,0 V, BOR på.
- **Målingen går alltid**, med og uten VIN. RTC vekker MCU-en hvert 0,25 s.
- **Statistikken regnes bare når loggeren spør**, fra et fryst øyeblikksbilde av bufferne.
- **Kommunikasjon bare med VIN.** Uten VIN er V_COMM borte, og hele kommunikasjonsdelen er av.

| Tilstand | Når | CPU | Klokker | Strøm (anslag) |
|---|---|---|---|---|
| Hvile | Mellom vekkingene | Stop | LSE (RTC), LSI (IWDG). LPTIM1 teller pulser uten klokke fra CPU-en | ≈1,4 µA ved 25 °C, pluss ≈0,4 µA for IWDG **(usikker)** |
| Tick | Hvert 0,25 s | Run, noen titalls µs | MSI 2,1 MHz | ≈38 nC per tick |
| Retning | Hvert 4. tick | Sleep, ≈0,2 ms | MSI 2,1 MHz, ADC, TIM6, DMA | ≈0,13 µC per måling |
| Venter på ramme | VIN til stede | Sleep (kapittel 8) | MSI 2,1 MHz, HSI16 til UART | ≈0,1–0,2 mA **(usikker)** |
| Beregning | Ved avspørring | Run, noen ms | HSI16 16 MHz | ≈2 mA i noen ms |

## 2. Klokker

| Klokke | Frekvens | Brukes til |
|---|---|---|
| LSE | 32,768 kHz | RTC (tick) og LPTIM1-filteret. Alltid på. Starter på high drive og går til medium-low etter LSERDY (forstudie 8.7) |
| MSI | 2,1 MHz | SYSCLK ved vekking og i Sleep. Spenningsområde 3 (1,2 V kjerne) |
| HSI16 | 16 MHz | Kjerneklokke for LPUART1 og USART2 med VIN. SYSCLK mens statistikken regnes (område 2) |
| LSI | ≈37 kHz | Watchdog (IWDG). Alltid på |

- Ingen HSE og ingen PLL.
- MCU-en våkner alltid på MSI etter Stop. Den går tilbake til MSI før neste Stop.

## 3. Pinner

| Pinne | Nett | Funksjon | Uten VIN | Med VIN |
|---|---|---|---|---|
| PA0 | VIN_DET | EXTI0 på begge flanker (også WKUP1) | Inngang, ingen pull | Samme |
| PA1 | WD_EXC_SENSE | ADC_IN1 | Analog | Analog |
| PA2 | SDI12_TX | USART2_TX, TXINV | Analog | AF |
| PA3 | SDI12_RX | USART2_RX, RXINV | Analog | AF |
| PA4 | WD_SIG | ADC_IN4. Kort utgang høy for forlading (forstudie 5.2) | Analog | Analog |
| PA6 | WD_EXC_DRV | Utgang. Høy bare under retningsmåling | Lav | Lav |
| PA7 | VIN_SENSE | ADC_IN7. Deleren er DNP | Analog | Analog |
| PA9, PA10 | DBG_TX, DBG_RX | USART1, bare i debug-bygg | Analog | Analog |
| PA13, PA14 | SWDIO, SWCLK | SWD | SWD | SWD |
| PB0 | SDI12_OE | Utgang. Høy bare mens kortet sender på SDI-12 | Lav | Lav / høy |
| PB1 | RS485_DE | LPUART1_DE, styres i maskinvare | Analog | AF |
| PB2 | VIO_EN | Forsyner VIO_COMM gjennom R202 | Lav | Høy |
| PB5 | COMP_OUT | LPTIM1_IN1 | AF | AF |
| PB10 | RS485_TX | LPUART1_TX | Analog | AF |
| PB11 | RS485_RX | LPUART1_RX | Analog | AF |
| PC14, PC15 | OSC32_IN/OUT | LSE | LSE | LSE |
| 18 ubrukte | – | PA5, PA8, PA11, PA12, PA15, PB3, PB4, PB6–PB9, PB12–PB15, PC13, PH0, PH1 | Analog | Analog |

- Analog modus slår av inngangen, så en flytende pinne trekker ingen strøm.
- Uten VIN er VIO_COMM av. Da drives ingen pinne høy mot nivåskifterne.

## 4. Måling i bakgrunnen

```text
RTC-vekking hvert 0,25 s (LSE, nøyaktig 8192 tick). MSI 2,1 MHz:
  c = LPTIM1_CNT                      les to ganger til like (asynkron teller)
  spd[n % 3600] = c - c_forrige       metter på 255
  n = n + 1                           først når samplet er skrevet
  hvert 4. tick:   start retningsmåling
  hvert 240. tick: mål VDD med VREFINT
  tilbake til Stop

Retningsmåling, CPU i Sleep mens den venter:
  PA4 høy i ≈1 µs (forlading), så analog
  PA6 høy (eksitasjon på), TIM6 one-pulse ≈50 µs
  TIM6 TRGO starter ADC: IN4 (SIG), så IN1 (EXC), med oversampling. DMA henter verdiene
  DMA-avbrudd: PA6 lav, ADC av
  dir[m % 900] = 65534 * SIG / EXC    0xFFFF hvis EXC er for lav (ugyldig)
  m = m + 1
  tilbake til Stop
```

- **LPTIM1** teller eksterne flanker på PB5 i Stop. Utgangspunkt: LSE som kjerneklokke med
  digitalt filter. Alternativ: asynkron telling uten filter. Begge testes (forstudie 4.3).
- **Oppvarmingstid ≈50 µs** (τ ≈5 µs, forstudie 5.1). ADC-en klokkes fra PCLK (MSI), så HSI16
  slipper å starte **(usikker)**.
- **Hvorfor Sleep og ikke Stop under retningsmålingen:** ADC, DMA og TIM6 virker ikke i Stop på
  L0. L0 har ingen LPBAM. Sleep i ≈0,2 ms per sekund koster ≈0,1 µA i snitt (forstudie 9.1).
- **ADC-kalibrering** ved oppstart og deretter hver time. Faktoren (CALFACT) lagres i RAM og
  skrives tilbake hver gang ADC-en slås på. Da spiller det ingen rolle om kalibreringen holder
  gjennom Stop. Om tilbakeskrivingen trengs, sjekkes i trinn 3.
- **VREFINT er av i Stop** (ULP, kapittel 10). Før VDD- og temperaturmålingen venter MCU-en i
  Sleep til VREFINT er klar, ≤ 3 ms **(usikker)**. Det skjer én gang i minuttet og ved
  avspørring.

## 5. Ringbuffere

| Buffer | Rate | Type | Lengde | RAM |
|---|---|---|---|---|
| spd | 4 Hz | uint8: pulser per 0,25 s. 255 = 100 m/s | 3600 (15 min) | 3,6 kB |
| dir | 1 Hz | uint16: SIG/EXC × 65534. 0xFFFF = ugyldig | 900 (15 min) | 1,8 kB |

- **Vanlige array og en teller per buffer** (n og m, uint32). Plassen er teller mod lengde.
  Tellerne nullstilles aldri, så antall sampler siden start er alltid kjent.
- **L0 har ingen ringbuffer i maskinvare.** DMA i sirkulær modus virker bare for strømmer fra én
  periferienhet, og ikke i Stop.
- **Rå verdier lagres.** Skala og offset brukes først i beregningen. En ny offset gjelder derfor
  med en gang, også for gamle sampler.
- **15 min** gir 5 min margin mot 10-min vinduet. RAM: 5,4 av 20 kB.

## 6. Øyeblikksbilde

- Ved avspørring fryses tellerne (n_frys og m_frys). Alle 14 verdiene regnes på én gang og
  lagres i et bilde. Målingen fortsetter i bakgrunnen.
- SDI-12 og Modbus har hvert sitt bilde.
- **SDI-12:** nytt bilde ved hver aM!, aMC!, aM1!, aMC1!, aM2! og aMC2!. aD0! og aD1! leser
  siste bilde.
- **Modbus:** nytt bilde når en forespørsel leser måleregistre (0–27 eller 100–113), og
  - forespørselen leser register 0 eller 100, eller
  - bildet er eldre enn 5 s.

  Ellers brukes samme bilde.

| Loggeren leser | Resultat |
|---|---|
| Hele blokken i én forespørsel | Ferske verdier hver gang |
| Blokken i flere deler innen 5 s, fra register 0 eller 100 | Alle deler fra samme bilde |
| Ett register (for eksempel 12) én gang i minuttet | Ferske verdier hver gang |
| Ett register som ikke er 0 eller 100, flere ganger innen 5 s | Inntil 5 s gamle verdier |

## 7. Beregning

Alt regnes fra n_frys og m_frys. Konstantene er 0,098 m/s per Hz og 355° for fullt utslag.

| Nr | Verdi | Beregning |
|---|---|---|
| 1 | Hastighet 3 s | Sum av siste 12 spd / 3 s × 0,098 |
| 2 | Retning 3 s | Vektormiddel av siste 3 dir |
| 3 | MCU-temperatur | Intern sensor, korrigert med VREFINT. Måles når bildet lages |
| 4 | Status | Se kommunikasjon.md, kapittel 3 |
| 5, 7 | Hastighet 2 / 10 min | Sum av siste 480 / 2400 spd / tid × 0,098 |
| 6, 8 | Retning 2 / 10 min | Vektormiddel av siste 120 / 600 dir |
| 9 | Kast | Største sum av 12 spd på rad blant de siste 2400 / 3 s × 0,098 |
| 10 | σ hastighet | Av 600 1-s verdier (sum av 4 spd) |
| 11 | σ retning | Yamartino av siste 600 dir |
| 12 | Driftstid | n / 4, stopper på 65 534 |
| 13 | Potmeter rå | Siste dir / 65534 |
| 14 | Propellfrekvens | Sum av siste 12 spd / 3 s |

- **Retning** = 355° × rå verdi + offset, mod 360.
- **Vektormiddel** med sin/cos fra en tabell og summer i heltall. Flyttall brukes bare i
  sluttverdiene.
- **Ugyldige retningssampler** (0xFFFF) kommer bare ved feil på eksitasjonen. De hoppes over.
  Er ingen sampler i perioden gyldige, mangler verdien.
- **Verdier mangler til bufferne dekker perioden:**
  - 3 s: n ≥ 12 og m ≥ 3.
  - 2 min: n ≥ 480 og m ≥ 120 (SNITT2_MANGLER).
  - 10 min: n ≥ 2400 og m ≥ 600 (SNITT10_MANGLER). Gjelder også kast og standardavvik.
  - Etter 10 min drift er alle verdiene gyldige.
- **Beregningstid:** anslått < 10 ms ved 16 MHz **(usikker, måles)**. SDI-12 gir god tid: svaret
  «a0004» tar 58 ms å sende, og aD0! kommer etter det.

## 8. VIN og kommunikasjon

- **VIN_DET (PA0) gir avbrudd på begge flanker.** Polling trengs ikke.
  - Stigende: PB2 høy (VIO_COMM), UART-pinnene til AF, LPUART1 og USART2 på, mottak med DMA.
  - Fallende: vent til neste tick. Er VIN_DET fortsatt lav, slås alt av, og pinnene settes til
    analog.
  - Ved oppstart leses nivået, fordi VIN kan være der før MCU-en starter.
- **Mottak** med DMA i sirkulær modus.
  - RS-485: IDLE avslutter rammen. Adresse og CRC sjekkes. 3,5-tegnsregelen sjekkes ikke
    strengt **(forslag)**.
  - SDI-12: tegn-match på «!» avslutter kommandoen. Break gir rammefeil og nullstiller mottaket.
- **Sending** med DMA.
  - RS485_DE styres av LPUART1 i maskinvare.
  - SDI12_OE er høy bare mens kortet sender. Timingen (break, marking og svar innen 15 ms)
    følger forstudie 6.3 og må sjekkes mot SDI-12 v1.4 **(usikker)**.
- **Ekko:** begge mottakerne hører kortets egen sending (/RE på MAX3471 ligger på GND).
  Mottakeren slås av mens kortet sender.
- Ny adresse og baud gjelder etter svaret. aXR! starter MCU-en på nytt etter svaret.

**Med VIN:**

| Variant | Mellom rammene | Ved kontinuerlig VIN | Kode |
|---|---|---|---|
| **A: Sleep (valgt)** | Sleep, MSI 2,1 MHz og HSI16 til UART | ≈0,1–0,2 mA i MCU-en, ≈70–100 µA på VIN **(usikker)** | Enkel. Alle baudrater virker |
| B: Stop (reserve) | Stop. LPUART1 vekker på startbit, SDI-12-break vekker via EXTI på PA3 | ≈27 µA på VIN (forstudie 9.2) | Mer kode. Vekketiden utelukker 115 200 baud |

Begge holder kravet på 1 mA. Strømmen i A måles i trinn 5. B bygges bare hvis den må ned.

**Modbus-unntak og adresse 0** står i kommunikasjon.md, kapittel 5.

## 9. Konfigurasjon i EEPROM

| Felt | Standard |
|---|---|
| SDI-12-adresse | `0` |
| Modbus-adresse | 1 |
| Baudkode | 3 (19 200) |
| Retningsoffset | 0,0° |
| Versjon og CRC-16 | – |

- Feil CRC gir standardverdier og SYSTEMFEIL.
- Skrives bare ved endring, og bare med VIN til stede.
- **Serienummeret** lagres ikke. Det er CRC-32 av MCU-ens unike ID (96 bit), skrevet som
  8 heksadesimale tegn. Det brukes i aI!.

## 10. Robusthet

- **Watchdog (IWDG), alltid på.**
  - Tidsavbrudd ≈4 s. LSI varierer mye, så det reelle er ≈2,6–5,7 s **(usikker)**.
  - Fornyes i hovedløkka når et nytt tick er behandlet, ikke i avbruddet. En hovedløkke som
    henger, eller tick som uteblir, gir da omstart. Under LSE-oppstarten fornyes den uten tick.
  - Den kan ikke slås av mellom tickene. IWDG kan ikke stoppes fra programvare når den først
    går, og L0 mangler valget som fryser den i Stop (IWDG_STOP på L4 og U5).
  - LSI og IWDG koster ≈0,4 µA **(usikker)**.
- **HardFault** gir omstart.
- **Lav VDD.**
  - BOR er på. Under 1,9 V (målt med VREFINT) skrives ingenting til EEPROM.
  - ULP og FWU er på: VREFINT er av i Stop, og MCU-en venter ikke på den ved vekking. Uten FWU
    kan hver vekking ta opptil 3 ms ekstra.
  - Om BOR virker i Stop med VREFINT av, er **usikkert**. Det er akseptabelt: POR/PDR virker
    alltid, watchdogen fanger en låst MCU, og uten VIN skrives ingenting til EEPROM.
  - Trinn 1 måler hvilestrømmen med ULP av og på. Trinn 8 tester omstart når VDD faller sakte.
- **LSE ved oppstart.**
  - LSE bruker 1–2 s på å starte, mer i kulde. Målingen starter først da.
  - Kommunikasjonen bruker HSI16 og venter ikke på LSE. Kortet svarer med en gang.
  - Til 3-s snittet er klart, svarer aM! med sekundene som gjenstår. Mens LSE starter, regnes
    det med at den er klar 5 s etter start, så svaret er høyst `a0084`. Service request sendes
    når data er klare.
  - Starter ikke LSE innen 5 s, settes SYSTEMFEIL, og alle måleverdier mangler. Service
    request sendes da med en gang. Kortet svarer fortsatt og prøver LSE igjen.
- **Fastvareoppdatering** bare med SWD (TC2030). Ingen bootloader.

## 11. Programstruktur

| Modul | Ansvar | Test på PC |
|---|---|---|
| CubeMX-kode | Oppstart av klokker, pinner og periferi (LL-drivere) | – |
| power | Moduser, klokkebytte, pinner per modus, Stop eller Sleep | – |
| sampler | RTC-, LPTIM- og ADC-avbrudd. Fyller ringbufferne | Delvis |
| stats | Øyeblikksbilde fra bufferne. Ingen maskinvare | Ja |
| sdi12 | Tolker kommandoer og lager svar. Tynn driver for USART2 | Ja, uten driver |
| modbus | Ramme, CRC og registerkart. Tynn driver for LPUART1 | Ja, uten driver |
| config | EEPROM, CRC og standardverdier | Ja |
| main | Hendelsesløkke. Velger Stop eller Sleep | – |

| Avbruddsprioritet (M0+ har 4 nivåer) | Kilde |
|---|---|
| 0, høyest | RTC-tick |
| 1 | Retningsmåling (DMA) |
| 2 | UART, DMA og EXTI for kommunikasjon |

Beregning og protokoll kjører i hovedløkka. Målingen blir derfor aldri forsinket.

## 12. Verktøy og testing

| Mappe | Innhold | Bygges for |
|---|---|---|
| `sw/WindBoard/` | CubeMX-prosjektet: `WindBoard.ioc`, generert kode (LL) og CMake | MCU |
| `sw/app/` | Kode som bruker maskinvaren: hovedløkke, moduser, avbrudd | MCU |
| `sw/lib/` | Kode uten maskinvare: ringbuffere, sampling, senere statistikk og protokoller | MCU og PC |
| `sw/test/` | Tester for `sw/lib` på PC | PC |
| `sw/tools/` | Generering fra .ioc uten CubeMX-vinduet, og oversikt over oppsettet | – |

- **STM32CubeMX 6.19** med L0-pakken 1.12.4. .ioc-filen er den ene filen der pinner, klokker
  og periferi defineres. Ubrukte pinner settes til analog.
- **Generert kode endres bare i USER CODE-blokkene.** Der står det lite: kall til `sw/app`, og
  rettinger der LL-malene ikke bruker innstillingen i .ioc (RTC-vekketimer, ADC-kanaler).
- **Bygging:** arm-none-eabi-gcc 14.3, CMake og Ninja fra STM32CubeIDE 2.0. Debug og Release.
  Feilsøking i CubeIDE.
- **Tester på PC** med GCC 13.2 fra MSYS2. Koden i `sw/lib` kjenner ikke maskinvaren, så
  statistikk og protokoller kan testes uten kort.
- **Oversikt:** `sw/tools/ioc_view.py` leser .ioc og lager [mcu_oppsett.md](mcu_oppsett.md)
  med pinner, klokker, periferi, DMA, avbrudd og det fastvaren endrer underveis. Bildene
  (`docs/img/mcu_pinout.png` og `mcu_klokker.png`) krever matplotlib.
- **Referanse i Python** for statistikken, med testvektorer fra `calc/wind_sampling_sim.py`.
  C-koden skal gi samme svar.
- **Start på NUCLEO-L073RZ** (samme Cat. 5-brikke) før kortet er ferdig.
- **Strøm måles på et Release-bygg uten probe.** Debug-bygget holder debuggeren i live i Stop,
  og det øker strømmen.

## 13. Trinn

| Trinn | Innhold | Ferdig når |
|---|---|---|
| 1 | CubeMX-prosjekt, LSE, RTC-tick, Stop og alle pinner riktig | Hvilestrøm målt med ULP av og på (≈1,4 µA + IWDG) |
| 2 | LPTIM1-telling og hastighetsbuffer | Riktig antall pulser fra signalgenerator, 1–1000 Hz |
| 3 | Retningsmåling | Støy < 0,1°. Ladning per måling målt. CALFACT sjekket etter Stop |
| 4 | stats med tester på PC | Samme svar som Python-referansen |
| 5 | VIN-deteksjon og SDI-12 | Alle kommandoer virker mot logger eller USB-adapter. Strøm i Sleep med VIN målt |
| 6 | Modbus | Alle registre virker mot en Modbus-master på PC |
| 7 | EEPROM, watchdog, LSE-oppstart uten venting, og feilhåndtering | Konfigurasjonen overlever omstart. Kortet svarer uten krystall |
| 8 | Strømoptimalisering og langtidstest | Driftstid på banken målt. Ren omstart når VDD faller sakte og kommer tilbake |

**Status trinn 1 (2026-12-08):** koden er skrevet og bygger uten advarsler. Ikke testet på
maskinvare, og hvilestrømmen er ikke målt.

- Hovedløkka står i Stop, og RTC vekker den hvert 0,25 s. Watchdogen fornyes etter hvert tick.
- VIN_DET slår kommunikasjonspinnene, VIO_EN og HSI16 av og på, som i kapittel 3.
- Den genererte oppstarten venter på LSE uten tidsgrense. Det rettes i trinn 7.

## 14. Beslutninger (2026-12-08)

| Punkt | Valg | Kapittel |
|---|---|---|
| Med VIN | Sleep (variant A). Stop mellom rammene er reserve | 8 |
| Nytt Modbus-bilde | Når register 0 eller 100 leses, eller bildet er eldre enn 5 s | 6 |
| Watchdog | IWDG alltid på. Kan ikke slås av mellom tickene | 10 |
| Ugyldige retningssampler | Hoppes over. Ingen prosentgrense | 7 |
| Modbus-feil | Unntak 01 for ukjent funksjonskode, 02 for ukjent register. Adresse 0 ignoreres | kommunikasjon.md 5 |
| Serienummer | CRC-32 av MCU-ens unike ID, i aI! | 9 |
| aM! etter kaldstart | Kortet svarer med en gang. ttt regner med LSE klar etter 5 s, høyst `a0084` | 10 |
| ADC-kalibrering | Ved oppstart og hver time. CALFACT skrives tilbake etter hver ADC-på | 4 |
| ULP og FWU | På. BOR i Stop er usikker, men akseptabel | 10 |

**Sjekkes på maskinvare:** strøm i Sleep med VIN (trinn 5), CALFACT etter Stop (trinn 3),
hvilestrøm med ULP av og på (trinn 1), og omstart ved sakte fallende VDD (trinn 8).
