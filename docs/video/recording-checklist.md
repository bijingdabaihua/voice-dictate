# Dictate 90 second video · Recording checklist

## 1. Before recording

### Machine and environment

- [ ] Apple Silicon Mac (M1 and above), macOS 15+
- [ ] Set the display resolution to 1920×1080 or 2560×1440, and finally export to 1080p
- [ ] Turn off all notifications except "Do Not Disturb Mode": system notifications, WeChat, Feishu, Slack, and email
- [ ] Turn on "Do Not Disturb" and confirm that notifications will not pop up during recording.
- [ ] Clear the desktop: leaving only demonstration projects, terminals, and browsers
- [ ] Set the Dock to automatically hide, or keep only the necessary icons
- [ ] Menu bar cleaning: remove personal software icons, VPN, sync disk, password manager, etc.
- [ ] Browser with clean user configuration: no personal bookmarks, no history, no login status
- [ ] The demonstration project uses a dedicated demo warehouse to hide the real user name, private path, and API Key.
- [ ] Turn off iCloud desktop sync and any software that pops up during recording

### Recording software

- [ ] OBS Studio 30+ or Screen Studio (OBS recommended, free and controllable)
- [ ] OBS output: 1920×1080, 60fps, H.264, CBR 30–50 Mbps
- [ ] Audio: 48kHz, dual audio tracks (Track 1 Microphone, Track 2 System Sound)
- [ ] Record to local SSD, reserve at least 10GB space
- [ ] When using OBS for the first time, you need to authorize it in "System Settings → Privacy and Security → Screen Recording"
- [ ] First record a 10-second test clip and play it back to confirm that the picture is clear, there is no frame drop, and the sound is normal.

### Microphone and Sound

- [ ] USB condenser mic or EarPods microphone, 10–15cm from mouth
- [ ] Add a pop filter; if not, turn the microphone slightly away when speaking
- [ ] The input level peak value is controlled between -12dB and -6dB, without popping sound.
- [ ] Record 10 seconds of ambient noise for later noise reduction
- [ ] Record the narration separately, do not record it at the same time as the screen operations; the operation sounds will be recorded later.
- [ ] Turn off the air conditioner, fan, and keyboard sound when recording narration; mute the phone

### App Status

- [ ] Complete three authorizations in advance: microphone, auxiliary function, input monitoring
- [ ] Restart the App after authorization to confirm that the hotkeys really work
- [ ] The model has been downloaded and the menu bar status is "Ready"
- [ ] hotkey set to left Option
- [ ] Language is set to Chinese
- [ ] Add to the hot word list: Claude Code, MCP, cc-connect
- [ ] "Automatic Enter" is closed
- [ ] "Restore Clipboard after Pasting" is turned on
- [ ] "Mute other sounds during dictation" is turned on
- [ ] Test the complete process 3 times in succession: press and hold → speak → release → paste
- [ ] Confirm that no permission request or system authorization box will pop up during recording

### Demonstration material

- [ ] Claude Code terminal opens a demo project, font size 18–20pt
- [ ] The browser opens a blank input box or chat window, and the font size is enlarged.
- [ ] Prepare 3 lines of demonstration (see below)
- [ ] Prepare a playable music/video for silent presentation
- [ ] Prepare the editor window for `hotwords.txt`
- [ ] Prepare GitHub warehouse page and Gitee mirror page
- [ ] The QR code points to the project homepage or Releases, scan it with your mobile phone in advance

### Three demonstration lines

1. Help me change this interface to streaming output, add error handling and unit testing.
2. Change the response of this API to SSE, use EventSource to receive it on the front end, and leave the configuration on the MCP side unchanged for now.
3. It can be used even when the Internet is disconnected, and the recording will not be uploaded.

> Don’t recite the lines too smoothly, keep some natural pauses; but don’t have too many “uh, that”s.

## 2. Recording

### General

- [ ] Each shot is recorded separately, and the announcement board is announced at startup: "Shot 03, take 02"
- [ ] Record 2 more seconds of beginning and end of each shot to facilitate editing
- [ ] Slow down the mouse movement and pause for half a second before clicking to allow the audience to see the position clearly
- [ ] Don't move the mouse quickly; use Screen Studio's mouse highlight/zoom when needed
- [ ] Do not switch resolution, scaling, or light and dark modes while recording
- [ ] Do not display your real name, email address, company name, private warehouse, or chat content

### Demonstration footage

- [ ] Shot 03: Close up the menu bar first, then press the left Option; HUD real-time subtitles must be completely in the shot
- [ ] Shot 03: After letting go, wait until the text is actually pasted before stopping recording.
- [ ] Shot 04: When Chinese and English are mixed, the camera must be able to see clearly that the English terms have not been translated
- [ ] Shot 05: Turn off Wi-Fi first and close up the network icon in the menu bar; turn on Wi-Fi after the results are out
- [ ] Shot 06: Silent demonstration retains system sound, allowing the audience to hear the music disappear and resume
- [ ] Shot 07: Only display 3-5 lines of the hot word file, do not reveal your personal word list
- [ ] All demonstrations retain the real delay; if it is accelerated later, the screen will be marked with "acceleration"

### Sound

- [ ] Tink/Pop prompt sound recorded to the App (system audio track)
- [ ] If it is not recorded, the sound effect will be added at the corresponding time later.
- [ ] Play back each shot once to make sure there is no popping sound or keyboard impact.
- [ ] When the narration and operation are recorded separately, the narration speed is 10% slower than usual.

## 3. After recording

### Clip

- [ ] Timeline: 1920×1080, 60fps
- [ ] The finished film is controlled at 88-92 seconds; Station B has the best completion rate in 90 seconds
- [ ] There must be words or actions in the first 3 seconds, do not stay in black screen
- [ ] The first "Press and hold to speak → text appears" appears within 15 seconds
- [ ] Cut out segments that wait for model loading, permission pop-ups, and input method candidate boxes that stay too long
- [ ] Use only hard cuts and slight whoosh for transitions, no fancy transitions
- [ ] The screen text is written in PingFang SC Bold, with white text and black strokes, up to two lines.

### Subtitles

- [ ] Import `subtitles.srt` and proofread the time code sentence by sentence
- [ ] Burn Chinese subtitles; the accuracy of automatic subtitles at station B is unstable, do not rely on it
- [ ] 16–20 words per line, maximum two lines; do not block HUD and menu bar
- [ ] Technical terms remain as they are in English: Claude Code, SSE, EventSource, MCP, Qwen3-ASR, MLX

### Audio

- [ ] Narration loudness -16 to -14 LUFS, music down to -28 to -24 LUFS
- [ ] Overall export -14 LUFS, true peak -1dBTP
- [ ] Music has no voice and no copyright risk; priority is given to Bilibili Music Library / Uppbeat / Artlist
- [ ] The music is blank or very soft from 0:00–0:15, enters at 0:15, and fades out at 1:20
- [ ] Keep Tink/Pop/Keyboard/Click sounds, but don't overpower the narration

### Screen

- [ ] Slightly increase the contrast, do not overpower the black, and the terminal text must be clear
- [ ] Do not add filters or vignetting to the entire frame
- [ ] Key interfaces can be zoomed in slowly by 1.05–1.1 times, and do not zoom in frequently.
- [ ] Check every frame: no notifications, no personal paths, no API Keys

### Export

- [ ] H.264，1920×1080，60fps，16:9，12–20 Mbps
- [ ] Audio AAC 320kbps, 48kHz
- [ ] File name: `dictate-bilibili-v1.mp4`
- [ ] After exporting, read it completely and confirm that the subtitles, sounds, and images are correct.

## 4. B-roll shot list

- [ ] Five statuses of the menu bar icon: loading, ready, recording, recognizing, error
- [ ] The floating window increases from small to high, and real-time subtitles appear word by word.
- [ ] The text will be automatically pasted to the terminal after letting go.
- [ ] Menu bar expansion: hotkeys, automatic carriage return, restore clipboard, mute
- [ ] The background music is muted during playback and will be restored after letting go.
- [ ] `hotwords.txt` editor window
- [ ] Menu bar after turning off Wi-Fi
- [ ] Three permissions for the first run wizard (if implemented)
- [ ] Model download progress bar (if implemented)
- [ ] GitHub warehouse page, README, Releases, star button
- [ ] Gitee mirror page
- [ ] End card QR code close-up

## 5. Common rollover points

- **Permission request pops up during recording**: Authorize in advance and restart the App, and test again before recording.
- **Permissions become invalid after rebuilding the App**: ad-hoc signature changes will invalidate old authorizations; do not rebuild before recording.
- **OBS stops after Wi-Fi is turned off**: Confirm to record to local, do not record to cloud/network disk.
- **Notification in camera**: Do Not Disturb mode + close WeChat/Feishu/Slack.
- **Microphone popping**: Reduce the input gain, stay away from the microphone, and playback after recording.
- **Mouse too fast**: The audience cannot see the click position clearly; slow down and zoom in later if necessary.
- **HUD font is too small**: Enlarge the HUD during recording or crop it later, but do not distort it.
- **Resolution mismatch**: When the monitor is 2560×1440, the OBS output is still set to 1920×1080; do not record to 4K and then press.
- **Music Copyright**: Do not use pop songs, film and television original sounds; use Bilibili music library or music library that is clearly commercially available.
- **Exaggerated functions**: Do not add subtitles with unrealized functions such as automatic updates, Windows, and cloud synchronization.
- **Pretend one-click installation**: If the first version is still a script installation, it will be like a real script installation; the audience can see it.

## 6. Final check before uploading

- [ ] The title should not exceed 80 words and contain at least two of "macOS", "voice input" and "Claude Code"
- [ ] Cover 16:9, large characters are in the safe area, and can be seen clearly on the mobile phone
- [ ] Introduction including GitHub/Gitee link, system requirements, permission description
- [ ] tags within 10, related to the content
- [ ] Pinned comments include project address and troubleshooting instructions
- [ ] Division: Technology → Computer Technology
- [ ] Release time: 19:00–22:00 on weekdays or 20:00 on weekends
- [ ] Reply to comments within 1 hour of posting to collect installation/permissions issues
