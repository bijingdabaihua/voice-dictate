# Dictate

Dictate is a local push-to-talk tool for Apple Silicon Macs. Hold a key of your choice, speak, then release to paste the transcript at your cursor. It works in Claude Code, editors, and other apps that accept pasted text. By default, you review the text and press Enter yourself.

![Dictate shows the transcript in a floating window](assets/dictation-preview.png)

**[Download Dictate for Mac](https://github.com/bijingdabaihua/voice-dictate/releases/latest)** · [Report an issue](https://github.com/bijingdabaihua/voice-dictate/issues)

Requires Apple Silicon and macOS 15 or later. The first launch downloads a roughly 1.8 GB Qwen3-ASR model. After setup, Dictate runs recognition locally with MLX and does not upload recordings.

## First time use

1. Open DMG, drag **Dictate** into "Applications" and launch it from there. The current version has not been notarized by Apple; if it is intercepted, you can find the startup record in "System Settings → Privacy and Security" and select "Open Anyway".
2. Follow the wizard to download the model, and turn on **microphone** (recording), **input monitoring** (monitoring dictation keys), and **Accessibility** (pasting text). If prompted to restart, exit and reopen Dictate.
3. Put the cursor into the terminal, editor or chat input box. By default, press and hold **Left Option** to speak, release to view the results.

### Change to your own dictation key

Click the Dictate icon in the menu bar → **Rebind Hotkey…** → Click the key you want to use. Then press and hold this key to start dictation, release it to end, and the selection will be automatically saved. Supports a single ordinary key or commonly used modifier key. It is recommended to choose an infrequently used one: ordinary keys may still be received by the current application.

### Daily use

- **Cancel this dictation**: Press Esc while holding down the dictation key (except when the dictation key itself is set to Esc).
- **Chinese and English mixed**: Click "Edit Hotwords…" in the menu and add project names or abbreviations that are easy to hear, such as Claude Code, MCP.
- **Paste and Send**: Restore the previous clipboard by default after pasting. "Enter automatically after speaking" can be turned on separately in the menu.
- **Privacy**: The recording is processed in memory, Dictate does not upload the audio, and the log does not write the recognition text by default.

## Configuration and hot words

Configuration file: `~/Library/Application Support/Dictate/config.json`
Hot word file: `~/Library/Application Support/Dictate/hotwords.txt` (the menu "Edit Hotwords…" can be opened directly)

Common configuration items:

| Field | Default Value | Description |
| --- | --- | --- |
| `hotkey_keycode` | `58` | The keycode that triggers the hotkey, default left Option |
| `language` | `"Chinese"` | `"Chinese"` forces Chinese; `"English"` forces English; `"auto"` leaves it to the model for judgment |
| `auto_enter` | `false` | Automatically press enter after pasting |
| `restore_clipboard` | `true` | Restore the original clipboard content after pasting |
| `mute_audio` | `true` | Mute system output during recording |
| `model` | `"Qwen3-ASR-0.6B"` | Model directory name, can be changed to 1.7B |
| `device` | `null` | Enter the device number; `null` uses the system default microphone |
| `max_record_seconds` | `60` | Single recording limit |

Add one term per line. Use terms the model often mishears.

```
Claude Code
MCP
cc-connect
```

Keep the hotword list short. A list that is too long may cause streaming decoding to repeat hot words or even misidentify common words.

### Want to dictate English

Change `language` to `"English"` and restart the App. It is recommended to keep `"Chinese"` when speaking a mixture of Chinese and English.
English technical terms are generally left unchanged.

### Change to a larger model

0.6B is the fastest. If you are pursuing accuracy, you can download 1.7B:

```bash
HF_ENDPOINT=https://hf-mirror.com .venv/bin/hf download \
  Qwen/Qwen3-ASR-1.7B --local-dir \
  "$HOME/Library/Application Support/Dictate/models/Qwen3-ASR-1.7B"
```

Then change the `model` in `config.json` to `"Qwen3-ASR-1.7B"` and restart the App.

## FAQ

**Hotkey not responding**

Open the menu "Check Permissions" and confirm that the microphone, Accessibility, and input monitoring all display "Authorized".
Auxiliary functions and input monitoring are two lists, don't open just one.

**Why do permissions always fail? **

The current installation package uses a temporary signature. After updating or replacing an app, macOS may require reauthorization. Please start Dictate from "Applications" and use "Check Permissions" in the menu to see which item is missing; if necessary, remove the old entry in the system settings and authorize the current application.

**Microphone suddenly cannot record sound**

First make sure the microphone is really connected: open "System Settings → Sound → Input" and look at the device list
Do you have headphones or a USB microphone. Mac mini does not have a built-in microphone and requires an external microphone.

If the device displays normally in the system, but the App still prompts that the recording failed: click on
"Reconnect Microphone", which will reinitialize the audio system. If it still doesn't work, click "Restart App".
After long-term operation, sleep wake-up, or hot-plugging of audio devices, the audio subsystem may enter an abnormal state.

**The first recognition is very slow**

It takes a few seconds to more than ten seconds to load the model for the first time, and it will remain in memory thereafter. Please wait while the hourglass appears on the menu bar.

**Company Computer/Managed Mac Unable to authorize**

Accessibility and input monitoring may be disabled by MDM policy, requiring contacting IT.

**Uninstall**

Exit the App, delete `/Applications/Dictate.app`, and then delete as needed
`~/Library/Application Support/Dictate/` and `~/Library/Logs/Dictate/`.

## Run from source code

```bash
git clone https://github.com/bijingdabaihua/voice-dictate.git
cd voice-dictate

python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python dictate.py
```

The first run will also open the setup wizard and download the model. During development, just change `dictate.py` and restart the process.

```bash
make test    # pytest
make lint    # ruff
make run # Run directly with .venv
```

### Build App

```bash
./packaging/build-app.sh # Self-contained App + DMG, output to dist/
SKIP_DMG=1 ./packaging/build-app.sh # Only build .app
./packaging/build-dev-app.sh # App for development, dependent warehouse .venv
```

Self-contained builds download portable Python and dependencies, which is slow the first time; cached thereafter.
When you have a Developer ID, you can sign like this:

```bash
CODESIGN_IDENTITY="Developer ID Application: Your Name (TEAMID)" \
  ./packaging/build-app.sh
```

## Project structure

```
dictate.py # Menu bar App main body (recording, recognition, paste, HUD, setup wizard)
assets/make-icon.py # Generate monochrome App icon
packaging/launcher.c # App startup shell
packaging/Info.plist # Bundle information and permission description
packaging/build-app.sh # Self-contained build + DMG
packaging/build-dev-app.sh # Build for development
download-model.sh # Download the model from the command line
requirements.txt # Development dependencies
requirements-app.txt # Direct dependencies packaged within the App
tests/ # Core logic tests
docs/video/ # Station B introduces video scripts, storyboards, and subtitles
docs/product-review.md # Pre-release product review and roadmap
```

## Acknowledgments

- [Qwen3-ASR](https://github.com/QwenLM/Qwen3-ASR) — Speech recognition model
- [mlx-qwen3-asr](https://github.com/moona3k/mlx-qwen3-asr) — MLX inference implementation
- [MLX](https://github.com/ml-explore/mlx) — Apple Silicon machine learning framework
- [rumps](https://github.com/jaredks/rumps) — Menu bar App packaging
- [PyObjC](https://github.com/ronaldoussoren/pyobjc) — macOS native API bindings

Licenses for third-party components are found in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## License

[MIT](LICENSE) © 2026 bijingdabaihua
