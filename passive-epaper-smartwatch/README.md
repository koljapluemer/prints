# passive e-paper "smartwatch"

Shows any image on the [Waveshare ESP32-S3-ePaper-1.54G](https://www.waveshare.com/esp32-s3-epaper-1.54g.htm)
(200×200, black / white / yellow / red). A local web page dithers the image
and sends it over USB serial. There is no Wi-Fi, BLE or battery logic, because those
parts are removed from this board. The panel keeps the image with no power.

```
firmware/   Arduino sketch: receives a framebuffer over USB serial, refreshes the panel
web/        index.html: pick an image, crop, dither to 4 colours, send via Web Serial
```

## Flash the firmware

Needs `arduino-cli` with the ESP32 core (tested with `esp32:esp32` 3.3.11). No extra
libraries are needed.

```sh
arduino-cli core install esp32:esp32        # once
cd firmware
arduino-cli compile
arduino-cli upload                          # port defaults to /dev/ttyACM0
```

`firmware/sketch.yaml` holds the FQBN and port. Change the port there or pass
`-p /dev/ttyACMx`. The explicit board options (OPI PSRAM, 8 MB flash, USB CDC on
boot) matter: the generic `esp32s3` defaults boot-loop on this module and
hide `Serial` on the USB port. Written out, the FQBN is:

```
esp32:esp32:esp32s3:PSRAM=opi,PartitionScheme=default_8MB,FlashSize=8M,USBMode=hwcdc,CDCOnBoot=cdc
```

If the upload can't connect, hold **BOOT** while you plug in USB (or while you press
RESET), then upload again.

## Upload an image

1. Open `web/index.html` in **Chrome or Edge**, which have Web Serial (Firefox and Safari don't).
   Opening it as a `file://` page works, or run `python3 -m http.server -d web` and
   open <http://localhost:8000>. Use `localhost` exactly: the `http://0.0.0.0:8000`
   link that http.server prints, and LAN IPs, aren't secure contexts, and Chrome
   switches off Web Serial on them.
2. Drop, paste or pick an image. Adjust fit, rotation, dither method, brightness,
   contrast and saturation. The right-hand preview is what gets sent.
3. **Connect**, choose the board's port (`/dev/ttyACM0`, "USB JTAG/serial debug unit"),
   then **Send to display**. The full refresh takes about 20 s (the panel flickers, which is normal).

Only one program can hold the serial port at a time. Click **Disconnect** (or close
the tab) before `arduino-cli upload`/`monitor`, and close the monitor before connecting.
If Chrome reports "device has been lost", unplug and replug the board.

## Serial protocol

So you can script it without the web page:

| direction | bytes |
|---|---|
| host → board | `EPD4` followed by 10000 bytes of framebuffer |
| board → host | `OK\n` when all bytes arrived, `DONE\n` after the refresh |
| board → host | `ERR timeout (n/10000 bytes)\n` if the payload stalls for 2 s; `READY\n` at boot |

Framebuffer: 200 rows from top to bottom, 50 bytes per row, 4 pixels per byte with the
leftmost pixel in the top two bits. Pixel values: `0` black, `1` white, `2` yellow, `3` red.

For example, to fill the screen red from a shell:

```sh
stty -F /dev/ttyACM0 raw 115200
{ printf 'EPD4'; head -c 10000 /dev/zero | tr '\0' '\377'; } > /dev/ttyACM0
```

## Hardware notes

From Waveshare's [docs](https://docs.waveshare.com/ESP32-S3-ePaper-1.54G) and
[example repo](https://github.com/waveshareteam/ESP32-S3-ePaper-1.54G):

| signal | GPIO |
|---|---|
| EPD power enable (active **LOW**) | 6 |
| BUSY (LOW = busy) | 8 |
| RST | 9 |
| DC | 10 |
| CS | 11 |
| SCK | 12 |
| MOSI | 13 |

The pins are the same as the black/white 1.54" board, but the controller is different
(2 bits per pixel, no partial refresh). The init sequence in `firmware.ino` comes from
Waveshare's `08_E_paper_test/EPD_1in54g.cpp`. After each refresh the panel is
powered down and put into deep sleep. The firmware doesn't clear the screen at boot,
so the last image stays.

The dithering matches against slightly muted colours (`PALETTE[].match` in
`index.html`) that are closer to how the yellow and red ink really look. If the photos
look off on the real panel, tweak those values.
