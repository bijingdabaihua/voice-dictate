# Dictate product review (v0.1 before release)

Perspective: A Chinese developer who uses Claude Code/terminal to write things every day. This is the first time I heard about this tool.
From downloading to first successful dictation, where do you hesitate, get stuck or give up.

## Positioning in one sentence

**Local dictation keys for Chinese developers: Press and hold the left Option key to speak, release it to bring up the screen, and the recording will not come out of the machine. **

Don't talk about it as "another speech-to-text tool." The real difference is three words:
**Chinese technical context, press and talk, completely native**.

## The complete path used by the user for the first time

1. See the video on station B → click GitHub / Gitee in the introduction
2. Open README → Find DMG → Download 132 MB
3. Open DMG → drag in Applications
4. First startup → intercepted by Gatekeeper → go to system settings to release
5. Setup Wizard → Download 1.8 GB model → Authorize three permissions → Restart
6. Press and hold the left Option to say the first sentence → the text appears

In this path, steps 4 and 5 are the biggest loss points. What the product can control is to explain each step clearly.
cannot control is Apple's signature policy and model volume.

## P0: Must be resolved before publishing

### 1. Signature and notarization

Currently ad-hoc signing, no Apple Developer ID. Consequences:

- The first opening was intercepted by Gatekeeper
- Every time it is rebuilt, TCC permissions may become invalid and the user must re-authorize

(v0.1 has put the Python interpreter into `Contents/MacOS/`, permission pop-up window and system settings
Show Dictate, no longer python3. )

**Suggestion**: If possible, spend $99/year to buy a Developer ID and use `CODESIGN_IDENTITY`
Construct and notarize. If there are no conditions, at least put "What to do if blocked" in the README, video, and setup wizard?
and "Reauthorization after upgrade" should be written clearly. This is the biggest experience debt before launch.

### 2. The first wizard must be able to be completed independently

The wizard now includes model download, three permissions, restart, and the direction is correct. It is recommended to add:

- Add a sentence "Why is it needed" below the permission line: microphone = recording; auxiliary function = paste; input monitoring = hotkey
- Model download display percentage + Downloaded MB / Total MB + Estimated time remaining
- Provide a retry button and error reason (network/disk/mirror) when the download fails
- Add a **5 second trial** after completion: let the user press and hold to say a sentence, and see the text appear in the example box on the spot
- The "Finish" button remains disabled until the model and all three permissions are ready; it says next to which one is missing

### 3. Permission exceptions must be diagnosable

The most common request for help from users is "hotkey not responding". Add a **authority physical examination** to the menu:

```
Microphone Authorized
Accessibility function Unauthorized [Go to enable]
Input Monitoring Authorized
Model loaded
Audio device USB EarPods
```

The physical examination results can be directly copied into text to facilitate issuing issues. Much more effective than asking users to scroll through logs.

### 4. Publications must be verifiable

- GitHub Releases upload DMG, attached SHA-256
- README clearly states system requirements, installation steps, and privacy boundaries on the first screen
- The version number is consistent with the Info.plist, README, and Release titles
- Gitee mirror synchronization Release, not only synchronizing code

## P1: Do it as soon as possible after publishing

| Function | Why |
| --- | --- |
| Start automatically at boot | The dictation tool should be permanent; now it needs to be opened manually every time it is restarted |
| Settings window | Language, model, microphone, and hotkeys currently need to be changed to JSON; ordinary users will not |
| Model management | Display used space, support deletion/switching 0.6B/1.7B, download breakpoint resume |
| Microphone selection | The default device may be a monitor or a virtual sound card; the input device should be selectable in the menu |
| Update check | Check GitHub Releases at startup and prompt for new versions; do not update silently |
| Microphone reconnect | One-click reconnect after sleeping/switching devices, instead of just automatically retrying once |
| Feedback entrance | "Report a problem" in the menu directly opens the GitHub issue, with version and log path attached |

## P2: Differentiated functions (do it with caution)

- Custom replacement rules ("cloud code" → "Claude Code") are more controllable than long hot word lists
- Switch language/hot words by application (terminal vs chat vs mail)
- Dictation history (off by default, saved locally, clear privacy switch)
- More detailed streaming delay settings (accuracy vs screen loading speed)
- Defaults for English/Japanese and more languages

Don’t do: cloud synchronization, account, meeting minutes, real-time translation. These will distract from the positioning of "local gadgets".

## Competing products and alternatives

| Solution | Advantages | Opportunities for Dictate |
| --- | --- | --- |
| macOS comes with dictation | Zero installation, system level | Chinese technical terms, Chinese and English mixed speaking, press and hold to speak feel |
| Paid tools such as Superwhisper | Mature, beautiful interface | Free, open source, local, changeable |
| Whisper command line solution | Multiple model choices | No need to configure Python/model, just install it and use it |
| Input method voice | Combined with input method | Does not rely on input method, any App can be used |

Don't belittle system dictation in the video, directly demonstrate "system dictation writes Claude Code into cloud code"
This specific difference is more convincing than parameter comparison.

## Copywriting and trust

- Say "Recordings will not be uploaded", do not say "No need to connect to the Internet at all"; downloading the model for the first time requires an Internet connection
- Say "Chinese-English mixed language and technical terms perform better", don't say "accuracy rate 100%"
- Say "Apple Silicon, macOS 15+", don't imply support for Intel/Windows
- Make it clear that the log does not record text by default; `log_transcriptions` is a debugging switch
- Open source licenses, third-party components, and model licenses are released

## Publish rhythm suggestions

1. **v0.1.0**: current function + completed P0 + README/video, GitHub Release + Gitee mirror
2. **v0.1.x**: Fix permissions, audio equipment, and installation issues according to the issue
3. **v0.2.0**: Auto-start at boot + Setting window + Model management
4. **v0.3.0**: Differentiated functions such as replacement rules/configuration by application

After the release of Station B, we will focus on three types of feedback: failure to install, permissions not taking effect, and recognition effects not meeting expectations.
The first two categories are product issues, and the third category involves deciding whether to change to a larger model or adjust the heat word.
