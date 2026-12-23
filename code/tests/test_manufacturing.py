import math

import numpy as np
import pytest
from matplotlib.figure import Figure

import manufacturing as mf
from calcsheet import InputError, to_markdown

CALCS = {c.name: c for c in mf.CALCULATORS}


@pytest.mark.parametrize("calc", CALCS.values(), ids=CALCS)
def test_defaults_run_plot_and_export(calc):
    result = calc.run()
    figure = Figure()
    result.plot(figure)
    figure.canvas.draw()
    assert calc.name in to_markdown(calc, {}, result)


@pytest.mark.parametrize("material,seconds", [("Mild steel", 13.8), ("Cast iron", 6.8), ("Titanium", 3.0)])
def test_heating_time_matches_worked_example(material, seconds):
    # 6 kW, 20 % absorption, 20 mm square spot, 25 to 900 degC
    assert CALCS["Laser surface heating"].run(material=material).data["t_on"] == pytest.approx(seconds, abs=0.06)


def test_heating_solution_satisfies_the_heat_equation():
    k, a, q, x, t, dx, dt = 40.0, 1e-5, 1e7, 2e-3, 1.0, 1e-5, 1e-4
    T = lambda x, t: float(mf.heating(x, t, q, k, a))
    left = (T(x, t + dt) - T(x, t - dt)) / (2 * dt)
    right = a * (T(x + dx, t) - 2 * T(x, t) + T(x - dx, t)) / dx**2
    assert left == pytest.approx(right, rel=1e-3)
    assert -k * (T(1e-7, t) - T(0, t)) / 1e-7 == pytest.approx(q, rel=1e-3)


def test_cooling_rate_matches_numerical_derivative():
    d = CALCS["Laser surface heating"].run().data
    m, t, h = mf.MATERIALS["Mild steel"], 2 * d["t_on"], 1e-4
    T = lambda s: float(mf.heating(0, s, d["q"], m.k, m.alpha) - mf.heating(0, s - d["t_on"], d["q"], m.k, m.alpha))
    assert d["cooling"] == pytest.approx((T(t + h) - T(t - h)) / (2 * h), rel=1e-4)


def test_focus_matches_worked_examples():
    calc = CALCS["Laser cutting"]
    free = calc.run(delivery="Free beam", power=2500, m2=4, beam=40, focal=200).data
    fibre = calc.run(delivery="Fibre", power=1700, fibre=100, collimator=60, focal=125).data
    assert free["d0"] == pytest.approx(0.270, abs=1e-3)
    assert fibre["d0"] == pytest.approx(0.208, abs=1e-3)
    assert fibre["irradiance"] > free["irradiance"]


def test_cutting_energy_balance_closes():
    d, m = CALCS["Laser cutting"].run().data, mf.MATERIALS["Mild steel"]
    mass_rate = d["v"] * d["d0"] * 1e-3 * 4e-3 * m.rho
    assert mass_rate * (m.cp * (m.tm - 20) + m.lf) == pytest.approx(0.4 * 2000)


def test_melt_pool_boundary_is_at_melting_point():
    d, m = CALCS["Moving heat source"].run().data, mf.MATERIALS["Mild steel"]
    for xi, r in ((d["front"], d["front"]), (-d["tail"], d["tail"])):
        assert 25 + mf.rosenthal(xi, r, d["q"], m.k, m.alpha, 0.01) == pytest.approx(m.tm, rel=1e-6)
    assert d["front"] < d["half"] < d["tail"]


def test_edm_duty_cycle_and_linearity():
    calc = CALCS["EDM removal rate"]
    d = calc.run().data
    assert d["duty"] == pytest.approx(0.4231, abs=1e-4)
    assert calc.run(current=60).data["rate"] == pytest.approx(2 * d["rate"])


def test_waterjet_matches_worked_examples():
    calc = CALCS["Abrasive waterjet"]
    d = calc.run().data
    assert d["vj"] == pytest.approx(829, abs=1)
    assert d["flow"] * 6e4 == pytest.approx(2.91, abs=0.01)
    assert d["v"] == pytest.approx(740, abs=1)
    pure = calc.run(pressure=300, orifice=0.25, abrasive=0).data
    assert pure["power"] / 1e3 == pytest.approx(9.25, abs=0.05)
    assert pure["v"] == pure["vj"]


def test_light_straight_down_matches_the_short_formula():
    for metal, rows in mf.OPTICAL.items():
        for n, k in rows:
            short = 4 * n / ((n + 1)**2 + k**2)
            for light in ("Mixed", "P, in the plane", "S, across the plane"):
                assert mf.absorbed(n, k, 0, light) == pytest.approx(short, rel=1e-9)


def test_copper_is_a_mirror_for_a_fibre_laser_but_not_for_blue_light():
    calc = CALCS["Light the metal takes"]
    fibre, blue = calc.run(), calc.run(laser="Blue diode, 0.45 µm")
    assert fibre.data["a"] < 0.06 < 0.4 < blue.data["a"] and not fibre.checks[0].ok and blue.checks[0].ok
    assert calc.run(metal="Iron and steel").data["a"] > 5 * calc.run(metal="Iron and steel", laser="CO2, 10.6 µm").data["a"]


def test_flat_light_in_the_plane_goes_in_better():
    n, k = mf.OPTICAL["Iron and steel"][3]
    assert mf.absorbed(n, k, 85, "P, in the plane") > 5 * mf.absorbed(n, k, 0) > mf.absorbed(n, k, 85, "S, across the plane")
    assert all(0 < mf.absorbed(n, k, a) < 1 for a in range(0, 90, 5))


CUTS = CALCS["Learn from my cuts"]


def ideal(h):
    return 60 * mf.cutting_speed(2000, 0.4, 0.21e-3, h * 1e-3, mf.MATERIALS["Mild steel"], 0)


def test_cuts_that_follow_a_rule_give_the_rule_back():
    text = "\n".join(f"{h} {ideal(h) * 0.5 * h**-0.2}" for h in (1, 2, 4, 8))
    d = CUTS.run(cuts=text, thickness=3).data
    assert d["middle"] == pytest.approx(ideal(3) * 0.5 * 3**-0.2, rel=1e-6) and d["low"] < d["middle"] < d["high"]


def test_three_cuts_of_one_sheet_use_the_average_share():
    d = CUTS.run(cuts=f"4 {ideal(4) * 0.5}\n4 {ideal(4) * 0.5}\n4 {ideal(4) * 0.5}", thickness=6).data
    assert d["middle"] == pytest.approx(ideal(6) * 0.5)


def test_range_holds_about_nine_of_ten_new_cuts():
    rng, inside = np.random.default_rng(3), 0
    for _ in range(400):
        noisy = lambda h: ideal(h) * 0.5 * math.exp(rng.normal(0, 0.1))
        d = CUTS.run(cuts="\n".join(f"{h} {noisy(h)}" for h in (2, 3, 4, 6, 8)), thickness=5).data
        inside += d["low"] <= noisy(5) <= d["high"]
    assert 0.86 < inside / 400 < 0.94


def test_warns_outside_the_cuts_and_for_impossible_cuts():
    ok = lambda **k: {c.name: c.ok for c in CUTS.run(**k).checks}
    assert not ok(thickness=20)["Thickness is inside your cuts"]
    assert not ok(cuts=f"2 {2 * ideal(2)}\n3 {2 * ideal(3)}\n4 {2 * ideal(4)}")["Your cuts are possible"]


@pytest.mark.parametrize("text", ["2 3\n3 2", "2 3 4\n1 1\n2 2", "a b", "0 3\n1 2\n3 4"])
def test_bad_cuts_are_refused(text):
    with pytest.raises(InputError):
        CUTS.run(cuts=text)


def test_estimates_say_that_they_are_estimates():
    for c in CALCS.values():
        assert (c is CUTS) != any("estimate from physics" in n for n in c.run().notes), c.name
