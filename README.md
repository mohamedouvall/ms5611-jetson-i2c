# Read an MS5611 over I²C on the Jetson Orin Nano

Read atmospheric pressure in millibars and temperature in degrees Celsius from an MS5611-01BA03. Use the single-reading script to inspect the calibration and raw sensor values, or stream compensated measurements to the terminal.

## Hardware setup

This example uses an NVIDIA Jetson Orin Nano 8 GB Developer Kit, a GY-63 breakout carrying the MS5611-01BA03, and six jumper connections. Power down the Jetson before wiring. Use the physical pin numbers on its 40-pin **J12** expansion header and the printed signal labels on the breakout.

```text
Jetson Orin Nano · J12                   GY-63 · MS5611
─────────────────────                   ──────────────
 Pin  1   3.3 V   ─────────────────────  VCC   Sensor power
 Pin  6   Ground  ─────────────────────  GND   Common ground
 Pin  5   SCL     ─────────────────────  SCL   Bus 7 clock
 Pin  3   SDA     ─────────────────────  SDA   Bus 7 data
 Pin 14   Ground  ─────────────────────  CSB   Address 0x77
                                        SDO   Leave open
 Pin 17   3.3 V   ─────────────────────  PS    Select I²C
```

PS high selects I²C. CSB low selects address **0x77**. For another bus or address, edit BUS and ADDR in ms5611_i2c.py. [Interactive pinout](https://physicalfleet.io/pinout#pin=3) · [Orin Nano J12 header](https://jetsonhacks.com/nvidia-jetson-orin-nano-gpio-header-pinout/) · [Sensor datasheet](https://www.amsys-sensor.com/downloads/data/MS5611-01BA03-AMSYS-datasheet.pdf)

## Run on the Jetson

From this repository, use Python 3 and a user account with access to the I²C device.

```sh
sudo apt-get install i2c-tools python3-venv
i2cdetect -l
ls -l /dev/i2c-7
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python ms5611_i2c.py
```

The single-reading command prints the eight PROM words, raw pressure (D1), raw temperature (D2), and the compensated readings. To keep reading, run the following command. Press Ctrl+C to stop.

```sh
python read_continuously.py
```

To save the continuous output while viewing it, run `python -u read_continuously.py | tee sensor_log.txt`.

## How measurements work

After a reset, the driver reads the factory calibration coefficients. Each measurement starts separate pressure and temperature conversions at an oversampling ratio of 4096. The driver waits for each conversion, reads the 24-bit ADC result, and applies temperature compensation. The continuous reader pauses for half a second after printing each pair.

## Troubleshooting

- **Missing device file** — check which I²C adapter corresponds to the header on your carrier board.
- **Permission denied** — check your account’s permissions on that device file.
- **Remote I/O error** — check the bus number, sensor address, power, ground, and SDA/SCL connections.
- **Invalid calibration** — run the single-reading script to inspect the PROM words. The driver rejects zero calibration coefficients. It does not implement a PROM CRC check.
