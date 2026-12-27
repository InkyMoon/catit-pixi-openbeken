# Catit Pixi Smart Feeder on OpenBeken

Local firmware logic for the **Catit Pixi Smart Feeder** (model 43752, Hagen) after replacing the stock Tuya firmware of its **WBR3** module (Realtek RTL8720CF) with [OpenBeken](https://github.com/openshwprojects/OpenBK7231T_App). No cloud: everything runs on the device, and Home Assistant talks to it over MQTT.

Teardown, flashing and stock firmware analysis: [Elektroda topic](https://www.elektroda.com/rtvforum/topic4190006.html).

## Features

- **Feed now**: write N (1-12) to channel 20 (`Feed_now`). The motor runs until N portions are counted, then brakes.
- **Portion counting**: the portion sensor (PA02) gives very short pulses, about 10 grouped pulses per portion. They are counted by interrupt (`Counter_r`); a portion is a pulse after at least ~1.2 s of silence.
- **Jam recovery** (as in the stock firmware): 6 s without a portion → stop, reverse 2 s, retry, at most twice, then `Jam` = 1.
- **Schedule**: 4 meals (hour, minute, portions; 0 = disabled), only when `Auto_mode` is on. It runs on the device with NTP time and daylight saving time, so it keeps working without Home Assistant or Wi-Fi.
- **Settings stored in flash** (`prog.bat` in LittleFS), restored at boot.
- **Hopper level** every 5 s; fault LED solid on a jam, blinking when empty.
- **Button**: short press = feed `Button_portions` (if `Button_enabled`); 5 s press = safe mode (AP), also only if `Button_enabled`. With the button disabled, 5 quick power cycles still reach safe mode.
- **Boot guard**: button and feed requests are ignored for 10 s after boot.
- **Offline fallback** (as in the stock firmware): without valid time, feed `Button_portions` every 8 hours.

Tested on OpenBeken 1.18.327 to 1.18.329.

## Files

| File | |
|---|---|
| `pins.txt` | Pinout, to paste once in the OpenBeken console |
| `gen_autoexec.py` | **Source** of the script: edit this file |
| `autoexec.bat` | Generated script, with comments (channel map, measurements, OpenBeken pitfalls) |
| `deploy.sh` | Generates, uploads the script without comments, checks it and reboots |
| `tools/obk_upload.py` | Reliable LittleFS upload for RTL87X0C (single TCP segment + read-back) |

## Install

1. Flash OpenBeken (see the Elektroda topic), connect it to Wi-Fi and to your MQTT broker.
2. Paste `pins.txt` in the web console, reboot.
3. `./deploy.sh <device IP>` (Python 3 and curl). Or upload `autoexec.bat` from the web app (LittleFS tab), but see the size note below.
   Set the timezone (and optionally a local time server) at build time; the default is Europe/Paris. `NTP_SERVER` must be an IPv4 address (OpenBeken does not resolve names for NTP):
   `TIMEZONE=America/Chicago NTP_SERVER=192.168.1.10 ./deploy.sh <device IP>`
4. In the web app, run `scheduleHADiscovery 1` to create the Home Assistant entities.

The device gets the script **without comments**: the OpenBeken HTTP upload truncates files above ~10 KB on this chip.

## Channels (Home Assistant)

| Channel | Name | |
|---|---|---|
| 20 | `Feed_now` | write 1-12 to feed now |
| 50 | `Auto_mode` | follow the schedule (1) or manual (0) |
| 51-62 | `Meal_N_hour`, `Meal_N_minute`, `Meal_N_portions` | meal 1 = 51-53, meal 2 = 54-56, meal 3 = 57-59, meal 4 = 60-62 |
| 23 | `Button_portions` | portions for a button press and the offline fallback |
| 24 | `Button_enabled` | |
| 25 | `Beep_before_meal` | |
| 21 | `Hopper_empty` | 0/1 |
| 34 | `Jam` | 0/1, last meal ended on a jam |
| 22 | `Last_meal_portions` | portions actually dispensed |
| 13 | `USB_power` | 1 = USB, 0 = batteries |

Hardware and internal channels are private (not exposed to Home Assistant). The full map is at the top of `autoexec.bat`.

## Home Assistant notes

- OpenBeken discovery publishes the text entities' commands with `retain`. A retained `Feed_now` command would replay a meal at every reconnect: overwrite it with `0` (e.g. an automation on `<topic>/20/set` that publishes `0`, retained, a few seconds later). The boot guard already ignores it right after boot.
- On lwIP 2.0.x chips (including RTL87X0C), OpenBeken before 1.18.329 drops the MQTT connection when it receives an **empty** payload. Fixed in 1.18.329 ([#2355](https://github.com/openshwprojects/OpenBK7231T_App/pull/2355), [#2356](https://github.com/openshwprojects/OpenBK7231T_App/pull/2356)).

## Calibration

Measured on my unit: one portion every ~4.5 s, **~5.7 g per portion** with my dry food. The portion threshold (38 ticks, ~1.2 s) and the jam timeout (190 ticks, ~6 s) are in the `feed_loop` section of `gen_autoexec.py`; a loop tick is ~32 ms.

## License

MIT
