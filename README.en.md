# Make Your Xiaomi Vacuum Speak with Your Own Sounds

[🇪🇸 Español](README.md) · [🇬🇧 English](README.en.md)

Change the sounds on a Xiaomi Robot Vacuum-Mop 2S (`ijai.vacuum.v19`) without root. It may also work with other Xiaomi or Mijia vacuums that use the `ijai.vacuum` chip.

The tool sends Xiaomi's official `download-voice` command through Xiaomi's cloud. Your robot then downloads the voice pack from a small web server on your computer.

## Open the app

Open Terminal. On a Mac, press **⌘ Space**, type “Terminal,” and open it. You need Python 3, `ffmpeg`, and `zip`. If you use Homebrew, install them with:

```bash
brew install python ffmpeg zip
```

On Debian or Ubuntu, use:

```bash
sudo apt install python3 python3-venv ffmpeg zip
```

Paste this block into Terminal. It downloads the project and sets it up. You only need to do this once:

```bash
git clone https://github.com/vanhoteen/ijai-voice-pack.git
cd ijai-voice-pack
git clone https://github.com/PiotrMachowski/Xiaomi-cloud-tokens-extractor
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export TOKEN_EXTRACTOR_DIR="$PWD/Xiaomi-cloud-tokens-extractor"
python3 scripts/webui.py
```

When Terminal shows `http://localhost:8000`, open that address in your browser. Keep Terminal open while you use the app.

Each time you want to open the app again, open Terminal and paste this block. You do not need to install it again. If you saved the project in a different place, change the first line:

```bash
cd ijai-voice-pack
source .venv/bin/activate
export TOKEN_EXTRACTOR_DIR="$PWD/Xiaomi-cloud-tokens-extractor"
python3 scripts/webui.py
```

## Video and screenshots

### Video

[![Watch the demo video](https://img.youtube.com/vi/O13gwCj7Ff8/hqdefault.jpg)](https://youtu.be/O13gwCj7Ff8)

**Add sounds**

![Sign in and add sounds](docs/screenshots/01-prepara-sonidos.png)

**Choose the sounds to replace**

![List of vacuum sounds](docs/screenshots/02-frases.png)

**Build the pack, send it, and try the voice**

![Send the pack and try the voice](docs/screenshots/03-envia-y-prueba.png)

The project includes an original demo of droid-like beeps in [`demo/`](demo/). The beeps are made with code and do not use copyrighted audio.

## Legal note

- Do not upload copyrighted audio to your copy of this project. This includes movie voices, official Xiaomi voice packs, and game sounds. Use audio you made, have a license for, or that is in the public domain.
- This project does not include a Xiaomi voice pack. You need to provide your own. The demo was made with code and has no third-party audio.
- Use this tool at your own risk. It does not change the robot's firmware, but no one can guarantee the result.

## How it works

1. The robot ignores `download-voice` over local Wi-Fi. It accepts the command through Xiaomi's cloud and downloads the URL you give it over plain HTTP.
2. The pack is a `.zip` file. It has `.mp3` files in the top folder and an `md5.ini` file with a checksum for each file. Audio should be mono, 48,000 Hz, about 128 kbps, and have no ID3 tags.
3. The robot checks the ZIP's MD5 and the checksums inside it. The pack is not signed.
4. The voice ID must be a real language, such as `es_ES`, `en_US`, or `ru_RU`. If you use a made-up ID, the robot downloads the pack but rejects it and returns to Chinese.
5. Do not build a new ZIP from scratch. The robot may reject it. Start with a copy of the base pack and replace only the sounds you changed. `build_pack.py` does this for you.

## What you need from your robot

Run the Xiaomi cloud tokens extractor. It shows the robot's IP address, local token, cloud device ID (DID), and server (`de`, `us`, `cn`, and so on).

## Base pack

The base pack is a template with 91 sound names and the folder layout the robot expects. You can:

- Click **Create example base pack** in the app. It makes original beeps for all 91 sounds. You can use it as is.
- Use an official pack for your model. This project does not include Xiaomi audio. Put your pack in `base/`.

The sound list and a note about when each sound plays are in [`phrases_ijai_vacuum_v19.tsv`](phrases_ijai_vacuum_v19.tsv). The app shows this list too.

## Audio sources

Use only sounds you have the right to use. You can make your own, use licensed audio, or use audio in the public domain.

The included `beep_gen.py` script makes original beeps. You can also look at the R2-D2 sounds from [Printed Droid](https://printed-droid.com/kb/r2d2-sounds/) and its [Astromech-Sounds GitHub repository](https://github.com/PrintedDroid/Astromech-Sounds) as examples of ZIP files. Printed Droid says it does not own the rights to those MP3 files. Check the rights and get permission from the owners before using them. This project does not include or host those sounds.

## Use the web app

The app runs on your computer. Use it to add a base pack, add sounds, build a ZIP, and send it to your robot. Sounds you upload stay on your computer.

Use the language links at the top of the app to switch between English and Spanish.

Sign in with a QR code from the Mi Home app. Then choose one of these options:

- Upload a ZIP. The app spreads its sounds across the 91 sound names.
- Upload individual files. Each file must have the exact name of the sound you want to replace.
- Make original beeps with `beep_gen.py`.

Click **Build pack.zip**, find your robot, choose a language, and click **Send to robot**. To hear the new voice, click **Locate**. The robot says, “I'm here!”

The login runs on your computer. Your password is not saved or sent to anyone. The app only talks to Xiaomi's official servers to sign in. A session token stays on your computer. You can delete it by clicking **Sign out**.

The web panel only listens on `127.0.0.1`, so other people on your network cannot open it or use your Xiaomi session. A second server on port 8001 only serves `/pack.zip`, which is the file your robot needs.

## Use the command line

```bash
# 0) Sign in to Xiaomi's cloud. QR sign-in avoids email two-step verification.
python3 scripts/cloud_send.py --login-qr

# 1) Put sounds in replacements/ using the exact sound name from the base pack.
#    Example: replacements/11sound_global_clean_start.wav
#    Optional: spread a folder of beeps across the sound names.
python3 scripts/map_beeps.py base/your-pack.zip my-clips/ replacements/

# 2) Build the pack. This converts the audio and adds checksums and file sizes.
python3 scripts/build_pack.py base/your-pack.zip replacements/ out/pack.zip

# 3) Serve the pack over HTTP. Your computer and robot must use the same network.
python3 scripts/http_server.py out/ 8000

# 4) Send the command through Xiaomi's cloud. Use a real language ID.
python3 scripts/cloud_send.py <DID> en_US http://<YOUR_PC_IP>:8000/pack.zip <MD5>

# Optional: watch the install progress.
python3 scripts/watch_voice.py <ROBOT_IP> <TOKEN>
```

To restore the official voice, choose that language again in the Mi Home app.

## Make your own beep demo

```bash
python3 scripts/beep_gen.py out/my_beep.wav "a-seed" 1.5
```

## Credits

The method is based on reverse engineering of `ijai.vacuum.v19`. Cloud sign-in uses [Xiaomi-cloud-tokens-extractor](https://github.com/PiotrMachowski/Xiaomi-cloud-tokens-extractor). The project uses the [MIT license](LICENSE).
