"""Laser heating, cutting and welding, EDM and abrasive waterjet."""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.optimize import brentq
from scipy.special import erfc
from scipy.stats import t as student

from calcsheet import Calculator, Field, InputError, Result

BLUE, RED, INK = "#0d6e8c", "#c4472b", "#17242d"


@dataclass(frozen=True)
class Material:
    k: float      # W/(m K)
    rho: float    # kg/m3
    cp: float     # J/(kg K)
    tm: float     # degC
    lf: float     # J/kg, latent heat of fusion
    lv: float     # J/kg, latent heat of vaporisation

    @property
    def alpha(self):
        return self.k / self.rho / self.cp


# Typical room-temperature values. Real properties change with temperature and alloy.
MATERIALS = {
    "Mild steel": Material(60.5, 7854, 434, 1536, 2.75e5, 6.36e6),
    "Cast iron": Material(25, 7300, 560, 1200, 2.4e5, 6.3e6),
    "Aluminium alloy": Material(130, 2700, 900, 660, 3.97e5, 9.49e6),
    "Titanium": Material(19, 4510, 519, 1668, 4.37e5, 9.0e6),
}
# Optical constants n and k for four lasers, from refractiveindex.info (CC0), https://github.com/polyanskiy/refractiveindex.info-database
# Iron and copper: Querry 1985. Aluminium and titanium: Rakic et al. 1998, Brendel-Bormann model.
LASERS = {"Blue diode, 0.45 µm": 0.45, "Green, 0.515 µm": 0.515, "Fibre, 1.07 µm": 1.07, "CO2, 10.6 µm": 10.6}
OPTICAL = {
    "Iron and steel": ((1.736, 2.906), (2.059, 3.102), (2.927, 4.377), (5.528, 30.891)),
    "Aluminium": ((0.617, 5.303), (0.841, 6.028), (1.379, 10.058), (23.791, 87.009)),
    "Titanium": ((1.408, 2.998), (1.766, 3.008), (3.102, 3.928), (7.601, 18.982)),
    "Copper": ((1.167, 2.042), (1.059, 2.240), (0.468, 6.469), (7.938, 61.880)),
}
MATERIAL = Field("material", "Material", default="Mild steel", choices=tuple(MATERIALS), kind="choice")


def ierfc(x):
    return np.exp(-np.square(x)) / math.sqrt(math.pi) - x * erfc(x)


def heating(x, t, q, k, alpha):
    """Temperature rise in a half-space heated by a constant surface flux q [W/m2]."""
    t = np.asarray(t, float)
    root = np.sqrt(4 * alpha * np.maximum(t, 0))
    with np.errstate(divide="ignore", invalid="ignore"):
        rise = q / k * root * ierfc(np.where(root > 0, x / root, np.inf if x else 0.0))
    return np.where(t > 0, np.nan_to_num(rise), 0.0)


def laser_heating(material, power, absorb, spot, target, t0, thickness):
    m = MATERIALS[material]
    if target <= t0:
        raise InputError("Target temperature must be above the starting temperature.")
    q = absorb / 100 * power / (spot * 1e-3)**2
    t_on = ((target - t0) * m.k / q)**2 * math.pi / (4 * m.alpha)
    depth = math.sqrt(4 * m.alpha * t_on)
    cooling = (target - t0) * (1 / math.sqrt(2) - 1) / (2 * t_on)
    r = Result(data={"t_on": t_on, "q": q, "cooling": cooling})
    r.step("Thermal diffusivity", "α = k / (ρ·c_p)", m.alpha * 1e6, "mm²/s")
    r.step("Absorbed flux", "q = A·P / spot area", q / 1e6, "MW/m²")
    r.step("Time to reach the target", "t = (ΔT·k/q)²·π / (4α)", t_on, "s")
    r.step("Heated depth", "δ = √(4αt)", depth * 1e3, "mm")
    r.step("Surface cooling rate at 2·t_on", "dT/dt after switch-off", cooling, "°C/s")
    r.check("Thick enough for the model", depth <= thickness * 1e-3 / 3, f"heated depth {depth*1e3:.1f} mm, part {thickness:g} mm; the model wants at least 3 times more")
    r.check("Surface stays solid", target < m.tm, f"target {target:g} °C, melting point {m.tm:g} °C")
    r.notes.append("One-dimensional half-space, constant properties, uniform beam wider than the heated depth, no surface losses.")

    def plot(fig):
        ax = fig.add_subplot()
        t = np.linspace(0, 3 * t_on, 400)
        for frac, color in ((0, RED), (0.25, BLUE), (0.5, INK)):
            x = frac * depth
            ax.plot(t, t0 + heating(x, t, q, m.k, m.alpha) - heating(x, t - t_on, q, m.k, m.alpha), color=color, label=f"depth {x*1e3:.2f} mm")
        ax.axvline(t_on, color="#8a979e", ls=":")
        ax.set(xlabel="Time [s]", ylabel="Temperature [°C]", title="Heating, then cooling after switch-off")
        ax.legend()
        ax.grid(alpha=0.25)
    r.plot = plot
    return r


def focus_free(wavelength_um, m2, focal_mm, beam_mm):
    """Focused diameter in mm of a collimated beam."""
    return 4 * wavelength_um * 1e-3 * m2 * focal_mm / (math.pi * beam_mm)


def cutting_speed(power, absorb, kerf, thickness, m: Material, vapour, t0=20.0):
    """Lumped heat balance, SI units, m/s."""
    return absorb * power / (kerf * thickness * m.rho * (m.cp * (m.tm - t0) + m.lf + vapour * m.lv))


def absorbed(n, k, angle, light="Mixed"):
    """Part of the light that a clean, flat and thick metal takes (Fresnel). angle in degrees from the vertical."""
    index, c = complex(n, k), math.cos(math.radians(angle))
    inside = np.sqrt(1 - (math.sin(math.radians(angle)) / index)**2)
    s = 1 - abs((c - index * inside) / (c + index * inside))**2
    p = 1 - abs((index * c - inside) / (index * c + inside))**2
    return float({"P, in the plane": p, "S, across the plane": s}.get(light, (s + p) / 2))


def light_taken(metal, laser, angle, light, power):
    i = list(LASERS).index(laser)
    n, k = OPTICAL[metal][i]
    a = absorbed(n, k, angle, light)
    everything = {name: absorbed(*OPTICAL[metal][j], angle, light) for j, name in enumerate(LASERS)}
    best = max(everything, key=everything.get)
    depth = LASERS[laser] * 1e3 / (4 * math.pi * k)
    r = Result(data={"a": a, "all": everything})
    r.step("Optical constants", "n + i·k at this wavelength", f"{n:g} + {k:g}i")
    r.step("Light that comes back", "R, from the Fresnel equations", 100 * (1 - a), "%")
    r.step("Light that the metal takes", "A = 1 − R", 100 * a, "%")
    r.step("Power in the metal", "A·P", a * power, "W")
    r.step("Power that comes back", "R·P", (1 - a) * power, "W")
    r.step("The light goes this deep", "δ = λ / (4π·k)", depth, "nm")
    r.step("Best laser for this metal", "largest A of the four", f"{best.split(',')[0]}, {100 * everything[best]:.0f} %")
    r.check("Not a mirror", a >= 0.1, f"the metal takes {100 * a:.1f} % of the light; below 10 % the reflected light can also damage the machine")
    r.notes.append("Clean, flat, thick metal at room temperature. Oxide, rough surfaces, melting and a keyhole take much more light, so a real cut starts badly and then becomes better.")

    def plot(fig):
        ax = fig.add_subplot()
        x = np.linspace(0, 89, 200)
        for (name, _), (nn, kk), color in zip(LASERS.items(), OPTICAL[metal], ("#3b5bdb", "#2f9e44", RED, INK)):
            ax.plot(x, [100 * absorbed(nn, kk, v, light) for v in x], color=color, lw=3 if name == laser else 1.3, label=name)
        ax.scatter([angle], [100 * a], color=INK, zorder=4)
        ax.set(xlabel="Angle from the vertical [deg]", ylabel="Light taken [%]", ylim=(0, None), title=metal)
        ax.legend()
        ax.grid(alpha=0.25)
    r.plot = plot
    return r


def laser_cutting(material, delivery, power, absorb, thickness, vapour, wavelength, m2, beam, fibre, collimator, focal, length):
    m = MATERIALS[material]
    d0 = focus_free(wavelength, m2, focal, beam) if delivery == "Free beam" else fibre * 1e-3 * focal / collimator
    irradiance = power / (math.pi * d0**2 / 4)
    v = cutting_speed(power, absorb / 100, d0 * 1e-3, thickness * 1e-3, m, vapour / 100)
    r = Result(data={"d0": d0, "irradiance": irradiance, "v": v})
    r.step("Focused spot diameter", "4λM²f / (πd)" if delivery == "Free beam" else "d_fibre·f / f_collimator", d0 * 1e3, "µm")
    r.step("Average irradiance", "P / (πd₀²/4)", irradiance / 1e3, "kW/mm²")
    r.step("Energy to remove 1 kg", "c_p(T_m − T₀) + L_f + m'·L_v", (m.cp * (m.tm - 20) + m.lf + vapour / 100 * m.lv) / 1e3, "kJ/kg")
    r.step("Upper-bound cutting speed", "A·P / (w·h·ρ·energy)", v * 60, "m/min")
    r.step(f"Time for {length:g} m of cut", "L / v", length / v, "s")
    r.notes.append("Kerf is taken equal to the spot and conduction losses are ignored, so real speeds are lower. "
                   "Use the result to compare set-ups, not to program a machine.")

    def plot(fig):
        ax = fig.add_subplot()
        h = np.linspace(0.5, max(12, 1.3 * thickness), 200)
        ax.plot(h, [60 * cutting_speed(power, absorb / 100, d0 * 1e-3, x * 1e-3, m, vapour / 100) for x in h], color=BLUE, lw=2.5)
        ax.scatter([thickness], [v * 60], color=RED, zorder=3)
        ax.set(xlabel="Thickness [mm]", ylabel="Upper-bound speed [m/min]", yscale="log")
        ax.grid(alpha=0.25, which="both")
    r.plot = plot
    return r


def read_cuts(text):
    """Lines of `thickness speed`, in mm and m/min."""
    cuts = []
    for number, line in enumerate(text.splitlines(), 1):
        words = line.split("#")[0].split()
        if not words:
            continue
        try:
            h, v = (float(w.replace(",", ".")) for w in words)
        except ValueError:
            raise InputError(f"Line {number}: write the thickness and the speed, for example 4 3.2") from None
        if not (0 < h < 1e4 and 0 < v < 1e4):
            raise InputError(f"Line {number}: thickness and speed must be greater than 0.")
        cuts.append((h, v))
    if len(cuts) < 3:
        raise InputError("Write at least 3 cuts.")
    return np.array(cuts)


def learn(cuts, limit):
    """Fit real speed / ideal speed = c·h^b. Returns a function that gives the low, middle and high speed, and b."""
    h, share = np.log(cuts[:, 0]), np.log(cuts[:, 1] / limit(cuts[:, 0]))
    slope = len(np.unique(cuts[:, 0])) >= 3 and len(cuts) >= 4              # a trend needs enough different sheets
    a = np.column_stack([np.ones(len(h)), h]) if slope else np.ones((len(h), 1))
    c = np.linalg.lstsq(a, share, rcond=None)[0]
    free = len(h) - a.shape[1]
    scatter = max(math.sqrt(float(np.sum((share - a @ c)**2)) / free), 0.03)          # nobody measures a cut better than about 3 %
    inverse, wide = np.linalg.inv(a.T @ a), float(student.ppf(0.95, free))

    def speed(thickness):
        x = np.array([1.0, math.log(thickness)][:a.shape[1]])
        middle = float(x @ c) + math.log(limit(thickness))
        spread = wide * scatter * math.sqrt(1 + float(x @ inverse @ x))
        return tuple(math.exp(middle + d) for d in (-spread, 0, spread))
    return speed, float(c[1]) if slope else 0.0


def own_cuts(cuts, material, power, absorb, kerf, thickness):
    m, example = MATERIALS[material], cuts.strip() == CUTS.strip()
    data = read_cuts(cuts)
    limit = lambda h: 60 * cutting_speed(power, absorb / 100, kerf * 1e-3, np.asarray(h) * 1e-3, m, 0)       # m/min
    speed, trend = learn(data, limit)
    low, middle, high = speed(thickness)
    share = data[:, 1] / limit(data[:, 0])
    r = Result(data={"low": low, "middle": middle, "high": high, "share": share})
    r.step("Your cuts", "lines that were read", str(len(data)))
    r.step("Fastest possible in theory", "A·P / (w·h·ρ·energy)", float(limit(thickness)), "m/min")
    r.step("Your machine reaches", "real speed / theory, average of your cuts", 100 * float(share.mean()), "%")
    r.step("Start with this speed", "from your cuts", middle, "m/min")
    r.step("Probable range", "90 % of new cuts should be inside", f"{low:.3g} to {high:.3g}", "m/min")
    r.step("Test these speeds", "five trial cuts, slow to fast", ", ".join(f"{v:.3g}" for v in np.linspace(low, high, 5)), "m/min")
    a, b = data[:, 0].min(), data[:, 0].max()
    r.check("Thickness is inside your cuts", a <= thickness <= b, f"{thickness:g} mm, your cuts go from {a:g} to {b:g} mm")
    r.check("Range is narrow enough to use", high / low < 2, f"the highest speed is {high / low:.2f} times the lowest; more trial cuts make it narrower")
    r.check("Your cuts are possible", share.max() <= 1, f"the fastest one reaches {100 * share.max():.0f} % of the theory" + ("" if share.max() <= 1 else ". Check power, absorption and kerf"))
    if example:
        r.notes.append("These cuts are an example, not from a real machine. Write your own.")
    r.notes.append("Only for the same machine, gas, focus and quality as your cuts. Write a cut only when the quality was good.")

    def plot(fig):
        ax = fig.add_subplot()
        h = np.linspace(0.7 * min(a, thickness), 1.2 * max(b, thickness), 80)
        band = np.array([speed(x) for x in h])
        ax.plot(h, limit(h), ":", color=INK, label="Fastest possible in theory")
        ax.fill_between(h, band[:, 0], band[:, 2], color=BLUE, alpha=0.15, label="Probable range")
        ax.plot(h, band[:, 1], color=BLUE, lw=2.5)
        ax.scatter(data[:, 0], data[:, 1], color=INK, zorder=3, label="Your cuts")
        ax.scatter([thickness], [middle], color=RED, s=60, zorder=4)
        ax.set(xlabel="Thickness [mm]", ylabel="Speed [m/min]", yscale="log")
        ax.legend()
        ax.grid(alpha=0.25, which="both")
    r.plot = plot
    return r


CUTS = """
# thickness [mm]   speed [m/min]
2 6.1
3 3.7
4 2.5
6 1.45
8 0.95
"""


def rosenthal(xi, r, power, k, alpha, v):
    """Temperature rise around a point source moving at v on a thick plate."""
    return power / (2 * math.pi * k * r) * np.exp(-v * (r + xi) / (2 * alpha))


def weld_pool(material, power, absorb, speed, t0, thickness):
    m = MATERIALS[material]
    if t0 >= m.tm:
        raise InputError("Preheat is above the melting point.")
    q, v, rise = power * absorb / 100, speed * 1e-3, m.tm - t0
    tail = q / (2 * math.pi * m.k * rise)
    front = brentq(lambda x: rosenthal(x, x, q, m.k, m.alpha, v) - rise, 1e-12, tail)

    def half_width(xi):
        inside = lambda y: rosenthal(xi, math.hypot(xi, y), q, m.k, m.alpha, v) - rise
        return brentq(inside, 0 if xi else 1e-12, tail * 1.01) if abs(xi) > 1e-12 else brentq(inside, 1e-12, tail * 1.01)
    xs = np.linspace(-tail * 0.9999, front * 0.9999, 400)
    ys = np.array([half_width(x) for x in xs])
    half = ys.max()
    r = Result(data={"tail": tail, "front": front, "half": half, "q": q})
    r.step("Absorbed power", "Q = A·P", q, "W")
    r.step("Melt pool behind the source", "Q / (2πk·ΔT)", tail * 1e3, "mm")
    r.step("Melt pool ahead of the source", "T(ξ) = T_m solved for ξ", front * 1e3, "mm")
    r.step("Melt pool width", "2·y_max on the melting isotherm", 2e3 * half, "mm")
    r.step("Melt pool depth", "equal to half the width", half * 1e3, "mm")
    r.step("Heat input", "Q / v", q / v / 1e6, "kJ/mm")
    r.check("Thick-plate model applies", half <= thickness * 1e-3 / 2, f"depth {half*1e3:.2f} mm in a {thickness:g} mm plate")
    r.notes.append("Rosenthal point source: conduction only, constant properties, no latent heat. It does not describe keyhole welding.")

    def plot(fig):
        ax = fig.add_subplot()
        x, y = np.meshgrid(np.linspace(-1.5 * tail, 3 * half + front, 300), np.linspace(-3 * half, 3 * half, 200))
        temp = np.minimum(t0 + rosenthal(x, np.maximum(np.hypot(x, y), half * 1e-3), q, m.k, m.alpha, v), 1.5 * m.tm)
        c = ax.contourf(x * 1e3, y * 1e3, temp, 20, cmap="inferno")
        ax.contour(x * 1e3, y * 1e3, temp, [m.tm], colors="white", linewidths=2)
        fig.colorbar(c, label="Temperature [°C]")
        ax.set(xlabel="Along the weld [mm]", ylabel="Across the weld [mm]", title="Surface temperature. White: melting isotherm")
    r.plot = plot
    return r


def edm(voltage, current, fraction, t_on, t_off, rho, enthalpy, erosion, volume, availability):
    duty = t_on / (t_on + t_off)
    energy = voltage * current * t_on * 1e-6
    rate = erosion * fraction * voltage * current * duty / (rho * enthalpy * 1e6)
    time = volume * 1e-9 / rate
    r = Result(data={"duty": duty, "rate": rate})
    r.step("Duty cycle", "δ = t_on / (t_on + t_off)", duty)
    r.step("Pulse frequency", "1 / (t_on + t_off)", 1e3 / (t_on + t_off), "kHz")
    r.step("Energy per pulse", "U·I·t_on", energy * 1e3, "mJ")
    r.step("Average power", "U·I·δ", voltage * current * duty, "W")
    r.step("Material removal rate", "W_s·F_c·U·I·δ / (ρ·h_ef)", rate * 1e9 * 60, "mm³/min")
    r.step("Erosion time", "V / MRR", time / 3600, "h")
    r.step("Calendar machine time", "erosion time / availability", time / 3600 / (availability / 100), "h")
    r.notes.append("Energy balance at the workpiece. W_s = 1 is the ideal limit where all workpiece heat removes metal. "
                   "Calibrate W_s with a trial cut before planning a job.")

    def plot(fig):
        ax = fig.add_subplot()
        on = np.linspace(5, 3 * t_on, 200)
        ax.plot(on, rate * 6e10 * (on / (on + t_off)) / duty, color=BLUE, lw=2.5)
        ax.scatter([t_on], [rate * 6e10], color=RED, zorder=3)
        ax.set(xlabel="Pulse on-time [µs]", ylabel="Removal rate [mm³/min]", title="Effect of on-time at fixed off-time and W_s")
        ax.grid(alpha=0.25)
    r.plot = plot
    return r


def waterjet(pressure, orifice, cd, cv, psi, abrasive, efficiency, feed, path):
    p, rho = pressure * 1e6, 1000.0
    vth = math.sqrt(2 * p / rho)
    vj = cv * psi * vth
    flow = cd * math.pi * (orifice * 1e-3)**2 / 4 * vth
    water = rho * flow
    load = abrasive / 60 / water
    v = vj / (1 + load)
    power = flow * p / efficiency
    r = Result(data={"vj": vj, "flow": flow, "v": v, "power": power})
    r.step("Ideal jet speed", "√(2p/ρ)", vth, "m/s")
    r.step("Real jet speed", "c_v·ψ·√(2p/ρ)", vj, "m/s")
    r.step("Water flow", "c_d·(πd²/4)·√(2p/ρ)", flow * 6e4, "l/min")
    r.step("Abrasive loading ratio", "r = ṁ_a / ṁ_w", load)
    r.step("Abrasive jet speed", "v_j / (1 + r)", v, "m/s")
    r.step("Abrasive kinetic power", "½·ṁ_a·v²", 0.5 * abrasive / 60 * v**2 / 1e3, "kW")
    r.step("Pump power", "Q·p / η", power / 1e3, "kW")
    r.step(f"Time for {path:g} m of cut", "L / feed", path * 1e3 / feed, "min")
    r.step("Abrasive used", "ṁ_a·t", abrasive * path * 1e3 / feed, "kg")
    r.check("Abrasive loading is moderate", load <= 0.25, f"r = {load:.3f}; above about 0.25 the particles slow the jet strongly")
    r.notes.append("Momentum balance in the mixing tube with air mass and incoming abrasive speed neglected.")

    def plot(fig):
        ax = fig.add_subplot()
        m = np.linspace(0, max(1, 2 * abrasive), 200) / 60
        speed = vj / (1 + m / water)
        ax.plot(m * 60, 0.5 * m * speed**2 / 1e3, color=BLUE, lw=2.5)
        ax.scatter([abrasive], [0.5 * abrasive / 60 * v**2 / 1e3], color=RED, zorder=3)
        ax.set(xlabel="Abrasive flow [kg/min]", ylabel="Abrasive kinetic power [kW]")
        ax.grid(alpha=0.25)
    r.plot = plot
    return r


def estimate(solve):
    """The answer of a formula, not of a machine. The result says so."""
    def labelled(**inputs):
        r = solve(**inputs)
        r.notes.insert(0, "Kind of answer: an estimate from physics. It was not measured on a machine, so test it on a spare piece first.")
        return r
    return labelled


F = Field
CALCULATORS = [
    Calculator("Laser surface heating", "Laser", "How long must the beam stay on to reach a hardening temperature?",
               (MATERIAL, F("power", "Laser power", "W", 6000, above=0), F("absorb", "Absorption", "%", 20, above=0, maximum=100),
                F("spot", "Square spot side", "mm", 20, above=0), F("target", "Target surface temperature", "°C", 900), F("t0", "Starting temperature", "°C", 25),
                F("thickness", "Part thickness", "mm", 50, above=0)), estimate(laser_heating), "Carslaw and Jaeger, constant flux on a half-space."),
    Calculator("Laser cutting", "Laser", "Compare beam deliveries and estimate the fastest possible melt-and-blow cut.",
               (MATERIAL, F("delivery", "Beam delivery", default="Fibre", choices=("Fibre", "Free beam"), kind="choice"),
                F("power", "Laser power", "W", 2000, above=0), F("absorb", "Absorption", "%", 40, above=0, maximum=100), F("thickness", "Sheet thickness", "mm", 4, above=0),
                F("vapour", "Vaporised fraction", "%", 0, minimum=0, maximum=100), F("wavelength", "Wavelength, free beam", "µm", 10.6, above=0),
                F("m2", "Beam quality M², free beam", "", 4, minimum=1), F("beam", "Beam diameter at lens, free beam", "mm", 40, above=0),
                F("fibre", "Fibre diameter", "µm", 100, above=0), F("collimator", "Collimator focal length", "mm", 60, above=0),
                F("focal", "Focusing lens focal length", "mm", 125, above=0), F("length", "Cut length", "m", 10, minimum=0)),
               estimate(laser_cutting), "Lumped heat capacity model; Steen and Mazumder, Laser Material Processing."),
    Calculator("Learn from my cuts", "Laser", "Write a few cuts that you really made. Get a starting speed and a range for the next sheet.",
               (F("cuts", "Your good cuts: thickness [mm], speed [m/min]", default=CUTS, kind="text"), MATERIAL, F("power", "Laser power", "W", 2000, above=0), F("absorb", "Absorption", "%", 40, above=0, maximum=100),
                F("kerf", "Width of the cut", "mm", 0.21, above=0), F("thickness", "Next sheet thickness", "mm", 5, above=0)),
               own_cuts, "Heat balance of the cut, corrected with a least-squares fit of your own cuts."),
    Calculator("Light the metal takes", "Laser", "Which laser fits which metal? See how much light goes in and how much comes back.",
               (F("metal", "Metal", default="Copper", choices=tuple(OPTICAL), kind="choice"), F("laser", "Laser", default="Fibre, 1.07 µm", choices=tuple(LASERS), kind="choice"),
                F("angle", "Angle from the vertical", "deg", 0, minimum=0, maximum=89), F("light", "Polarisation", default="Mixed", choices=("Mixed", "P, in the plane", "S, across the plane"), kind="choice"),
                F("power", "Laser power", "W", 2000, above=0)), estimate(light_taken), "Fresnel equations; optical constants from refractiveindex.info (CC0)."),
    Calculator("Moving heat source", "Laser", "Melt pool size and temperature map of a conduction weld.",
               (MATERIAL, F("power", "Source power", "W", 1500, above=0), F("absorb", "Absorption", "%", 40, above=0, maximum=100),
                F("speed", "Travel speed", "mm/s", 10, above=0), F("t0", "Preheat temperature", "°C", 25), F("thickness", "Plate thickness", "mm", 10, above=0)),
               estimate(weld_pool), "Rosenthal thick-plate solution."),
    Calculator("EDM removal rate", "Non-conventional", "Pulse energy, removal rate and time for die-sinking EDM.",
               (F("voltage", "Discharge voltage", "V", 25, above=0), F("current", "Discharge current", "A", 30, above=0),
                F("fraction", "Power fraction at the workpiece F_c", "", 0.183, above=0, maximum=1), F("t_on", "Pulse on-time", "µs", 110, above=0),
                F("t_off", "Pulse off-time", "µs", 150, minimum=0), F("rho", "Density", "kg/m³", 7545, above=0),
                F("enthalpy", "Erosion enthalpy h_ef", "MJ/kg", 4.488, above=0), F("erosion", "Erosion efficiency W_s", "", 0.5, above=0, maximum=1),
                F("volume", "Volume to remove", "mm³", 5000, above=0), F("availability", "Machine availability", "%", 40, above=0, maximum=100)),
               estimate(edm), "Energy balance of spark erosion."),
    Calculator("Abrasive waterjet", "Non-conventional", "Jet speed, water flow, pump power and abrasive use.",
               (F("pressure", "Water pressure", "MPa", 380, above=0), F("orifice", "Orifice diameter", "mm", 0.33, above=0),
                F("cd", "Discharge coefficient", "", 0.65, above=0, maximum=1), F("cv", "Velocity coefficient", "", 0.98, above=0, maximum=1),
                F("psi", "Compressibility coefficient ψ", "", 0.97, above=0, maximum=1), F("abrasive", "Abrasive flow", "kg/min", 0.35, minimum=0),
                F("efficiency", "Pump efficiency", "", 0.8, above=0, maximum=1), F("feed", "Feed rate", "mm/min", 200, above=0),
                F("path", "Cut length", "m", 2, minimum=0)), estimate(waterjet), "Bernoulli and momentum balance."),
]
