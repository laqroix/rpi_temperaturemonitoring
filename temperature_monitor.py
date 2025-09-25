import time
import datetime
import signal
import traceback
import sys
import select
import logging
import re  # (Unused, but kept)
import board
import RPi.GPIO as GPIO
import adafruit_si7021
from bmp280 import BMP280
from CCS811_RPi import CCS811_RPi  # (Unused, but kept)

try:
    from smbus2 import SMBus
except ImportError:
    from smbus import SMBus
import tty, termios

# Constants
ROWS = 32
RESET_PIN = 15  # WiringPi pin 15 is GPIO14
DC_PIN = 16     # WiringPi pin 16 is GPIO15
SIGNAL_PIN = 16

GPIO.setmode(GPIO.BCM)
GPIO.setup(SIGNAL_PIN, GPIO.OUT)

spi_bus = 0
spi_device = 0
offset = 0  # flips between 0 and 32 for double buffering

# Sensors
hdc1080 = adafruit_si7021.SI7021(board.I2C())
bmp280 = BMP280(i2c_dev=SMBus(1))

# Month reference temperatures (index 1..12 used)
month_temps = [29, 30, 30, 31, 31, 31, 31, 31, 31, 31, 30, 30, 29]

# Logging
logging.basicConfig(filename='/home/pi/disp/disp.log', level=logging.INFO)
logging.info("start")

GPIO.output(SIGNAL_PIN, GPIO.LOW)

state = False
line = ''


def sigterm_handler(_signo, _stack_frame):
    sys.exit(0)


signal.signal(signal.SIGTERM, sigterm_handler)
manual_offset = 0


def printFormatedInfo(humidity, temperature, check_temp, manual_offset, i=None, cooling_time=None):
    if i is not None and cooling_time is not None:
        print(datetime.datetime.now(),str(humidity).ljust(5, '0')," ref:", check_temp," ofs:", manual_offset,"\tmeasured:", str(temperature).ljust(5, '0')," - cooling:", i, "/", cooling_time)
    else:
        print(datetime.datetime.now(),str(humidity).ljust(5, '0')," ref:", check_temp," ofs:", manual_offset,"\tmeasured:", str(temperature).ljust(5, '0'))

while True:
    try:
        month_idx = int(datetime.datetime.now().strftime("%m"))
        check_temp = month_temps[month_idx]

        humidity = round(hdc1080.relative_humidity, 2)
        temperature1 = hdc1080.temperature
        temperature2 = bmp280.get_temperature()
        temperature = round((temperature1 + temperature2) * 0.5, 2) - manual_offset

        if temperature > check_temp or len(line):
            if not line[:-1].isdigit():
                cooling_time = len(line) + 1
            else:
                cooling_time = int(line[:-1])

            state = True
            GPIO.output(SIGNAL_PIN, GPIO.HIGH)

            for i in range(cooling_time):
                humidity = round(hdc1080.relative_humidity, 2)
                temperature1 = hdc1080.temperature
                temperature2 = bmp280.get_temperature()
                temperature = round((temperature1 + temperature2) * 0.5, 2)

                printFormatedInfo(humidity, temperature, check_temp, manual_offset, i + 1, cooling_time)
                time.sleep(60)

            line = ''
            continue
        else:
            state = False
            printFormatedInfo(humidity, temperature, check_temp, manual_offset)
            GPIO.output(SIGNAL_PIN, GPIO.LOW)

        ready, _, _ = select.select([sys.stdin], [], [], 60.0)
        if ready:
            delta = None
            ch = sys.stdin.read(1)
            if ch == '\x1b':  # escape sequence (arrows)
                seq = sys.stdin.read(2)
                delta = {'[A': 0.5, '[B': -0.5}.get(seq)
            if delta:
                manual_offset += delta
                print(f"manual_offset {'increased' if delta > 0 else 'decreased'} to", manual_offset)
            elif ch != '\n':
                line = ch + sys.stdin.readline()
                state = bool(line)


    except Exception as e:
        print("error", e)
        logging.info(traceback.format_exc())
        try:
            logging.info("reinit")
            hdc1080 = adafruit_si7021.SI7021(board.I2C())
            bmp280 = BMP280(i2c_dev=SMBus(1))
            GPIO.setup(SIGNAL_PIN, GPIO.OUT)
            state = False
            GPIO.output(SIGNAL_PIN, GPIO.LOW)
        except Exception:
            logging.info(traceback.format_exc())
            pass
