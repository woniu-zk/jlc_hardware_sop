# AO3400A — Schematic Design Guide

Designator: `Q6` | LCSC: `C20917` | Variant: `AO3400A (SOT23)`

> [!WARNING]
> - **Missing Source (`marking_code`)**: The 5-page AOS AO3400A Rev 3 (Dec 2011) datasheet does not specify an alphanumeric top-marking code (p.1 Top View 3D drawing shows only the AOS logo and Pin 1 index dot).

## 1. Pinout & ERC Summary

- **Package**: `SOT23` | **Pin Count**: `3` | **Exposed Pad**: `False`
- **ERC Unused Pin Actions**:
  - `see_note`: 1(G)

> Complete 13-column pinout (including voltage ratings, power domains, default states, and mandatory wiring notes): see [pins.csv](pins.csv).

## 2. Absolute Maximum Ratings

| Parameter | Symbol | Min | Max | Unit | Condition | Source |
| --- | --- | --- | --- | --- | --- | --- |
| Drain-Source Voltage | VDS |  | 30 | V | TA=25°C | p.1 Absolute Maximum Ratings Table |
| Gate-Source Voltage | VGS |  | ±12 | V | TA=25°C | p.1 Absolute Maximum Ratings Table |
| Continuous Drain Current (TA=25°C) | ID |  | 5.7 | A | TA=25°C | p.1 Absolute Maximum Ratings Table |
| Continuous Drain Current (TA=70°C) | ID |  | 4.7 | A | TA=70°C | p.1 Absolute Maximum Ratings Table |
| Pulsed Drain Current | IDM |  | 30 | A | Note C: repetitive rating, pulse width limited by TJ(MAX)=150°C | p.1 Absolute Maximum Ratings Table |
| Power Dissipation (TA=25°C) | PD |  | 1.4 | W | TA=25°C, Note B (based on TJ(MAX)=150°C, t ≤ 10s RθJA) | p.1 Absolute Maximum Ratings Table |
| Power Dissipation (TA=70°C) | PD |  | 0.9 | W | TA=70°C, Note B (based on TJ(MAX)=150°C, t ≤ 10s RθJA) | p.1 Absolute Maximum Ratings Table |
| Junction and Storage Temperature Range | TJ, TSTG | -55 | 150 | °C |  | p.1 Absolute Maximum Ratings Table |

## 3. Thermal Parameters

| Parameter | Symbol | Min | Typ | Max | Unit | Notes | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Maximum Junction-to-Ambient (t ≤ 10s) | RθJA |  | 70 | 90 | °C/W | Basis for PD=1.4W rating at TA=25°C (Note B) | p.1 Thermal Characteristics Table |
| Maximum Junction-to-Ambient (Steady-State) | RθJA |  | 100 | 125 | °C/W | RθJA is sum of RθJL and lead-to-ambient thermal impedance | p.1 Thermal Characteristics Table |
| Maximum Junction-to-Lead (Steady-State) | RθJL |  | 63 | 80 | °C/W |  | p.1 Thermal Characteristics Table |

## 4. Key Electrical Characteristics

| Parameter | Symbol | Condition | Min | Typ | Max | Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Drain-Source Breakdown Voltage | BVDSS | ID=250µA, VGS=0V | 30 |  |  | V | p.2 Electrical Characteristics Table (Static Parameters) |
| Zero Gate Voltage Drain Current (TJ=25°C) | IDSS | VDS=30V, VGS=0V |  |  | 1 | µA | p.2 Electrical Characteristics Table (Static Parameters) |
| Zero Gate Voltage Drain Current (TJ=55°C) | IDSS | VDS=30V, VGS=0V, TJ=55°C |  |  | 5 | µA | p.2 Electrical Characteristics Table (Static Parameters) |
| Gate-Body Leakage Current | IGSS | VDS=0V, VGS=±12V |  |  | 100 | nA | p.2 Electrical Characteristics Table (Static Parameters) |
| Gate Threshold Voltage | VGS(th) | VDS=VGS, ID=250µA | 0.65 | 1.05 | 1.45 | V | p.2 Electrical Characteristics Table (Static Parameters) |
| On State Drain Current | ID(ON) | VGS=4.5V, VDS=5V | 30 |  |  | A | p.2 Electrical Characteristics Table (Static Parameters) |
| Static Drain-Source On-Resistance (VGS=10V, TJ=25°C) | RDS(ON) | VGS=10V, ID=5.7A |  | 18 | 26.5 | mΩ | p.2 Electrical Characteristics Table (Static Parameters) |
| Static Drain-Source On-Resistance (VGS=10V, TJ=125°C) | RDS(ON) | VGS=10V, ID=5.7A, TJ=125°C |  | 28 | 38 | mΩ | p.2 Electrical Characteristics Table (Static Parameters) |
| Static Drain-Source On-Resistance (VGS=4.5V) | RDS(ON) | VGS=4.5V, ID=5A |  | 19 | 32 | mΩ | p.2 Electrical Characteristics Table (Static Parameters) |
| Static Drain-Source On-Resistance (VGS=2.5V) | RDS(ON) | VGS=2.5V, ID=3A |  | 24 | 48 | mΩ | p.2 Electrical Characteristics Table (Static Parameters) |
| Forward Transconductance | gFS | VDS=5V, ID=5.7A |  | 33 |  | S | p.2 Electrical Characteristics Table (Static Parameters) |
| Diode Forward Voltage | VSD | IS=1A, VGS=0V |  | 0.7 | 1 | V | p.2 Electrical Characteristics Table (Static Parameters) |
| Maximum Body-Diode Continuous Current | IS | TJ=25°C |  |  | 2 | A | p.2 Electrical Characteristics Table (Static Parameters) |
| Input Capacitance | Ciss | VGS=0V, VDS=15V, f=1MHz |  | 630 |  | pF | p.2 Electrical Characteristics Table (Dynamic Parameters) |
| Output Capacitance | Coss | VGS=0V, VDS=15V, f=1MHz |  | 75 |  | pF | p.2 Electrical Characteristics Table (Dynamic Parameters) |
| Reverse Transfer Capacitance | Crss | VGS=0V, VDS=15V, f=1MHz |  | 50 |  | pF | p.2 Electrical Characteristics Table (Dynamic Parameters) |
| Gate Resistance | Rg | VGS=0V, VDS=0V, f=1MHz | 1.5 | 3 | 4.5 | Ω | p.2 Electrical Characteristics Table (Dynamic Parameters) |
| Total Gate Charge | Qg | VGS=4.5V, VDS=15V, ID=5.7A |  | 6 | 7 | nC | p.2 Electrical Characteristics Table (Switching Parameters) |
| Gate Source Charge | Qgs | VGS=4.5V, VDS=15V, ID=5.7A |  | 1.3 |  | nC | p.2 Electrical Characteristics Table (Switching Parameters) |
| Gate Drain Charge | Qgd | VGS=4.5V, VDS=15V, ID=5.7A |  | 1.8 |  | nC | p.2 Electrical Characteristics Table (Switching Parameters) |
| Turn-On Delay Time | tD(on) | VGS=10V, VDS=15V, RL=2.6Ω, RGEN=3Ω |  | 3 |  | ns | p.2 Electrical Characteristics Table (Switching Parameters) |
| Turn-On Rise Time | tr | VGS=10V, VDS=15V, RL=2.6Ω, RGEN=3Ω |  | 2.5 |  | ns | p.2 Electrical Characteristics Table (Switching Parameters) |
| Turn-Off Delay Time | tD(off) | VGS=10V, VDS=15V, RL=2.6Ω, RGEN=3Ω |  | 25 |  | ns | p.2 Electrical Characteristics Table (Switching Parameters) |
| Turn-Off Fall Time | tf | VGS=10V, VDS=15V, RL=2.6Ω, RGEN=3Ω |  | 4 |  | ns | p.2 Electrical Characteristics Table (Switching Parameters) |
| Body Diode Reverse Recovery Time | trr | IF=5.7A, dI/dt=100A/µs |  | 8.5 |  | ns | p.2 Electrical Characteristics Table (Switching Parameters) |
| Body Diode Reverse Recovery Charge | Qrr | IF=5.7A, dI/dt=100A/µs |  | 2.6 |  | nC | p.2 Electrical Characteristics Table (Switching Parameters) |

## 5. Design Formulas

- **Peak Junction Temperature under Pulsed Power** (p.4 Figure 11 (Normalized Maximum Transient Thermal Impedance)): `TJ,PK = TA + PDM · ZθJA · RθJA (with duty cycle D = Ton / T)`
  - Constraints: TA = ambient temperature (°C); PDM = pulse power dissipation (W); ZθJA = normalized transient thermal impedance from Fig. 11; RθJA = 125°C/W (steady-state, 1in² 2oz Cu FR-4). Keep TJ,PK ≤ 150°C.
  - Example: Under steady-state DC (ZθJA = 1.0) at TA = 25°C with RθJA = 125°C/W, max continuous power is (150 - 25) / 125 = 1.0W.

## 6. Schematic Design Rules

- **[MUST] Drain-Source Voltage Rating (VDS ≤ 30V)** (p.1 Absolute Maximum Ratings Table): Ensure peak Drain-Source voltage including inductive switching overshoot/ringing in Boost converter topologies stays strictly below VDS max = 30V (BVDSS min = 30V).
- **[MUST] Gate-Source Voltage Window (±12V max, ≥2.5V for low RDS(ON))** (p.1 Absolute Maximum Ratings & p.3 Figure 5): Keep VGS strictly within ±12V abs max. For low conduction loss, drive VGS ≥ 2.5V (RDS(ON) max 48mΩ @ 2.5V, 32mΩ @ 4.5V, 26.5mΩ @ 10V); Fig. 5 shows RDS(ON) increases sharply below VGS ≈ 2.5V.
- **[MUST] N-Channel Polarity and Body Diode Orientation** (p.1 Schematic Symbol & p.2 Electrical Characteristics): Verify schematic symbol is N-Channel enhancement MOSFET with internal body diode Anode at Source (Pin 2) and Cathode at Drain (Pin 3). Swapping Drain and Source causes uncontrolled forward conduction through the body diode (VSD typ 0.7V, IS max 2A).
- **[RECOMMENDED] Continuous Thermal Derating on Standard 1oz PCB** (p.2 Notes A, B & p.1 Thermal Characteristics): PD = 1.4W (TA=25°C) / 0.9W (TA=70°C) assumes t ≤ 10s RθJA on 1in² 2oz Cu FR-4. For steady-state operation on smaller 1oz Cu areas, derate power using steady-state RθJA (≥125°C/W) and verify TJ ≤ 150°C.

## 7. Reference Figures

### fig_01: SOT23 Top/Bottom View Pinout and N-Channel MOSFET Symbol (`pinout_diagram`)
![SOT23 Top/Bottom View Pinout and N-Channel MOSFET Symbol](../figures/fig_01_p01.png)
- **Summary**: 3D SOT23 Top View and Bottom View pinout illustrations alongside the N-Channel enhancement-mode MOSFET schematic symbol.
  - Top View shows white Pin 1 dot adjacent to Gate (G, Pin 1, bottom-left), Source (S, Pin 2, bottom-right), and Drain (D, Pin 3, top-center).
  - Bottom View confirms mirrored underside lead orientation (D top-left, S bottom-left, G bottom-right).
  - Schematic symbol confirms N-Channel MOSFET with internal body diode Anode connected to Source (S) and Cathode connected to Drain (D).

### fig_02: On-Resistance and Body-Diode Characteristics (Figures 3-6) (`other`)
![On-Resistance and Body-Diode Characteristics (Figures 3-6)](../figures/fig_02_p03.png)
- **Summary**: Typical RDS(ON) dependence on drain current, junction temperature, and gate-source voltage (Figs. 3-5) plus body-diode forward I-V curve (Fig. 6).
  - Fig. 3: RDS(ON) stays flat ~18mΩ (VGS=10V) and ~19-20mΩ (VGS=4.5V) up to ID=10A.
  - Fig. 4: Normalized RDS(ON) rises from 1.0 at 25°C to ~1.55 at 125°C and ~1.7 at 150°C.
  - Fig. 5: RDS(ON) at ID=5.7A rises sharply below VGS=2.5V; 3.3V-4.5V gate drive stays on the flat low-resistance knee (~20-23mΩ at 25°C).
  - Fig. 6: Body-diode VSD at IS=1A is ~0.7V at 25°C and drops to ~0.55V at 125°C.

### fig_03: SOA, Single-Pulse Power Rating, and Transient Thermal Impedance (Figures 9-11) (`other`)
![SOA, Single-Pulse Power Rating, and Transient Thermal Impedance (Figures 9-11)](../figures/fig_03_p04.png)
- **Summary**: Maximum Forward Biased Safe Operating Area (Fig. 9), Single Pulse Power Rating (Fig. 10), and Normalized Transient Thermal Impedance with TJ,PK formula (Fig. 11).
  - Fig. 9 (Note F): Single-pulse SOA bounded by RDS(ON) limit, 30V VDS limit, and 30A pulsed IDM limit at TA=25°C, TJ(MAX)=150°C.
  - Fig. 10 (Note F): Single-pulse power capability scales from >400W at 10µs down to ~1W steady-state.
  - Fig. 11 (Note F): Provides TJ,PK = TA + PDM·ZθJA·RθJA with D=Ton/T and RθJA=125°C/W (1in² 2oz Cu FR-4).


