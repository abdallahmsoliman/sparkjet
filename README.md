# SparkJet

[![Tests](https://github.com/abdallahmsoliman/sparkjet/actions/workflows/tests.yml/badge.svg)](https://github.com/abdallahmsoliman/sparkjet/actions/workflows/tests.yml)

**For engineers who cut metal with lasers, sparks or water.**

![The home screen of SparkJet with its seven tools](assets/home.png)

**Status:** Working software.

**Built with:** Python, PySide6, NumPy, SciPy, Matplotlib

**My role:** This is my own project. I had the idea, designed it, built it and tested it.

See how fast you can cut and how hot the metal gets, before you waste any. SparkJet also tells you when its answer should not be trusted.

## What you can do

- See how a laser heats and cools the metal
- Estimate the cutting speed
- See which laser fits which metal
- See the melted zone around a moving laser
- Estimate how fast EDM removes metal
- Estimate the speed and power of a waterjet
- Write your own cuts, and get a speed range for the next sheet
- Save a case and open it again
- Use it in English or in Arabic

## Start it

You need Python 3.12 or newer. On Windows:

```
git clone https://github.com/abdallahmsoliman/sparkjet.git
cd sparkjet/code
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

## The tools

| Tool | Use it to |
|---|---|
| [Laser surface heating](docs/worked-examples.md#laser-surface-heating) | How long must the beam stay on to reach a hardening temperature? |
| [Laser cutting](docs/worked-examples.md#laser-cutting) | Compare beam deliveries and estimate the fastest possible melt-and-blow cut. |
| [Learn from my cuts](docs/worked-examples.md#learn-from-my-cuts) | Write a few cuts that you really made. Get a starting speed and a range for the next sheet. |
| [Light the metal takes](docs/worked-examples.md#light-the-metal-takes) | Which laser fits which metal? See how much light goes in and how much comes back. |
| [Moving heat source](docs/worked-examples.md#moving-heat-source) | Melt pool size and temperature map of a conduction weld. |
| [EDM removal rate](docs/worked-examples.md#edm-removal-rate) | Pulse energy, removal rate and time for die-sinking EDM. |
| [Abrasive waterjet](docs/worked-examples.md#abrasive-waterjet) | Jet speed, water flow, pump power and abrasive use. |

## In this repository

| Folder | What is inside |
|---|---|
| [code](code/) | The app |
| [tests](tests/) | The automatic tests |
| [docs](docs/) | Worked examples with pictures |
| [assets](assets/) | The pictures |

## Built on

This project stands on open source work. Thank you to the people who made it.

- [refractiveindex.info database](https://github.com/polyanskiy/refractiveindex.info-database) (CC0): how iron, aluminium, titanium and copper take the light of four lasers.
- [SciPy](https://github.com/scipy/scipy) (BSD licence): the numbers. [Matplotlib](https://github.com/matplotlib/matplotlib) draws the pictures.

The idea, the design and the rest of the code are mine.

## How I checked it

45 automatic tests pass. Several compare the app with solved examples from a manufacturing course.

To run the tests yourself, go back to the main folder:

```
cd ..
pytest tests
```

## What is missing

The metal is treated as if its properties never change with heat. The light table is for clean, cold metal. Laser cutting shows the best possible case, so a real machine will be slower. The tool Learn from my cuts corrects this with your own cuts, but nobody has tried it with a real machine yet.

This is a learning tool. Do not use it as the only check of a real structure or machine.

<details>
<summary><b>More details</b></summary>

### How it works

- Laser heating uses the half-space solution for a constant surface flux, including cooling after switch-off.
- Cutting speed comes from an energy balance on the kerf, with fibre or free-beam focusing.
- Your own cuts are divided by the ideal speed, and a least-squares fit gives the share that your machine reaches. The range should hold nine of ten new cuts, and a test checks that.
- The moving heat source uses the Rosenthal solution and finds the melting isotherm numerically.
- The light that a metal takes comes from the Fresnel equations with measured optical constants.
- EDM and waterjet use energy and momentum balances.

### Tests in detail

Heating times, focused spot sizes, jet speeds and pump power match worked examples from a manufacturing course. The heating solution is also checked against the heat equation itself.

### Limits in detail

Constant material properties. Cutting speed is an upper bound because conduction is ignored.

### Files

| Path | Contents |
|---|---|
| `code/manufacturing.py` | the process models |
| `code/arabic.py` | the Arabic words |
| `code/calcsheet/` | shared inputs, checks, reports and window |
| `tests/` | tests |
| `docs/` | worked examples |
| `assets/` | screenshots |

### References

- Carslaw and Jaeger, constant flux on a half-space
- Lumped heat capacity model
- Steen and Mazumder, Laser Material Processing
- Rosenthal thick-plate solution
- Energy balance of spark erosion
- Bernoulli and momentum balance

</details>

<div dir="rtl">

## بالعربية

اعرف سرعة القطع وحرارة المعدن قبل أن تهدر أي قطعة. ويخبرك SparkJet أيضًا متى لا تثق بإجابته.

- شاهد كيف يسخّن الليزر المعدن ثم يبرد
- قدّر سرعة القطع
- اعرف أي ليزر يناسب أي معدن
- شاهد منطقة الانصهار حول ليزر متحرك
- قدّر سرعة إزالة المعدن بالشرارة
- قدّر سرعة نفث الماء وقدرته
- اكتب قطعك واحصل على مدى سرعة للوح التالي
- احفظ الحالة وافتحها مرة أخرى
- استخدمه بالإنجليزية أو بالعربية

</div>

## License

MIT, see [LICENSE](LICENSE).

Made by [Abdallah Soliman](https://abdallahmsoliman.github.io/) · [LinkedIn](https://www.linkedin.com/in/abdallah392)
