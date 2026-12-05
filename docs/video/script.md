# Dictate 90 seconds product film · oral broadcast and storyboard

- Target platform: Station B
- Finished film duration: 90 seconds
- Format: 1920×1080, 60fps, 16:9
- Audience: Chinese developers using Claude Code/Cursor/Terminal
- Tone: Developer's self-report, real demonstration, no advertising tone

## Positioning in one sentence

Press and hold the left Option key to speak, release it and it will automatically paste to the cursor; the recognition is completely local, and you don’t need to switch the input method when speaking Chinese and English.

## Storyboard

| Timecode | Screen | Narration | Screen text | Sound |
|---|---|---|---|---|
| 0:00–0:05 | Black screen, two lines of large characters appear one after another; keyboard close-up | Typing is forty characters per minute, speaking is two hundred and forty per minute. The rest of the time is wasted on the input method. | Typing 40 wpm / Speaking 240 wpm | Keyboarding SFX; no music |
| 0:05–0:15 | Claude Code terminal, manually typing long requirements and repeatedly deleting them; Chinese input method candidate box | Especially writing requirements for Claude Code. Chinese, English, and technical terms are mixed together, the input method is switched back and forth, and the train of thought is interrupted first. | Switch input method = interrupt thoughts | Keyboard/input method click sound; low-frequency ambient sound |
| 0:15–0:25 | Menu bar icon; hold down Option; floating subtitles at the bottom appear in real time; let go and the text enters the terminal | So I did Dictate. Hold down the left Option and just say. Release it and it will be automatically pasted to the cursor. | Press and hold left Option to speak / release the screen | Tink (start recording) + Pop (end); light electronic music enters from 0:15 |
| 0:25–0:35 | Browser input box, mixed Chinese and English; text appears as it is; then switch back to the terminal | Mixed Chinese and English, no need to switch input method. Words such as Claude Code, SSE, and EventSource can basically be expressed as they are. | Mixed Chinese and English, no input method | Music continues; Pop |
| 0:35–0:45 | Turn off Wi-Fi; continue dictation; result display; menu bar network icon is closed | It runs locally, using Qwen3-ASR and MLX, the recording is not uploaded, and it can be used even if the network is disconnected. Recognition usually takes half a second to three seconds. | Completely offline / recording will not be uploaded | Music continues; Wi-Fi turns off the beep |
| 0:45–0:55 | The menu bar menu expands; hotkeys, automatic carriage return, clipboard restoration, and mute are displayed item by item; background music is muted during playback | The menu bar can change hotkeys, enable automatic carriage return, and restore the clipboard after pasting. It will also automatically mute the background music when speaking and then resume it after speaking. | Automatic carriage return / Restore clipboard / Mute other sounds | Music is suppressed and then resumed; interface click sound |
| 0:55–1:00 | Open hotwords.txt in the editor; display Claude Code and MCP; return to HUD | Commonly used technical terms can be added to the hotword list for more accurate recognition. | Hot words: Claude Code / MCP | Music continues |
| 1:00–1:12 | Quick installation: download dmg, drag into Applications, Gatekeeper release, three permissions for the first wizard, model download progress, restart | The installation package is self-contained, and the first startup will guide you to authorize the microphone, Accessibility, input monitoring, and download the model. Apple Silicon Mac, macOS 15 and above. | Self-contained installation / First time wizard / 1.8GB model / "Open anyway" when blocked | Music continues; progress bar/click sound; whoosh transition |
| 1:12–1:20 | GitHub warehouse page, README, star button; Gitee mirror page | Open source code, both GitHub and Gitee can be found, the link is in the introduction. | GitHub / Gitee / Open Source | Music Continues |
| 1:20–1:30 | End card: Dictate, slogan, two links, QR code | Press and hold to speak, release the screen. If you find it useful, please give it a star or favorite it. | Press and hold to speak, release the screen / GitHub & Gitee | Music fades; end sound effect |

> **Honesty Note:** The installation segment from 1:00–1:12 corresponds to the self-contained installation package of v0.1. If you still use script installation when publishing, please replace this scene and narration with real steps, and do not pretend to be a "one-click installation" in the video. If the first guide and model download have not been completed, do not record the video in advance. v0.1 uses ad-hoc signatures, no notarization, and the Gatekeeper release steps must be shown when opening for the first time.

## Full version of oral broadcast (for dubbing)

> Typing is forty words per minute, speaking is two hundred and forty words per minute. The rest of the time is wasted on the input method.
>
> Especially writing requirements for Claude Code. Chinese, English, and technical terms are mixed together, the input method is switched back and forth, and the train of thought is interrupted first.
>
> So I made Dictate. Hold down the left Option and just say. Release it and it will be automatically pasted to the cursor.
>
> There is no need to switch to the input method when speaking Chinese and English. Words such as Claude Code, SSE, and EventSource can basically be expressed as they are.
>
> It runs locally, using Qwen3-ASR and MLX. The recording is not uploaded and can be used even when the network is disconnected. Recognition usually takes half a second to three seconds.
>
> In the menu bar, you can change hot keys, enable automatic carriage return, and restore the clipboard after pasting. It will also automatically mute the background music when speaking and then resume it after speaking.
>
> Commonly used technical terms can be added to the hot word list for more accurate identification.
>
> The installation package is self-contained, and first launch will guide you to authorize the microphone, accessibility, input monitoring, and download the model. Apple Silicon Mac, macOS 15 and above.
>
> The code is open source and can be found on GitHub and Gitee. The link is in the introduction.
>
> Press and hold to speak, release the screen. If you find it useful, please give it a star or favorite it.

## Key shot execution instructions

### Shot 01 · Hook (0:00–0:05)

- White text on a black background, monospaced fonts, numbers appearing one by one; no fancy animations.
- There must be words in the first frame to avoid blank spaces at the beginning.
- The keyboard SFX is aligned with the numbers; do not lay out music here, leaving it blank will have more impact.

### Shot 02 · Pain Points (0:05–0:15)

- Really record a paragraph and write down the requirements in Claude Code. Don't act too exaggerated.
- Keep one input method switching and one deletion; this is the most sympathetic point for developers.
- Terminal font size 18–20pt, dark theme; hide username, private path, API Key.
- If the input method candidate box does not look good, you can only keep one switch and do not switch repeatedly.

### Shot 03 · First demonstration (0:15–0:25)

- First give the menu bar a close-up (microphone icon), then press left Option.
- The HUD rises from the bottom of the screen and real-time subtitles appear verbatim; no post-acceleration.
- After letting go, switch to the terminal and paste the text; keep the Tink/Pop prompt sound.
- If it is not recognized correctly at the first try, re-record and do not cut it to "instantaneous completion".

### Shot 04 · Chinese and English (0:25–0:35)

- Use a browser input box or chat window and enlarge the font size so that the audience can see it clearly.
- Demonstration lines: **"Change the response of this API to SSE, use EventSource to receive it on the front end, and leave the configuration on the MCP side unchanged."**
- The English terms in the highlighted results have not been translated into Chinese, nor have they been broken down into strange Chinese transliterations.

### Shot 05 · Offline Proof (0:35–0:45)

- Turn off Wi-Fi first and give a close-up of the network icon in the menu bar.
- One more thing: **"It can be used even if the Internet is disconnected, and the recording will not be uploaded."**
- After the results come out, turn on Wi-Fi; do not cut this shot, the audience must see that Wi-Fi is indeed turned off.
- If the system pops up a "no network" prompt, keep it, this is the best proof.

### Shot 06 · Menu function (0:45–0:55)

- Turn on/off item by item, don't click them all at once.
- Silent demonstration: Play a piece of music or video first, the sound will disappear during recording, and it will resume when you let go; the system sound will be retained.
- Do not display personal configuration, private warehouse name, and chat history.

### Shot 07 · Hot words (0:55–1:00)

- Open `hotwords.txt` and display 3–5 words; do not display a long list.
- Say a sentence that contains both "Claude Code" and "MCP" and display the recognition results.

### Shot 08 · Installation (1:00–1:12)

- Use a clean user or virtual machine; use at least an empty Applications directory.
- In the actual order: Download → Drag into Applications → Open for the first time → Gatekeeper release → First time wizard → Three authorizations → Model download → Restart.
- v0.1 does not have Apple Developer ID notarization, and it will be blocked by macOS when opening it for the first time; take a real photo of "System Settings → Privacy and Security → Open Still", do not skip or pretend not to do this step.
- If it takes a long time to download the model, speed it up later and mark it as "download acceleration"; don't pretend to download it in seconds.
- The permissions wizard must be clicked, not P-pictured.

### Shot 09 · Open Source (1:12–1:20)

- GitHub page: README home screen, Releases, star button.
- Gitee mirror page; do not display personal account information or notification red dots.
- You can give the star button a close-up, but don't act like "there are already a lot of stars".

### Shot 10 · End Card (1:20–1:30)

- 3 seconds static: product name + slogan + GitHub / Gitee + QR code.
- The QR code points to the project homepage or Releases; scan it once with your mobile phone before uploading to confirm that it can be scanned.
- The background music fades out, and the last frame stays for 2 seconds to facilitate the interception of recommended pictures for station B.

## Editing rhythm

- The "Press and hold to speak → text appears" screen must appear in the first 15 seconds, do not delay the demonstration until 30 seconds.
- In the demo segment, each shot only talks about one thing; do not change settings and demonstrate input in the same shot.
- The narration and the screen are staggered by half a beat: first say "press and hold left Option", and then press the screen; it is easier for the audience to follow.
- When subtitles are broken up, pause according to the spoken word, do not cut according to the punctuation.
- Only keep one "wow" moment in the entire film (the first auto-paste); follow it with proof and functionality, don't add special effects to every shot.

## Expressions to avoid

- Don't say "Windows/Intel Mac supported".
- Don't talk about "automatic updates", "cloud synchronization", "meeting records" and other functions that have not yet been implemented.
- Don't say "100% accurate"; say "Mixed Chinese and English and technical terms perform better".
- Don't say "No need to connect to the Internet at all"; the accurate statement is "The recording is not uploaded and the recognition is offline; the first download of the model requires an Internet connection".
- Do not refer to model download as "install and use"; first startup must wait until the model download is completed.
