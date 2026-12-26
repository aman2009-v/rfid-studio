# RFID Studio

**Legacy ESP32 RFID desktop laboratory toolkit**

RFID Studio is a standalone desktop utility for experimenting with an ESP32 and MFRC522 reader using test cards you own. It pairs a Python/Tkinter interface with a companion Arduino sketch over a serial connection. It predates the modular [ESP32 Hub Nexus](https://github.com/aman2009-v/esp32-hub-nexus) project.

## Features

- Select a serial port and connect or disconnect the reader.
- Read a tag's identifier and display device responses.
- Read and write short text on compatible, dedicated writable test cards.
- View live status and a session log, with friendly error messages.
- Separate desktop and firmware implementations.

## Architecture

```text
Python desktop UI (Tkinter)
        | USB serial
ESP32 Arduino sketch
        | SPI
MFRC522 reader + owned test tag
```

## Repository structure

| File | Purpose |
| --- | --- |
| `rfid_studio.py` | Python desktop interface and serial communication |
| `firmware/RFID_Studio_ESP32/RFID_Studio_ESP32.ino` | ESP32 firmware |
| `requirements.txt` | Python serial dependency |
| `docs/TESTING.md` | Manual validation checklist |

## Getting started

You will need an ESP32, MFRC522-compatible reader, compatible blank lab tags, USB data cable, Python 3 with Tkinter, and an Arduino-compatible ESP32 toolchain with the MFRC522 library. Set up the board according to its hardware documentation and the sketch's pin definitions. Compile and upload the sketch to your own ESP32.

Install the Python dependency and launch the desktop application:

```shell
python -m pip install -r requirements.txt
python rfid_studio.py
```

Select the ESP32's available serial port. The firmware and desktop app use 115200 baud. Avoid using the serial port in two applications at once.

## Responsible use

This is a laboratory utility for tags you own and have permission to modify. Use only blank, disposable test tags. Do not use access-control, payment, transit, identity, or other production credentials. A card UID is an identifier, not robust authentication. Do not publish real card identifiers or logs. The legacy firmware is not intended as a production access-control system.

## Current status

Recovered legacy source from the original project archive. No fresh hardware test or release build has been performed for this public snapshot. No card data, private logs, binaries, or credential files are included.

## Roadmap

- Add a simulated serial transport and automated parser tests.
- Improve connection recovery and hardware documentation.
- Clarify supported tag types and error handling.
- Evaluate interoperability with Nexus without replacing this standalone version.

See [contributing](CONTRIBUTING.md), [testing](docs/TESTING.md), and the [license](LICENSE).
