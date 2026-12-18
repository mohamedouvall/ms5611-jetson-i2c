import time
from ms5611_i2c import MS5611

sensor = MS5611()

try:
    sensor.reset()
    sensor.read_prom()

    while True:
        d1, d2 = sensor.read_raw(osr=4096)
        r = sensor.compensate(d1, d2)
        print(f"T={r['temperature_c']:.2f} C | P={r['pressure_mbar']:.2f} mbar")
        time.sleep(0.5)

finally:
    sensor.close()
