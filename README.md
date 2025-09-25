# Raspberry Pi Temperature Monitoring

Simple Python project for logging and optionally displaying temperature from one or more sensors (e.g. DS18B20) on a Raspberry Pi.

## Features
- Periodic temperature read
- CSV logging (timestamp + value)
- Optional alert thresholds

## Run
```bash
python3 main.py
```

## Output
- logs/temperature.csv (example): `2025-09-25T12:00:00Z,23.625`

## Configuration
Edit constants in `main.py` (interval, log path, thresholds).

## Extend Ideas
- Publish to MQTT
- Push to InfluxDB / Prometheus
- Add systemd service
- Plot via simple Flask web page

## License
MIT (adjust if needed).