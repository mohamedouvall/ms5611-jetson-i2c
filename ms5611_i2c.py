import time
from smbus2 import SMBus

BUS = 7
ADDR = 0x77

CMD_RESET = 0x1E
CMD_ADC_READ = 0x00

CMD_D1_256  = 0x40
CMD_D1_512  = 0x42
CMD_D1_1024 = 0x44
CMD_D1_2048 = 0x46
CMD_D1_4096 = 0x48

CMD_D2_256  = 0x50
CMD_D2_512  = 0x52
CMD_D2_1024 = 0x54
CMD_D2_2048 = 0x56
CMD_D2_4096 = 0x58


class MS5611:
    def __init__(self, bus_num=BUS, address=ADDR):
        self.bus_num = bus_num
        self.address = address
        self.bus = SMBus(bus_num)
        self.prom = [0] * 8

    def close(self):
        self.bus.close()

    def reset(self):
        self.bus.write_byte(self.address, CMD_RESET)
        time.sleep(0.01)  # Allow the sensor to reset before reading calibration data.

    def read_prom(self):
        coeffs = []
        for i in range(8):
            cmd = 0xA0 + (i * 2)
            data = self.bus.read_i2c_block_data(self.address, cmd, 2)
            value = (data[0] << 8) | data[1]
            coeffs.append(value)
        self.prom = coeffs
        return coeffs

    def _conversion_delay(self, cmd):
        # Conversion time depends on the oversampling ratio.
        if cmd in (CMD_D1_4096, CMD_D2_4096):
            return 0.010
        if cmd in (CMD_D1_2048, CMD_D2_2048):
            return 0.005
        if cmd in (CMD_D1_1024, CMD_D2_1024):
            return 0.003
        if cmd in (CMD_D1_512, CMD_D2_512):
            return 0.002
        return 0.001

    def read_adc(self, conv_cmd):
        self.bus.write_byte(self.address, conv_cmd)
        time.sleep(self._conversion_delay(conv_cmd))
        data = self.bus.read_i2c_block_data(self.address, CMD_ADC_READ, 3)
        return (data[0] << 16) | (data[1] << 8) | data[2]

    def read_raw(self, osr=4096):
        if osr == 4096:
            d1_cmd, d2_cmd = CMD_D1_4096, CMD_D2_4096
        elif osr == 2048:
            d1_cmd, d2_cmd = CMD_D1_2048, CMD_D2_2048
        elif osr == 1024:
            d1_cmd, d2_cmd = CMD_D1_1024, CMD_D2_1024
        elif osr == 512:
            d1_cmd, d2_cmd = CMD_D1_512, CMD_D2_512
        elif osr == 256:
            d1_cmd, d2_cmd = CMD_D1_256, CMD_D2_256
        else:
            raise ValueError("OSR must be one of: 256, 512, 1024, 2048, 4096")

        d1 = self.read_adc(d1_cmd)  # pressure raw
        d2 = self.read_adc(d2_cmd)  # temperature raw
        return d1, d2

    def compensate(self, d1, d2):
        # PROM mapping from datasheet:
        # C1..C6 = prom[1]..prom[6]
        C1 = self.prom[1]
        C2 = self.prom[2]
        C3 = self.prom[3]
        C4 = self.prom[4]
        C5 = self.prom[5]
        C6 = self.prom[6]

        if any(c == 0 for c in [C1, C2, C3, C4, C5, C6]):
            raise RuntimeError("PROM coefficients invalid. Read PROM first.")

        # First order
        dT = d2 - C5 * 256
        TEMP = 2000 + dT * C6 / 8388608.0
        OFF = C2 * 65536.0 + (C4 * dT) / 128.0
        SENS = C1 * 32768.0 + (C3 * dT) / 256.0

        # Second order compensation
        T2 = 0.0
        OFF2 = 0.0
        SENS2 = 0.0

        if TEMP < 2000:
            T2 = (dT * dT) / 2147483648.0
            OFF2 = 5.0 * ((TEMP - 2000.0) ** 2) / 2.0
            SENS2 = 5.0 * ((TEMP - 2000.0) ** 2) / 4.0

            if TEMP < -1500:
                OFF2 += 7.0 * ((TEMP + 1500.0) ** 2)
                SENS2 += 11.0 * ((TEMP + 1500.0) ** 2) / 2.0
        else:
            T2 = 0.0
            OFF2 = 0.0
            SENS2 = 0.0

        TEMP -= T2
        OFF -= OFF2
        SENS -= SENS2

        P = (((d1 * SENS) / 2097152.0) - OFF) / 32768.0

        return {
            "temperature_c": TEMP / 100.0,
            "pressure_mbar": P / 100.0,
            "temperature_raw_0p01c": TEMP,
            "pressure_raw_0p01mbar": P,
            "dT": dT,
            "OFF": OFF,
            "SENS": SENS,
        }


def main():
    sensor = MS5611()
    try:
        print(f"Bus   : {sensor.bus_num}")
        print(f"Addr  : 0x{sensor.address:02X}")

        sensor.reset()
        prom = sensor.read_prom()

        print("\nPROM:")
        for i, val in enumerate(prom):
            print(f"  PROM[{i}] = 0x{val:04X} ({val})")

        d1, d2 = sensor.read_raw(osr=4096)
        print(f"\nD1 = 0x{d1:06X} ({d1})")
        print(f"D2 = 0x{d2:06X} ({d2})")

        result = sensor.compensate(d1, d2)

        print("\nRESULT:")
        print(f"  Temperature : {result['temperature_c']:.2f} °C")
        print(f"  Pressure    : {result['pressure_mbar']:.2f} mbar")

    finally:
        sensor.close()


if __name__ == "__main__":
    main()
