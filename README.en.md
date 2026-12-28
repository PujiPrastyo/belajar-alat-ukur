<h1 align="center">Belajar Alat Ukur</h1>

<p align="center">
  <a href="README.md">Bahasa Indonesia</a> · <b>English</b>
</p>

<p align="center">
  A free Windows simulator for learning to use electronic test instruments.<br>
  Try one of its puzzles right here:
</p>

<p align="center">
  <img src="dokumen/en/tebak.webp" alt="The sound is gone. An audio amplifier on a breadboard with four measured points: B2 1.5 V, A4 4.8 V, C4 0.89 V, and A6 0 V" width="100%">
</p>

This amplifier should take a 1 kHz tone from **GEN** and make it louder at **A6**. You have measured four points:

| Point | Measured | Expected |
|---|---|---|
| B2, transistor base | 1.5 V, no signal | 1.5 V, with a 400 mVpp signal |
| A4, collector | 4.8 V, no signal | 4.8 V, with a 1.7 Vpp signal |
| C4, emitter | 0.89 V, no signal | 0.89 V, with a 390 mVpp signal |
| A6, output | 0 V, no signal | 0 V, with a 1.7 Vpp signal |

<details>
<summary><b>Hint 1</b></summary>

Every DC voltage is healthy. So is the transistor really the broken part?

</details>

<details>
<summary><b>Hint 2</b></summary>

The signal is there at GEN, but gone by the time you reach B2. What sits between them?

</details>

<details>
<summary><b>The answer</b></summary>

**The 10 µF input capacitor is open.** The transistor's operating point stays correct, because no DC flows
through a capacitor anyway. Only the signal is lost.

</details>

## That's one of 39 cases

In the app, you place the probes, turn the knobs, and track down the cause yourself. The circuits are really
calculated: change one resistor, and the waveform, the needle, and the supply current all follow.

> "This 12 V lamp is bright on a car battery, but dim on my power supply."
>
> "The microcontroller says it can't find the sensor."
>
> "Sometimes my radio hums, sometimes it dies."

<p align="center">
  <a href="https://github.com/PujiPrastyo/belajar-alat-ukur/releases/latest"><img src="dokumen/en/unduh.webp" alt="Download for Windows" width="300"></a><br>
  <sub>Windows 10 or 11, 64-bit · 20 MB · no account, no internet needed · in Indonesian and English</sub>
</p>

<p align="center">
  <img src="dokumen/gerak.webp" alt="A multimeter knob turns and the needle rises, a function generator changes the wave on the oscilloscope, then an LED blinks on the breadboard" width="720">
</p>

## Never held one of these before?

Start with the lessons. There are 90, and you try every step on the instrument straight away. After that come five
daily questions, 9 projects on the lab bench, and 33 worksheets to repeat with real instruments.

<table>
  <tr>
    <td width="25%" align="center" valign="top">
      <a href="dokumen/multimeter.webp"><img src="dokumen/ubin-multimeter.webp" alt="Analog multimeter, modelled on Sanwa YX360TRF"></a><br>
      <b>Analog multimeter</b><br>
      <sub>Sanwa YX360TRF<br>13 lessons</sub>
    </td>
    <td width="25%" align="center" valign="top">
      <a href="dokumen/digital.webp"><img src="dokumen/ubin-digital.webp" alt="Digital multimeter, modelled on Sanwa CD800a"></a><br>
      <b>Digital multimeter</b><br>
      <sub>Sanwa CD800a<br>13 lessons</sub>
    </td>
    <td width="25%" align="center" valign="top">
      <a href="dokumen/lcr.webp"><img src="dokumen/ubin-lcr.webp" alt="LCR meter, modelled on DER EE DE-5000"></a><br>
      <b>LCR meter</b><br>
      <sub>DER EE DE-5000<br>12 lessons</sub>
    </td>
    <td width="25%" align="center" valign="top">
      <a href="dokumen/osiloskop.webp"><img src="dokumen/ubin-osiloskop.webp" alt="Oscilloscope, modelled on GW Instek GDS-1022"></a><br>
      <b>Oscilloscope</b><br>
      <sub>GW Instek GDS-1022<br>15 lessons</sub>
    </td>
  </tr>
  <tr>
    <td width="25%" align="center" valign="top">
      <a href="dokumen/logika.webp"><img src="dokumen/ubin-logika.webp" alt="Logic analyzer, modelled on 8 channels, PulseView"></a><br>
      <b>Logic analyzer</b><br>
      <sub>8 channels, PulseView<br>12 lessons</sub>
    </td>
    <td width="25%" align="center" valign="top">
      <a href="dokumen/pembangkit.webp"><img src="dokumen/ubin-pembangkit.webp" alt="Function generator, modelled on GW Instek SFG-2110"></a><br>
      <b>Function generator</b><br>
      <sub>GW Instek SFG-2110<br>14 lessons</sub>
    </td>
    <td width="25%" align="center" valign="top">
      <a href="dokumen/catudaya.webp"><img src="dokumen/ubin-catudaya.webp" alt="Power supply, modelled on GW Instek GPP-4323"></a><br>
      <b>Power supply</b><br>
      <sub>GW Instek GPP-4323<br>11 lessons</sub>
    </td>
    <td width="25%" align="center" valign="top">
      <a href="dokumen/en/meja-lab.webp"><img src="dokumen/ubin-lab.webp" alt="Lab bench with a breadboard"></a><br>
      <b>Lab bench</b><br>
      <sub>All instruments together<br>9 projects, 6 faults</sub>
    </td>
  </tr>
</table>

Click a picture for a closer look. *Belajar alat ukur* is Indonesian for "learning measuring instruments".

<details>
<summary><b>More pictures</b></summary>

The home page. Each mark on the arc is a lesson, and the needle points to the next one. The progress shown is an
example.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="dokumen/en/beranda-gelap.webp">
  <img src="dokumen/en/beranda-terang.webp" alt="Home page with one large multimeter under a scale arc, and all eight instruments in a row below it">
</picture>

The same amplifier in the app, with a different fault:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="dokumen/en/kasus-gelap.webp">
  <img src="dokumen/en/kasus.webp" alt="The Cases page on the lab bench: an audio amplifier measured with a multimeter and an oscilloscope">
</picture>

</details>

> [!WARNING]
> Passing a lesson here does not make you ready to measure mains voltage. Follow your instrument's manual, and
> work on high voltage only with someone experienced.

## Installing

1. Download `Pasang-BelajarAlatUkur-<version>.exe` from the [releases page](https://github.com/PujiPrastyo/belajar-alat-ukur/releases/latest).
2. Run it and follow the steps. You don't need administrator rights. The installer is in Indonesian: **Lanjut**
   is Next, **Pasang** is Install, and **Selesai** is Finish.
3. The app also starts in Indonesian. Click the gear on the left, then choose **English** under
   **Bahasa / Language**.

**If you see "Windows protected your PC".** The installer isn't digitally signed yet, so Windows doesn't
recognise its publisher. To check that the file is genuine, run this in your download folder and compare the
result with the SHA-256 on the releases page:

```powershell
Get-FileHash .\Pasang-BelajarAlatUkur-*.exe
```

If they match, choose **More info**, then **Run anyway**. If you'd rather not, you can
[run the app from its source code](#running-from-source).

Your progress is stored only on your computer. You can back it up from the settings page.

## Good to know

- The instruments follow the original manuals and photos, but the results haven't been compared with real
  instruments in a lab. Don't use the app as a calibration reference.
- The 1-Wire and `.sr` readers have only been tested with signals made by the simulator itself.
- The breadboard and the logic analyzer's wires need a mouse. Everything else works from the keyboard.
- The English hasn't been checked by a native speaker yet.

Do you have readings from a real YX360TRF or CD800a, a PulseView recording, a correction to the English, or a
mistake to report? [Tell me here](https://github.com/PujiPrastyo/belajar-alat-ukur/issues), in English or Indonesian.

### Running from source

You need Python and PyQt5. Tested with Python 3.15 on Windows 10.

```powershell
pip install -r requirements.txt
```

```powershell
python AlatUkur/main.py
```

The code, its comments, and the [developer guide](PENGEMBANG.md) are in Indonesian.

## License

Copyright © 2026 PujiPrastyo. You may use, study, change, and share this program under the
[GNU General Public License version 3](LICENSE). It comes with no warranty. The installer includes Python (PSF
license), PyQt5 (GPL v3), and Qt 5 (LGPL v3).

This project is not affiliated with or endorsed by Sanwa, GW Instek, DER EE, or sigrok. Instrument names and logos
belong to their owners and are used only to show which instrument is being simulated.
