# Worked examples

Each calculator run with its starting values. The app's **Export report** button writes the same kind of sheet for your own numbers.

## Laser surface heating

![Laser surface heating](../assets/laser-surface-heating.png)

How long must the beam stay on to reach a hardening temperature?

### Inputs

| Input | Value |
|---|---|
| Material | Mild steel  |
| Laser power | 6000 W |
| Absorption | 20 % |
| Square spot side | 20 mm |
| Target surface temperature | 900 °C |
| Starting temperature | 25 °C |
| Part thickness | 50 mm |

### Calculation

| Quantity | Formula | Result |
|---|---|---|
| Thermal diffusivity | α = k / (ρ·c_p) | 17.749 mm²/s |
| Absorbed flux | q = A·P / spot area | 3 MW/m² |
| Time to reach the target | t = (ΔT·k/q)²·π / (4α) | 13.778 s |
| Heated depth | δ = √(4αt) | 31.276 mm |
| Surface cooling rate at 2·t_on | dT/dt after switch-off | -9.3001 °C/s |

### Checks

- **FAIL** Thick enough for the model: heated depth 31.3 mm, part 50 mm; the model wants at least 3 times more
- **PASS** Surface stays solid: target 900 °C, melting point 1536 °C

### Assumptions and notes

- Kind of answer: an estimate from physics. It was not measured on a machine, so test it on a spare piece first.
- One-dimensional half-space, constant properties, uniform beam wider than the heated depth, no surface losses.

Reference: Carslaw and Jaeger, constant flux on a half-space.

## Laser cutting

![Laser cutting](../assets/laser-cutting.png)

Compare beam deliveries and estimate the fastest possible melt-and-blow cut.

### Inputs

| Input | Value |
|---|---|
| Material | Mild steel  |
| Beam delivery | Fibre  |
| Laser power | 2000 W |
| Absorption | 40 % |
| Sheet thickness | 4 mm |
| Vaporised fraction | 0 % |
| Wavelength, free beam | 10.6 µm |
| Beam quality M², free beam | 4  |
| Beam diameter at lens, free beam | 40 mm |
| Fibre diameter | 100 µm |
| Collimator focal length | 60 mm |
| Focusing lens focal length | 125 mm |
| Cut length | 10 m |

### Calculation

| Quantity | Formula | Result |
|---|---|---|
| Focused spot diameter | d_fibre·f / f_collimator | 208.33 µm |
| Average irradiance | P / (πd₀²/4) | 58.671 kW/mm² |
| Energy to remove 1 kg | c_p(T_m − T₀) + L_f + m'·L_v | 932.94 kJ/kg |
| Upper-bound cutting speed | A·P / (w·h·ρ·energy) | 7.861 m/min |
| Time for 10 m of cut | L / v | 76.326 s |

### Assumptions and notes

- Kind of answer: an estimate from physics. It was not measured on a machine, so test it on a spare piece first.
- Kerf is taken equal to the spot and conduction losses are ignored, so real speeds are lower. Use the result to compare set-ups, not to program a machine.

Reference: Lumped heat capacity model; Steen and Mazumder, Laser Material Processing.

## Learn from my cuts

![Learn from my cuts](../assets/learn-from-my-cuts.png)

Write a few cuts that you really made. Get a starting speed and a range for the next sheet.

### Inputs

| Input | Value |
|---|---|
| Your good cuts: thickness [mm], speed [m/min] | # thickness [mm]   speed [m/min]<br>2 6.1<br>3 3.7<br>4 2.5<br>6 1.45<br>8 0.95  |
| Material | Mild steel  |
| Laser power | 2000 W |
| Absorption | 40 % |
| Width of the cut | 0.21 mm |
| Next sheet thickness | 5 mm |

### Calculation

| Quantity | Formula | Result |
|---|---|---|
| Your cuts | lines that were read | 5 |
| Fastest possible in theory | A·P / (w·h·ρ·energy) | 6.2389 m/min |
| Your machine reaches | real speed / theory, average of your cuts | 31.801 % |
| Start with this speed | from your cuts | 1.8273 m/min |
| Probable range | 90 % of new cuts should be inside | 1.69 to 1.98 m/min |
| Test these speeds | five trial cuts, slow to fast | 1.69, 1.76, 1.83, 1.9, 1.98 m/min |

### Checks

- **PASS** Thickness is inside your cuts: 5 mm, your cuts go from 2 to 8 mm
- **PASS** Range is narrow enough to use: the highest speed is 1.17 times the lowest; more trial cuts make it narrower
- **PASS** Your cuts are possible: the fastest one reaches 39 % of the theory

### Assumptions and notes

- These cuts are an example, not from a real machine. Write your own.
- Only for the same machine, gas, focus and quality as your cuts. Write a cut only when the quality was good.

Reference: Heat balance of the cut, corrected with a least-squares fit of your own cuts.

## Light the metal takes

![Light the metal takes](../assets/light-the-metal-takes.png)

Which laser fits which metal? See how much light goes in and how much comes back.

### Inputs

| Input | Value |
|---|---|
| Metal | Copper  |
| Laser | Fibre, 1.07 µm  |
| Angle from the vertical | 0 deg |
| Polarisation | Mixed  |
| Laser power | 2000 W |

### Calculation

| Quantity | Formula | Result |
|---|---|---|
| Optical constants | n + i·k at this wavelength | 0.468 + 6.469i |
| Light that comes back | R, from the Fresnel equations | 95.746 % |
| Light that the metal takes | A = 1 − R | 4.2543 % |
| Power in the metal | A·P | 85.085 W |
| Power that comes back | R·P | 1914.9 W |
| The light goes this deep | δ = λ / (4π·k) | 13.162 nm |
| Best laser for this metal | largest A of the four | Blue diode, 53 % |

### Checks

- **FAIL** Not a mirror: the metal takes 4.3 % of the light; below 10 % the reflected light can also damage the machine

### Assumptions and notes

- Kind of answer: an estimate from physics. It was not measured on a machine, so test it on a spare piece first.
- Clean, flat, thick metal at room temperature. Oxide, rough surfaces, melting and a keyhole take much more light, so a real cut starts badly and then becomes better.

Reference: Fresnel equations; optical constants from refractiveindex.info (CC0).

## Moving heat source

![Moving heat source](../assets/moving-heat-source.png)

Melt pool size and temperature map of a conduction weld.

### Inputs

| Input | Value |
|---|---|
| Material | Mild steel  |
| Source power | 1500 W |
| Absorption | 40 % |
| Travel speed | 10 mm/s |
| Preheat temperature | 25 °C |
| Plate thickness | 10 mm |

### Calculation

| Quantity | Formula | Result |
|---|---|---|
| Absorbed power | Q = A·P | 600 W |
| Melt pool behind the source | Q / (2πk·ΔT) | 1.0446 mm |
| Melt pool ahead of the source | T(ξ) = T_m solved for ξ | 0.70298 mm |
| Melt pool width | 2·y_max on the melting isotherm | 1.6862 mm |
| Melt pool depth | equal to half the width | 0.84309 mm |
| Heat input | Q / v | 0.06 kJ/mm |

### Checks

- **PASS** Thick-plate model applies: depth 0.84 mm in a 10 mm plate

### Assumptions and notes

- Kind of answer: an estimate from physics. It was not measured on a machine, so test it on a spare piece first.
- Rosenthal point source: conduction only, constant properties, no latent heat. It does not describe keyhole welding.

Reference: Rosenthal thick-plate solution.

## EDM removal rate

![EDM removal rate](../assets/edm-removal-rate.png)

Pulse energy, removal rate and time for die-sinking EDM.

### Inputs

| Input | Value |
|---|---|
| Discharge voltage | 25 V |
| Discharge current | 30 A |
| Power fraction at the workpiece F_c | 0.183  |
| Pulse on-time | 110 µs |
| Pulse off-time | 150 µs |
| Density | 7545 kg/m³ |
| Erosion enthalpy h_ef | 4.488 MJ/kg |
| Erosion efficiency W_s | 0.5  |
| Volume to remove | 5000 mm³ |
| Machine availability | 40 % |

### Calculation

| Quantity | Formula | Result |
|---|---|---|
| Duty cycle | δ = t_on / (t_on + t_off) | 0.42308 |
| Pulse frequency | 1 / (t_on + t_off) | 3.8462 kHz |
| Energy per pulse | U·I·t_on | 82.5 mJ |
| Average power | U·I·δ | 317.31 W |
| Material removal rate | W_s·F_c·U·I·δ / (ρ·h_ef) | 51.445 mm³/min |
| Erosion time | V / MRR | 1.6199 h |
| Calendar machine time | erosion time / availability | 4.0497 h |

### Assumptions and notes

- Kind of answer: an estimate from physics. It was not measured on a machine, so test it on a spare piece first.
- Energy balance at the workpiece. W_s = 1 is the ideal limit where all workpiece heat removes metal. Calibrate W_s with a trial cut before planning a job.

Reference: Energy balance of spark erosion.

## Abrasive waterjet

![Abrasive waterjet](../assets/abrasive-waterjet.png)

Jet speed, water flow, pump power and abrasive use.

### Inputs

| Input | Value |
|---|---|
| Water pressure | 380 MPa |
| Orifice diameter | 0.33 mm |
| Discharge coefficient | 0.65  |
| Velocity coefficient | 0.98  |
| Compressibility coefficient ψ | 0.97  |
| Abrasive flow | 0.35 kg/min |
| Pump efficiency | 0.8  |
| Feed rate | 200 mm/min |
| Cut length | 2 m |

### Calculation

| Quantity | Formula | Result |
|---|---|---|
| Ideal jet speed | √(2p/ρ) | 871.78 m/s |
| Real jet speed | c_v·ψ·√(2p/ρ) | 828.71 m/s |
| Water flow | c_d·(πd²/4)·√(2p/ρ) | 2.908 l/min |
| Abrasive loading ratio | r = ṁ_a / ṁ_w | 0.12036 |
| Abrasive jet speed | v_j / (1 + r) | 739.69 m/s |
| Abrasive kinetic power | ½·ṁ_a·v² | 1.5958 kW |
| Pump power | Q·p / η | 23.021 kW |
| Time for 2 m of cut | L / feed | 10 min |
| Abrasive used | ṁ_a·t | 3.5 kg |

### Checks

- **PASS** Abrasive loading is moderate: r = 0.120; above about 0.25 the particles slow the jet strongly

### Assumptions and notes

- Kind of answer: an estimate from physics. It was not measured on a machine, so test it on a spare piece first.
- Momentum balance in the mixing tube with air mass and incoming abrasive speed neglected.

Reference: Bernoulli and momentum balance.
