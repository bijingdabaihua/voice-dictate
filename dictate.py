#!/usr/bin/env python3
"""Qwen3-ASR Global Dictation (menu bar App）

Press and hold the hotkey to speak. When you release it, it will be automatically recognized and pasted to the current cursor.
Default hotkey: Left Option（Windows Left on the keyboard Alt）。

First run requires authorization:
  1. Microphone
  2. Auxiliary functions (simulation Cmd+V）
  3. Input monitoring (monitoring of global hotkeys)
If the hotkey does not respond after authorization, just exit and reopen it.
"""

from __future__ import annotations

import atexit
import contextlib
import ctypes
import json
import logging
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path

import numpy as np
import objc
import rumps

os_import_error = None
try:
    import Quartz
    from AppKit import (
        NSApplication,
        NSApplicationActivationPolicyAccessory,
        NSBackingStoreBuffered,
        NSBezelStyleRounded,
        NSButton,
        NSColor,
        NSEvent,
        NSFloatingWindowLevel,
        NSFont,
        NSFontAttributeName,
        NSImage,
        NSLineBreakByWordWrapping,
        NSMakeRect,
        NSObject,
        NSOperationQueue,
        NSPanel,
        NSPasteboard,
        NSPasteboardItem,
        NSPasteboardTypeString,
        NSProgressIndicator,
        NSProgressIndicatorStyleBar,
        NSScreen,
        NSSound,
        NSString,
        NSStringDrawingUsesLineFragmentOrigin,
        NSTextAlignmentLeft,
        NSTextField,
        NSView,
        NSWindowCollectionBehaviorCanJoinAllSpaces,
        NSWindowCollectionBehaviorFullScreenAuxiliary,
        NSWindowCollectionBehaviorIgnoresCycle,
        NSWindowCollectionBehaviorTransient,
        NSWindowStyleMaskBorderless,
        NSWindowStyleMaskClosable,
        NSWindowStyleMaskNonactivatingPanel,
        NSWindowStyleMaskTitled,
    )
    from ApplicationServices import (
        AXIsProcessTrusted,
        AXIsProcessTrustedWithOptions,
        kAXTrustedCheckOptionPrompt,
    )
except Exception as exc:
    os_import_error = exc

APP_NAME = "Dictate"
VERSION = "0.1.1"
APP_SUPPORT = Path.home() / "Library" / "Application Support" / APP_NAME
LOG_DIR = Path.home() / "Library" / "Logs" / APP_NAME
MODELS_DIR = APP_SUPPORT / "models"
CONFIG_FILE = APP_SUPPORT / "config.json"
HOTWORDS_FILE = APP_SUPPORT / "hotwords.txt"
LOG_FILE = LOG_DIR / "dictate.log"

# The old version puts the configuration in the project directory; migrates it when starting for the first time to avoid users losing configuration.
LEGACY_ROOT = Path(__file__).resolve().parent
SR = 16000

DEFAULT_CONFIG = {
    "hotkey_keycode": 58,  # Left Option
    "hotkey_name": "Left Option",
    "auto_enter": False,
    "restore_clipboard": True,
    "mute_audio": True,
    "model": "Qwen3-ASR-0.6B",
    "language": "Chinese",  # Force output Chinese, see config_language()
    "device": None,
    "max_record_seconds": 60,
    "log_transcriptions": False,  # By default, the recognition text is not written into the log.
    "first_run_completed": False,
}

DEFAULT_HOTWORDS = """# One hot word per line / Proper noun, will be used as context pass to Qwen3-ASR。
#
# Note: More is not better. Only use proper nouns that are “easy for models to mishear”;
# Python / API / GitHub This type of common word model is already known, but adding too many will interfere with the
# Streaming decoding (the measured long list will make debug is identified as ”development”).
Claude Code
MCP
"""

# language When set to these values, let the model automatically judge.
LANGUAGE_AUTO = {"", "auto", "none", "null", "detect"}

# Modifier keys keycode -> (Name, Device related flag)
MODIFIER_KEYS = {
    54: ("Right Command", 0x00000010),
    55: ("Left Command", 0x00000008),
    56: ("Left Shift", 0x00000002),
    60: ("Right Shift", 0x00000004),
    58: ("Left Option", 0x00000020),
    61: ("Right Option", 0x00000040),
    59: ("Left Control", 0x00000001),
    62: ("Right Control", 0x00002000),
    63: ("Fn", 0x00800000),
}

# The bottom line when the device-related bit does not exist: the same modifier key is common flag
GENERIC_MODIFIER_MASKS = {
    54: 0x00100000, 55: 0x00100000,  # Command
    56: 0x00020000, 60: 0x00020000,  # Shift
    58: 0x00080000, 61: 0x00080000,  # Option
    59: 0x00040000, 62: 0x00040000,  # Control
    63: 0x00800000,                   # Fn
}

KEY_NAMES = {
    36: "Return",
    48: "Tab",
    49: "Space",
    53: "Esc",
    96: "F5",
    97: "F6",
    98: "F7",
    99: "F3",
    100: "F8",
    101: "F9",
    103: "F11",
    105: "F13",
    107: "F14",
    113: "F15",
}

KEY_V = 9
KEY_RETURN = 36
KEY_ESC = 53


def ensure_app_dirs() -> None:
    APP_SUPPORT.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)


def legacy_candidates(name: str) -> list[Path]:
    """Older files may be in the working directory or script directory (repository root/old App resource directory)."""
    return [
        Path.cwd() / name,
        LEGACY_ROOT / name,
        LEGACY_ROOT.parent / name,
    ]


def migrate_legacy_files() -> None:
    """Put the items in the warehouse dictation.json / hotwords.txt Migrate to Application Support。"""
    ensure_app_dirs()
    if not CONFIG_FILE.exists():
        for candidate in legacy_candidates("dictation.json"):
            if candidate.is_file():
                shutil.copy2(candidate, CONFIG_FILE)
                try:
                    old = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
                    old.setdefault("first_run_completed", True)
                    save_config(old)
                except Exception:
                    logging.exception("Field completion failed when migrating old configuration")
                logging.info("Old configuration migrated:%s -> %s", candidate, CONFIG_FILE)
                break
        else:
            save_config(dict(DEFAULT_CONFIG))
    if not HOTWORDS_FILE.exists():
        for candidate in legacy_candidates("hotwords.txt"):
            if candidate.is_file():
                shutil.copy2(candidate, HOTWORDS_FILE)
                break
        else:
            HOTWORDS_FILE.write_text(DEFAULT_HOTWORDS, encoding="utf-8")


def resolve_model_path(value: str) -> Path:
    """Parse the model values in the configuration into actual directories.

    Compatible with old configurations "models/Qwen3-ASR-0.6B", also preferred Application Support
    The newly downloaded model is finally returned to the warehouse. models/。
    """
    raw = Path(os.path.expanduser(str(value)))
    if raw.is_absolute():
        return raw
    name = raw.name
    candidates = [MODELS_DIR / raw, MODELS_DIR / name]
    for legacy in (str(raw), f"models/{name}"):
        candidates.extend(legacy_candidates(legacy))
    for candidate in candidates:
        if candidate.is_dir():
            return candidate.resolve()
    return MODELS_DIR / name


def model_ready(path: Path) -> bool:
    return (path / "config.json").is_file() and any(path.glob("*.safetensors"))


MODEL_REPO = "Qwen/Qwen3-ASR-0.6B"
MODEL_FILES = (
    "config.json",
    "generation_config.json",
    "model.safetensors",
    "preprocessor_config.json",
    "tokenizer_config.json",
    "vocab.json",
    "merges.txt",
    "chat_template.json",
)


def model_endpoint() -> str:
    return os.environ.get("HF_ENDPOINT", "").strip() or "https://hf-mirror.com"


def _retry_download(fn, label: str, attempts: int = 3):
    """Mirror returns occasionally 429/5xx; Wait and try again, respect Retry-After。"""
    for attempt in range(attempts):
        try:
            return fn()
        except Exception as exc:
            if attempt == attempts - 1:
                raise
            wait = min(30, 2**attempt)
            response = getattr(exc, "response", None)
            if response is not None:
                with contextlib.suppress(TypeError, ValueError):
                    wait = max(wait, min(60, int(response.headers.get("Retry-After", 0))))
            logging.warning(
                "%s failed(%s），%d Retry after seconds (%d/%d）",
                label,
                exc,
                wait,
                attempt + 1,
                attempts,
            )
            time.sleep(wait)


def download_model(dest: Path, progress=None) -> None:
    """Download Qwen3-ASR to dest，progress(done, total, filename) Called in the download thread."""
    from huggingface_hub import HfApi, hf_hub_download
    from tqdm.auto import tqdm

    endpoint = model_endpoint()
    logging.info("Download model %s -> %s（endpoint=%s）", MODEL_REPO, dest, endpoint)
    api = HfApi(endpoint=endpoint)
    info = _retry_download(
        lambda: api.model_info(MODEL_REPO, files_metadata=True),
        "Get model information",
    )
    sizes = {s.rfilename: int(s.size or 0) for s in info.siblings}
    files = [name for name in MODEL_FILES if name in sizes]
    if "model.safetensors" not in files:
        raise RuntimeError("Not found in the model warehouse model.safetensors")
    total = sum(sizes[name] for name in files)
    dest.mkdir(parents=True, exist_ok=True)
    done = 0
    if progress:
        progress(0, total, "")

    for filename in files:
        class _Bar(tqdm):
            def update(inner, n=1, base=done, name=filename):
                out = tqdm.update(inner, n)
                if progress:
                    try:
                        progress(min(base + (inner.n or 0), total), total, name)
                    except Exception:
                        logging.exception("Failed to update download progress")
                return out

        _retry_download(
            lambda name=filename, bar=_Bar: hf_hub_download(
                repo_id=MODEL_REPO,
                filename=name,
                local_dir=str(dest),
                endpoint=endpoint,
                tqdm_class=bar,
            ),
            f"Download {filename}",
        )
        done += sizes[filename]
        if progress:
            progress(min(done, total), total, filename)

    if not model_ready(dest):
        raise RuntimeError("Model download completed but verification failed")
    logging.info("Model download completed:%s", dest)


def setup_logging() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[
            RotatingFileHandler(
                LOG_FILE, maxBytes=1_000_000, backupCount=3, encoding="utf-8"
            ),
            logging.StreamHandler(sys.stdout),
        ],
    )


def load_config() -> dict:
    cfg = dict(DEFAULT_CONFIG)
    if CONFIG_FILE.exists():
        try:
            cfg.update(json.loads(CONFIG_FILE.read_text(encoding="utf-8")))
        except Exception as exc:
            logging.warning("Failed to read configuration, using default values:%s", exc)
    return cfg


def save_config(cfg: dict) -> None:
    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = CONFIG_FILE.with_name(CONFIG_FILE.name + ".tmp")
    tmp.write_text(
        json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    tmp.replace(CONFIG_FILE)


def config_language(cfg: dict) -> str | None:
    """Read output language;None means letting the model make automatic judgments.

    Qwen3-ASR Determine the output language according to the language tag: during automatic judgment, a Chinese segment will be misjudged as
    English, the model will output an English translation (streaming subtitles is especially easy because each window re-
    Judgment). Chinese dictation is forced by default Chinese, to prevent the entire paragraph from becoming English.
    """
    value = cfg.get("language", DEFAULT_CONFIG["language"])
    if value is None:
        return None
    text = str(value).strip()
    return None if text.casefold() in LANGUAGE_AUTO else text


def load_context(extra: str = "") -> str:
    """Hot words come from hotwords.txt, press space to splice (Qwen3-ASR of context format)."""
    terms: list[str] = []
    if HOTWORDS_FILE.exists():
        for line in HOTWORDS_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                terms.append(line)
    if extra:
        terms.extend(extra.split())
    return " ".join(dict.fromkeys(terms))


def strip_context_echo(text: str, context: str) -> str:
    """The first block of streaming decoding will occasionally context Spit it out as is and remove it here."""
    text = (text or "").strip()
    context = (context or "").strip()
    if not text or not context:
        return text
    if text.startswith(context):
        return text[len(context) :].lstrip(" ，。,.、")
    if len(text) < len(context) and context.startswith(text):
        return ""
    return text


def to_simplified(text: str) -> str:
    """The model occasionally outputs Traditional Chinese (streaming decoding is more common) and uniformly converts it into Simplified Chinese."""
    if not text:
        return text
    try:
        return NSString.stringWithString_(text).stringByApplyingTransform_reverse_(
            "Traditional-Simplified", False
        )
    except Exception:
        return text


def key_name(keycode: int) -> str:
    if keycode in MODIFIER_KEYS:
        return MODIFIER_KEYS[keycode][0]
    return KEY_NAMES.get(keycode, f"keycode {keycode}")


def input_monitoring_status() -> str:
    """Query the ”input monitoring” permission (no pop-up window).0=Authorized,1=rejected,2=Undecided."""
    try:
        import ctypes

        iokit = ctypes.CDLL("/System/Library/Frameworks/IOKit.framework/IOKit")
        iokit.IOHIDCheckAccess.argtypes = [ctypes.c_uint32]
        iokit.IOHIDCheckAccess.restype = ctypes.c_uint32
        access = iokit.IOHIDCheckAccess(1)  # kIOHIDRequestTypeListenEvent
        return {0: "Authorized", 1: "Denied", 2: "Not determined"}.get(access, f"Unknown({access})")
    except Exception as exc:
        return f"Check failed:{exc}"


def request_input_monitoring() -> None:
    """Trigger the system’s ”Input Monitoring” authorization pop-up window (this permission will not pop up automatically)."""
    try:
        import ctypes

        iokit = ctypes.CDLL("/System/Library/Frameworks/IOKit.framework/IOKit")
        iokit.IOHIDRequestAccess.argtypes = [ctypes.c_uint32]
        iokit.IOHIDRequestAccess.restype = ctypes.c_bool
        iokit.IOHIDRequestAccess(1)  # kIOHIDRequestTypeListenEvent
    except Exception:
        logging.exception("Failed to request input monitoring permissions")


def microphone_status() -> str:
    """Query microphone permissions (AVFoundation）。"""
    try:
        from AVFoundation import AVCaptureDevice, AVMediaTypeAudio

        status = AVCaptureDevice.authorizationStatusForMediaType_(AVMediaTypeAudio)
        return {
            0: "Not determined",
            1: "Restricted",
            2: "Rejected",
            3: "Authorized",
        }.get(status, f"Unknown({status})")
    except Exception:
        return "Unknown"


def request_microphone() -> None:
    try:
        from AVFoundation import AVCaptureDevice, AVMediaTypeAudio

        AVCaptureDevice.requestAccessForMediaType_completionHandler_(
            AVMediaTypeAudio, lambda _granted: None
        )
    except Exception:
        logging.exception("Requesting microphone permission failed")


NO_MIC_MESSAGE = (
    "No microphone detected. Please connect headphones or USB Microphone, in ”System Settings → Sound → Enter”"
    "Confirm that the device appears and try again."
)


class MicrophoneUnavailable(RuntimeError):
    """The system currently has no available audio input devices."""


def pick_input_device(devices, default_input=None, preferred=None):
    """Select an input device from the device list and return (index, info); if not (None, None)。

    Give priority to the device specified in the configuration; if it cannot be found, return to the system default input; if it fails, use the first available one.
    The device for the input channel. The system default input may be -1, passed directly to PortAudio Report
    「Error querying device -1”, so a valid number is always returned here.
    """
    inputs = [
        (index, info)
        for index, info in enumerate(devices)
        if int(info.get("max_input_channels") or 0) > 0
    ]
    if not inputs:
        return None, None
    if preferred is not None:
        for index, info in inputs:
            if index == preferred:
                return index, info
    if isinstance(default_input, int) and default_input >= 0:
        for index, info in inputs:
            if index == default_input:
                return index, info
    return inputs[0]


def open_privacy_settings(pane: str) -> None:
    """Open the privacy panel of the system settings.pane: Microphone / Accessibility / ListenEvent。"""
    subprocess.Popen(
        [
            "open",
            f"x-apple.systempreferences:com.apple.preference.security?Privacy_{pane}",
        ]
    )


def ui_thread(fn) -> None:
    """Bundle UI Updates are thrown back to the main thread.

    Python Abnormal Ruocong block ,PyObjC will convert it to ObjC Exception causes the entire
    App abort(This is what happens in crash reports). Save and keep a log here.
    """

    def wrapped():
        try:
            fn()
        except Exception:
            logging.exception("UI Callback execution failed")

    NSOperationQueue.mainQueue().addOperationWithBlock_(wrapped)


def play_sound(name: str) -> None:
    with contextlib.suppress(Exception):
        NSSound.soundNamed_(name).play()


# ---------------------------------------------------------------------------
# System output mute
# ---------------------------------------------------------------------------

class AudioSilencer:
    """The default output device is muted during recording and restored to its original state after completion.

    Use CoreAudio public API, does not rely on specific players: soda, NetEase Cloud,Chrome, video
    can be muted together. The music is just inaudible and does not pause.
    """

    _SYS = 1
    _GLOBAL = 0x676C6F62       # 'glob'
    _OUTPUT = 0x6F757470       # 'outp'
    _DEFAULT_OUT = 0x644F7574  # 'dOut'
    _MUTE = 0x6D757465         # 'mute'

    class _Addr(ctypes.Structure):
        _fields_ = [
            ("selector", ctypes.c_uint32),
            ("scope", ctypes.c_uint32),
            ("element", ctypes.c_uint32),
        ]

    def __init__(self):
        self._lock = threading.Lock()
        self._device = None
        self._was_muted = False
        self._ca = None
        try:
            ca = ctypes.CDLL(
                "/System/Library/Frameworks/CoreAudio.framework/CoreAudio"
            )
            ca.AudioObjectGetPropertyData.argtypes = [
                ctypes.c_uint32,
                ctypes.POINTER(self._Addr),
                ctypes.c_uint32,
                ctypes.c_void_p,
                ctypes.POINTER(ctypes.c_uint32),
                ctypes.c_void_p,
            ]
            ca.AudioObjectGetPropertyData.restype = ctypes.c_int32
            ca.AudioObjectSetPropertyData.argtypes = [
                ctypes.c_uint32,
                ctypes.POINTER(self._Addr),
                ctypes.c_uint32,
                ctypes.c_void_p,
                ctypes.c_uint32,
                ctypes.c_void_p,
            ]
            ca.AudioObjectSetPropertyData.restype = ctypes.c_int32
            self._ca = ca
        except Exception:
            logging.exception("Load CoreAudio Failed, mute function is not available")

    def _addr(self, selector: int, scope: int) -> AudioSilencer._Addr:
        return self._Addr(selector, scope, 0)

    def _default_device(self) -> int | None:
        value = ctypes.c_uint32(0)
        size = ctypes.c_uint32(ctypes.sizeof(value))
        addr = self._addr(self._DEFAULT_OUT, self._GLOBAL)
        status = self._ca.AudioObjectGetPropertyData(
            self._SYS, ctypes.byref(addr), 0, None, ctypes.byref(size),
            ctypes.byref(value),
        )
        return value.value if status == 0 else None

    def _get_mute(self, device: int) -> int | None:
        value = ctypes.c_uint32(0)
        size = ctypes.c_uint32(ctypes.sizeof(value))
        addr = self._addr(self._MUTE, self._OUTPUT)
        status = self._ca.AudioObjectGetPropertyData(
            device, ctypes.byref(addr), 0, None, ctypes.byref(size),
            ctypes.byref(value),
        )
        return value.value if status == 0 else None

    def _set_mute(self, device: int, muted: bool) -> bool:
        value = ctypes.c_uint32(1 if muted else 0)
        addr = self._addr(self._MUTE, self._OUTPUT)
        status = self._ca.AudioObjectSetPropertyData(
            device, ctypes.byref(addr), 0, None, ctypes.sizeof(value),
            ctypes.byref(value),
        )
        return status == 0

    def mute(self) -> bool:
        """Mute the default output device; mute does nothing."""
        if self._ca is None:
            return False
        with self._lock:
            if self._device is not None:
                return False
            device = self._default_device()
            if device is None:
                logging.warning("Unable to obtain default output device and cannot mute sound")
                return False
            previous = self._get_mute(device)
            if previous is None or not self._set_mute(device, True):
                logging.warning("The default output device does not support mute")
                return False
            self._device = device
            self._was_muted = bool(previous)
            return True

    def restore(self) -> bool:
        """Restore the device to the silent state before recording."""
        if self._ca is None:
            return False
        with self._lock:
            if self._device is None:
                return False
            self._set_mute(self._device, self._was_muted)
            self._device = None
            return True


# ---------------------------------------------------------------------------
# Floating subtitle window
# ---------------------------------------------------------------------------

class HUDWindow(NSPanel):
    """A floating window that does not steal the focus."""

    def canBecomeKeyWindow(self):
        return False

    def canBecomeMainWindow(self):
        return False


def active_screen():
    """The screen where the mouse is located; when there are multiple monitors HUD Follow the current screen."""
    screen = NSScreen.mainScreen()
    try:
        point = NSEvent.mouseLocation()
        for candidate in NSScreen.screens():
            frame = candidate.frame()
            if (
                frame.origin.x <= point.x < frame.origin.x + frame.size.width
                and frame.origin.y <= point.y < frame.origin.y + frame.size.height
            ):
                return candidate
    except Exception:
        logging.debug("Failed to obtain current screen", exc_info=True)
    return screen


class HUD:
    WIDTH = 700
    FONT_SIZE = 19
    LINE_HEIGHT = 23
    MAX_LINES = 6
    MAX_CHARS = 200
    BASE_HEIGHT = 79  # Window height for one line of text

    def __init__(self):
        self.panel = None
        self.label = None
        self.status_label = None

    def _build(self) -> None:
        width, height = self.WIDTH, self.BASE_HEIGHT
        screen = active_screen().visibleFrame()
        x = screen.origin.x + (screen.size.width - width) / 2
        y = screen.origin.y + 140

        panel = HUDWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            NSMakeRect(x, y, width, height),
            NSWindowStyleMaskBorderless | NSWindowStyleMaskNonactivatingPanel,
            NSBackingStoreBuffered,
            False,
        )
        panel.setOpaque_(False)
        panel.setBackgroundColor_(NSColor.clearColor())
        panel.setLevel_(NSFloatingWindowLevel)
        panel.setIgnoresMouseEvents_(True)
        panel.setHidesOnDeactivate_(False)
        panel.setReleasedWhenClosed_(False)
        panel.setHasShadow_(True)
        panel.setCollectionBehavior_(
            NSWindowCollectionBehaviorCanJoinAllSpaces
            | NSWindowCollectionBehaviorFullScreenAuxiliary
            | NSWindowCollectionBehaviorTransient
            | NSWindowCollectionBehaviorIgnoresCycle
        )

        content = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, width, height))
        content.setWantsLayer_(True)
        layer = content.layer()
        layer.setBackgroundColor_(
            NSColor.colorWithCalibratedWhite_alpha_(0.08, 0.84).CGColor()
        )
        layer.setCornerRadius_(16.0)
        panel.setContentView_(content)

        status = NSTextField.alloc().initWithFrame_(
            NSMakeRect(24, height - 32, width - 48, 18)
        )
        status.setBezeled_(False)
        status.setDrawsBackground_(False)
        status.setEditable_(False)
        status.setSelectable_(False)
        status.setFont_(NSFont.systemFontOfSize_(12))
        status.setTextColor_(NSColor.colorWithCalibratedWhite_alpha_(1.0, 0.62))
        status.setStringValue_("")
        content.addSubview_(status)

        label = NSTextField.alloc().initWithFrame_(
            NSMakeRect(24, 16, width - 48, height - 56)
        )
        label.setBezeled_(False)
        label.setDrawsBackground_(False)
        label.setEditable_(False)
        label.setSelectable_(False)
        label.setFont_(NSFont.systemFontOfSize_(self.FONT_SIZE))
        label.setTextColor_(NSColor.whiteColor())
        label.setAlignment_(NSTextAlignmentLeft)
        label.setLineBreakMode_(NSLineBreakByWordWrapping)
        label.setUsesSingleLineMode_(False)
        label.cell().setWraps_(True)
        label.setMaximumNumberOfLines_(self.MAX_LINES)
        label.setStringValue_("")
        content.addSubview_(label)

        self.panel, self.label, self.status_label = panel, label, status

    @staticmethod
    def _clip(text: str) -> str:
        text = (text or "").strip()
        if len(text) > HUD.MAX_CHARS:
            return "…" + text[-HUD.MAX_CHARS :]
        return text

    def _text_height(self, text: str) -> int:
        if not text:
            return self.LINE_HEIGHT
        s = NSString.stringWithString_(text)
        attrs = {NSFontAttributeName: NSFont.systemFontOfSize_(self.FONT_SIZE)}
        rect = s.boundingRectWithSize_options_attributes_(
            (self.WIDTH - 48, 10000),
            NSStringDrawingUsesLineFragmentOrigin,
            attrs,
        )
        measured = max(round(rect.size.height), self.LINE_HEIGHT)
        return min(measured, self.LINE_HEIGHT * self.MAX_LINES)

    def _layout(self, text: str) -> None:
        text = self._clip(text)
        self.label.setStringValue_(text)
        height = int(self._text_height(text)) + 56
        if int(self.panel.frame().size.height) == height:
            return
        frame = self.panel.frame()
        # Keep the bottom edge unchanged and let the window become taller upwards
        self.panel.setFrame_display_(
            NSMakeRect(frame.origin.x, frame.origin.y, self.WIDTH, height), True
        )
        self.panel.contentView().setFrame_(NSMakeRect(0, 0, self.WIDTH, height))
        self.status_label.setFrame_(
            NSMakeRect(24, height - 32, self.WIDTH - 48, 18)
        )
        self.label.setFrame_(NSMakeRect(24, 16, self.WIDTH - 48, height - 56))

    def show(self, status: str = "● Listening...", text: str = "") -> None:
        if self.panel is None:
            self._build()
        self.status_label.setStringValue_(status)
        self._layout(text)
        self.panel.orderFrontRegardless()

    def set_status(self, status: str) -> None:
        if self.panel is None:
            self.show(status)
        else:
            self.status_label.setStringValue_(status)

    def set_text(self, text: str) -> None:
        if self.panel is None:
            self.show("● Listening...", text)
        else:
            self._layout(text)

    def hide(self) -> None:
        if self.panel is not None:
            self.panel.orderOut_(None)


# ---------------------------------------------------------------------------
# Recording
# ---------------------------------------------------------------------------

class Recorder:
    def __init__(self, device=None):
        self.device = device
        self.stream = None
        self.chunks: list[np.ndarray] = []
        self.lock = threading.Lock()
        self.started_at = 0.0
        self.on_block = None  # Called every time a piece of audio is received (in the audio thread)

    def start(self) -> None:
        import sounddevice as sd

        with self.lock:
            self.chunks = []
        self.started_at = time.perf_counter()

        def callback(indata, frames, time_info, status):
            if status:
                logging.warning("Audio status:%s", status)
            block = indata[:, 0].copy()
            with self.lock:
                self.chunks.append(block)
            if self.on_block is not None:
                try:
                    self.on_block(block)
                except Exception:
                    logging.exception("Failed to process audio block")

        self.stream = self._open_stream(sd, callback)
        self.stream.start()

    def _choose_input(self, sd):
        """Query the device list again and select a currently available input device."""
        try:
            devices = sd.query_devices()
        except Exception as exc:
            logging.warning("Failed to query audio device:%s", exc)
            return None, None
        try:
            default_input = sd.default.device[0]
        except Exception:
            default_input = None
        index, info = pick_input_device(devices, default_input, self.device)
        if index is None:
            logging.warning("The system currently has no available input devices.")
            return None, None
        if self.device is not None and index != self.device:
            logging.warning("Configured input devices %s Not available, use device instead %s", self.device, index)
        return index, info

    def _open_stream(self, sd, callback):
        """Open the input stream; automatically reconnect when the device fails, and give a clear prompt when it fails to connect.

        macOS After waking up from sleep or hot-plugging the audio device, The device list for PortAudio may already
        failure, manifested as -9986（paInternalError). Just try again first and then try again
        Initialization PortAudio. If there is no input device in the system after reinitialization, it means
        The microphone is not connected. There is no point in trying again. ”Microphone not detected” is reported directly.
        """
        index, info = self._choose_input(sd)
        if index is None:
            raise MicrophoneUnavailable(NO_MIC_MESSAGE)
        logging.info(
            "Using the microphone:%s(Device %d, default sampling rate %s）",
            info.get("name", "Unknown"),
            index,
            info.get("default_samplerate", "Unknown"),
        )

        last_error = None
        for attempt in range(3):
            try:
                return sd.InputStream(
                    samplerate=SR,
                    channels=1,
                    dtype="float32",
                    blocksize=int(0.05 * SR),
                    device=index,
                    callback=callback,
                )
            except sd.PortAudioError as exc:
                last_error = exc
                logging.warning("Failed to open microphone (No. %d times):%s", attempt + 1, exc)
                if attempt == 0:
                    # First, only recheck the device without global re-initialization: the device number may have changed after hot swapping.
                    index, info = self._choose_input(sd)
                    if index is None:
                        raise MicrophoneUnavailable(NO_MIC_MESSAGE) from exc
                    logging.info("Try using the microphone again:%s(Device %d）", info.get("name"), index)
                elif attempt == 1:
                    try:
                        sd._terminate()
                        sd._initialize()
                        logging.info("Audio system reinitialized, trying again")
                    except Exception:
                        logging.exception("Failed to reinitialize audio system")
                    index, info = self._choose_input(sd)
                    if index is None:
                        raise MicrophoneUnavailable(NO_MIC_MESSAGE) from exc
                    logging.info("Try using the microphone again:%s(Device %d）", info.get("name"), index)
        raise last_error  # type: ignore[misc]

    def stop(self) -> np.ndarray:
        stream = self.stream
        self.stream = None
        if stream is not None:
            try:
                stream.stop()
                stream.close()
            except Exception as exc:
                logging.warning("Failed to close audio stream:%s", exc)
        with self.lock:
            chunks = list(self.chunks)
            self.chunks = []
        if not chunks:
            return np.empty(0, dtype=np.float32)
        return np.concatenate(chunks)

    def cancel(self) -> None:
        self.stop()


# ---------------------------------------------------------------------------
# Global hotkeys
# ---------------------------------------------------------------------------

class HotkeyTap:
    """Use CGEventTap Monitor global hot keys; also responsible for key learning."""

    def __init__(self, on_press, on_release, on_cancel, on_bind):
        self.on_press = on_press
        self.on_release = on_release
        self.on_cancel = on_cancel
        self.on_bind = on_bind
        self.keycode = 58
        self.learning = False
        self.down = False
        self.tap = None
        self._thread = None

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        threading.Thread(target=self._watch, daemon=True).start()

    def _watch(self) -> None:
        """The system enters the security code (password box/authorization pop-up window) will be disabled tap, it will not automatically recover afterwards."""
        reported = False
        while True:
            time.sleep(2.0)
            tap = self.tap
            if tap is None:
                continue
            if Quartz.CGEventTapIsEnabled(tap):
                if reported:
                    logging.info("Event listening has been restored")
                    reported = False
                continue
            if not reported:
                logging.warning("Event listening is disabled, try to enable it again")
                reported = True
            Quartz.CGEventTapEnable(tap, True)

    def begin_learning(self) -> None:
        self.down = False
        self.learning = True

    def _is_modifier(self, keycode: int) -> bool:
        return keycode in MODIFIER_KEYS

    def _pressed(self, keycode: int, flags: int) -> bool:
        mask = MODIFIER_KEYS.get(keycode, (None, 0))[1]
        if flags & mask:
            return True
        # Individual keyboard/The system will not be in flags gives the device related bit (low 16 bit),
        # At this time, return to the general modifier key position, otherwise the modifier key will never be judged to be pressed.
        generic = GENERIC_MODIFIER_MASKS.get(keycode)
        if generic and not (flags & 0xFFFF):
            return bool(flags & generic)
        return False

    def _handle(self, event_type, event) -> None:
        keycode = int(
            Quartz.CGEventGetIntegerValueField(
                event, Quartz.kCGKeyboardEventKeycode
            )
        )

        if self.learning:
            if event_type == Quartz.kCGEventFlagsChanged:
                flags = int(Quartz.CGEventGetFlags(event))
                if self._is_modifier(keycode) and self._pressed(keycode, flags):
                    self.learning = False
                    self.on_bind(keycode)
            elif event_type == Quartz.kCGEventKeyDown:
                self.learning = False
                self.on_bind(keycode)
            return

        if keycode == KEY_ESC and event_type == Quartz.kCGEventKeyDown and keycode != self.keycode:
            self.on_cancel()
            return

        if self._is_modifier(self.keycode):
            if event_type != Quartz.kCGEventFlagsChanged or keycode != self.keycode:
                return
            flags = int(Quartz.CGEventGetFlags(event))
            pressed = self._pressed(keycode, flags)
            if pressed and not self.down:
                self.down = True
                self.on_press()
            elif not pressed and self.down:
                self.down = False
                self.on_release()
            return

        # Non-modifying keys:keyDown/keyUp Just press and hold/Release
        if keycode != self.keycode:
            return
        if event_type == Quartz.kCGEventKeyDown and not self.down:
            self.down = True
            self.on_press()
        elif event_type == Quartz.kCGEventKeyUp and self.down:
            self.down = False
            self.on_release()

    def _run(self) -> None:
        mask = (
            (1 << Quartz.kCGEventFlagsChanged)
            | (1 << Quartz.kCGEventKeyDown)
            | (1 << Quartz.kCGEventKeyUp)
        )
        while True:
            tap = Quartz.CGEventTapCreate(
                Quartz.kCGSessionEventTap,
                Quartz.kCGHeadInsertEventTap,
                Quartz.kCGEventTapOptionListenOnly,
                mask,
                self._callback,
                None,
            )
            if tap is None:
                logging.error(
                    "Failed to create global hotkey monitoring: Please go to ”System Settings” → Privacy and Security” to this program"
                    "Turn on ”Accessibility” and ”Input Monitoring” permissions"
                )
                time.sleep(5)
                continue
            self.tap = tap
            source = Quartz.CFMachPortCreateRunLoopSource(None, tap, 0)
            Quartz.CFRunLoopAddSource(
                Quartz.CFRunLoopGetCurrent(), source, Quartz.kCFRunLoopCommonModes
            )
            Quartz.CGEventTapEnable(tap, True)
            logging.info("Global hotkey listening is enabled (keycode=%s）", self.keycode)
            Quartz.CFRunLoopRun()

    def _callback(self, proxy, event_type, event, refcon):
        if event_type in (
            Quartz.kCGEventTapDisabledByTimeout,
            Quartz.kCGEventTapDisabledByUserInput,
        ):
            logging.warning("Event listening is suspended by the system (type=%s), re-enable", event_type)
            if self.tap is not None:
                Quartz.CGEventTapEnable(self.tap, True)
            return event
        try:
            self._handle(event_type, event)
        except Exception:
            logging.exception("Failed to handle keyboard events")
        return event


# ---------------------------------------------------------------------------
# Clipboard / Simulate keys
# ---------------------------------------------------------------------------

def snapshot_pasteboard(pb):
    saved = []
    items = pb.pasteboardItems()
    if not items:
        return saved
    for item in items:
        data = {}
        for t in item.types():
            d = item.dataForType_(t)
            if d is not None:
                data[str(t)] = d
        if data:
            saved.append(data)
    return saved


def restore_pasteboard(pb, saved) -> None:
    pb.clearContents()
    if not saved:
        return
    items = []
    for data in saved:
        item = NSPasteboardItem.alloc().init()
        ok = False
        for t, d in data.items():
            if item.setData_forType_(d, t):
                ok = True
        if ok:
            items.append(item)
    if items:
        pb.writeObjects_(items)


def post_key(keycode: int, command: bool = False) -> None:
    source = Quartz.CGEventSourceCreate(Quartz.kCGEventSourceStateHIDSystemState)
    for down in (True, False):
        ev = Quartz.CGEventCreateKeyboardEvent(source, keycode, down)
        if command:
            Quartz.CGEventSetFlags(ev, Quartz.kCGEventFlagMaskCommand)
        Quartz.CGEventPost(Quartz.kCGHIDEventTap, ev)
        time.sleep(0.01)


def paste_text(text: str, restore: bool, auto_enter: bool) -> bool:
    trusted = AXIsProcessTrusted()
    if not trusted:
        # Still trying to send Cmd+V: In some cases permissions are inherited by the parent process.
        # But the clipboard content is retained to facilitate manual pasting by the user.
        logging.warning("Accessibility permission is not authorized, trying to send Cmd+V and retain the clipboard contents")

    pb = NSPasteboard.generalPasteboard()
    saved = snapshot_pasteboard(pb) if (restore and trusted) else []

    pb.clearContents()
    pb.setString_forType_(text, NSPasteboardTypeString)
    expected_change = pb.changeCount()
    time.sleep(0.02)
    post_key(KEY_V, command=True)
    if auto_enter:
        time.sleep(0.12)
        post_key(KEY_RETURN)
    if restore and trusted:
        time.sleep(0.45)
        if pb.changeCount() == expected_change:
            restore_pasteboard(pb, saved)
        else:
            # This 0.45 Seconds when the user has copied new content themselves, do not overwrite it.
            logging.info("Clipboard has been modified by another program, retain new content")
    return trusted


# ---------------------------------------------------------------------------
# First run / Setup Wizard
# ---------------------------------------------------------------------------

class SetupWindow(NSObject):
    """A minimalist setting window: model download + Three permission statuses."""

    def initWithApp_(self, app):
        self = objc.super(SetupWindow, self).init()
        if self is None:
            return None
        self.app = app
        self.window = None
        self.fields = {}
        self.downloading = False
        self.model_path = resolve_model_path(
            app.cfg.get("model", DEFAULT_CONFIG["model"])
        )
        return self

    @objc.python_method
    def _label(self, text, frame, size=13, bold=False, secondary=False, wrap=False):
        label = NSTextField.alloc().initWithFrame_(frame)
        label.setBezeled_(False)
        label.setDrawsBackground_(False)
        label.setEditable_(False)
        label.setSelectable_(False)
        label.setFont_(
            NSFont.boldSystemFontOfSize_(size)
            if bold
            else NSFont.systemFontOfSize_(size)
        )
        label.setTextColor_(
            NSColor.secondaryLabelColor() if secondary else NSColor.labelColor()
        )
        if wrap:
            label.setLineBreakMode_(NSLineBreakByWordWrapping)
            label.setUsesSingleLineMode_(False)
            label.cell().setWraps_(True)
        label.setStringValue_(text)
        return label

    @objc.python_method
    def _button(self, title, frame, action, enabled=True):
        button = NSButton.alloc().initWithFrame_(frame)
        button.setTitle_(title)
        button.setBezelStyle_(NSBezelStyleRounded)
        button.setTarget_(self)
        button.setAction_(action)
        button.setEnabled_(enabled)
        return button

    @objc.python_method
    def _build(self):
        rect = NSMakeRect(0, 0, 560, 480)
        panel = NSPanel.alloc().initWithContentRect_styleMask_backing_defer_(
            rect,
            NSWindowStyleMaskTitled | NSWindowStyleMaskClosable,
            NSBackingStoreBuffered,
            False,
        )
        panel.setTitle_("Dictate Settings and Permissions")
        panel.setReleasedWhenClosed_(False)
        panel.center()

        content = NSView.alloc().initWithFrame_(rect)
        panel.setContentView_(content)

        content.addSubview_(
            self._label("Dictate Settings", NSMakeRect(28, 424, 504, 30), 22, bold=True)
        )
        content.addSubview_(
            self._label(
                "Hold the dictation key to speak, then release to paste. "
                "Download the model and grant all three permissions before clicking Finish.",
                NSMakeRect(28, 376, 504, 40),
                13,
                secondary=True,
                wrap=True,
            )
        )

        content.addSubview_(
            self._label("1. Speech model", NSMakeRect(28, 340, 300, 18), 13, bold=True)
        )
        model_status = self._label(
            "Checking...", NSMakeRect(28, 312, 370, 18), 13, secondary=True
        )
        content.addSubview_(model_status)
        model_button = self._button(
            "Download model", NSMakeRect(408, 306, 120, 28), "downloadModel:"
        )
        content.addSubview_(model_button)

        progress = NSProgressIndicator.alloc().initWithFrame_(
            NSMakeRect(28, 290, 500, 8)
        )
        progress.setStyle_(NSProgressIndicatorStyleBar)
        progress.setIndeterminate_(False)
        progress.setMinValue_(0)
        progress.setMaxValue_(100)
        progress.setDoubleValue_(0)
        progress.setHidden_(True)
        content.addSubview_(progress)

        content.addSubview_(
            self._label("2. System permissions", NSMakeRect(28, 254, 300, 18), 13, bold=True)
        )

        rows = [
            ("Microphone", "mic_status", "Request permission", "openMicrophone:", 220),
            ("Accessibility", "acc_status", "Open settings", "openAccessibility:", 186),
            ("Input monitoring", "mon_status", "Open settings", "openInputMonitoring:", 152),
        ]
        for title, key, button_title, action, y in rows:
            content.addSubview_(
                self._label(title, NSMakeRect(28, y + 3, 120, 18), 13)
            )
            status = self._label(
                "Checking...", NSMakeRect(150, y + 3, 230, 18), 13, secondary=True
            )
            content.addSubview_(status)
            self.fields[key] = status
            content.addSubview_(
                self._button(button_title, NSMakeRect(390, y, 140, 28), action)
            )

        content.addSubview_(
            self._label(
                "Restart Dictate after granting permissions if prompted. Enable both Accessibility and Input Monitoring."
                "Independent lists, both must be opened.",
                NSMakeRect(28, 104, 504, 34),
                11,
                secondary=True,
                wrap=True,
            )
        )

        content.addSubview_(
            self._button("Later", NSMakeRect(28, 40, 80, 30), "later:")
        )
        content.addSubview_(
            self._button("Recheck", NSMakeRect(120, 40, 100, 30), "recheck:")
        )
        content.addSubview_(
            self._button("Restart App", NSMakeRect(300, 40, 100, 30), "restart:")
        )
        finish = self._button("Complete", NSMakeRect(420, 40, 110, 30), "finish:")
        finish.setEnabled_(False)
        content.addSubview_(finish)

        self.window = panel
        self.fields.update(
            {
                "model_status": model_status,
                "model_button": model_button,
                "progress": progress,
                "finish_button": finish,
            }
        )

    @objc.python_method
    def show(self):
        if self.window is None:
            self._build()
        self.refresh()
        NSApplication.sharedApplication().activateIgnoringOtherApps_(True)
        self.window.makeKeyAndOrderFront_(None)

    @objc.python_method
    def refresh(self):
        model_ok = model_ready(self.model_path)
        mic = microphone_status()
        acc = "Authorized" if AXIsProcessTrusted() else "Not authorized"
        mon = input_monitoring_status()

        self.fields["model_status"].setStringValue_(
            "Ready" if model_ok else "Not downloaded (approx. 1.8GB）"
        )
        self.fields["model_button"].setEnabled_(
            not model_ok and not self.downloading
        )
        self.fields["mic_status"].setStringValue_(mic)
        self.fields["acc_status"].setStringValue_(acc)
        self.fields["mon_status"].setStringValue_(mon)

        all_ok = (
            model_ok
            and mic in ("Authorized", "Unknown")
            and acc == "Authorized"
            and mon == "Authorized"
        )
        self.fields["finish_button"].setEnabled_(all_ok)

    @objc.python_method
    def _schedule_refresh(self):
        timer = threading.Timer(1.0, lambda: ui_thread(self.refresh))
        timer.daemon = True
        timer.start()

    # -- Model ---------------------------------------------------------------
    def downloadModel_(self, _sender):
        if self.downloading:
            return
        if not self.app.confirm_model_download():
            return
        self.downloading = True
        self.fields["model_button"].setEnabled_(False)
        self.fields["model_button"].setTitle_("Downloading...")
        self.fields["progress"].setHidden_(False)
        self.fields["progress"].setDoubleValue_(0)
        self.fields["model_status"].setStringValue_("Ready to download...")
        threading.Thread(target=self._download_worker, daemon=True).start()

    @objc.python_method
    def _download_worker(self):
        last_update = [0.0]

        def on_progress(done, total, filename):
            now = time.perf_counter()
            if now - last_update[0] < 0.2 and done < total:
                return
            last_update[0] = now
            percent = (done / total * 100.0) if total else 0.0
            done_mb = done / (1024 * 1024)
            total_mb = total / (1024 * 1024)

            def update():
                self.fields["progress"].setDoubleValue_(percent)
                self.fields["model_status"].setStringValue_(
                    f"Downloading {done_mb:.0f} / {total_mb:.0f} MB  {filename}"
                )

            ui_thread(update)

        try:
            download_model(self.model_path, on_progress)
        except Exception as exc:
            logging.exception("Model download failed")
            # The exception variable is in except will be deleted after completion, first bound to ordinary local variables and then handed over to the callback.
            error = str(exc)
            ui_thread(lambda: self._download_done(error))
        else:
            ui_thread(lambda: self._download_done(None))

    @objc.python_method
    def _download_done(self, error):
        self.downloading = False
        self.fields["model_button"].setTitle_("Download model")
        self.fields["progress"].setHidden_(True)
        if error is not None:
            self.fields["model_status"].setStringValue_(f"Download failed:{error}")
            self.fields["model_button"].setEnabled_(True)
            return
        self.refresh()
        self.app.reload_model()

    # -- Permissions ---------------------------------------------------------------
    def openMicrophone_(self, _sender):
        if microphone_status() in ("Rejected", "Restricted"):
            open_privacy_settings("Microphone")
        else:
            request_microphone()
        self._schedule_refresh()

    def openAccessibility_(self, _sender):
        open_privacy_settings("Accessibility")
        self._schedule_refresh()

    def openInputMonitoring_(self, _sender):
        open_privacy_settings("ListenEvent")
        self._schedule_refresh()

    def recheck_(self, _sender):
        self.refresh()
        self._schedule_refresh()

    def restart_(self, _sender):
        self.app.restart()

    def later_(self, _sender):
        self.window.close()

    def finish_(self, _sender):
        self.refresh()
        if not self.fields["finish_button"].isEnabled():
            rumps.alert("There are still projects to be completed", "Please complete the model download and three permission authorizations first.")
            return
        self.app.cfg["first_run_completed"] = True
        save_config(self.app.cfg)
        self.window.close()
        self.app.reload_model()
        if rumps.alert(
            "Setup completed",
            "Restart now Dictate Let permissions take effect?",
            ok="Restart",
            cancel="Later",
        ):
            self.app.restart()


# ---------------------------------------------------------------------------
# Menu bar App
# ---------------------------------------------------------------------------

class DictateApp(rumps.App):
    def __init__(self, cfg: dict):
        super().__init__("Dictate", title="⏬", quit_button=None)
        self.cfg = cfg
        self.session = None
        self.context = ""
        self.language = config_language(cfg)
        self.state = "loading"  # loading / idle / recording / processing / error
        self.recorder = Recorder(device=cfg.get("device"))
        self.recorder.on_block = self._on_audio_block
        self.transcribe_lock = threading.Lock()
        self.record_timer = None
        self.silencer = AudioSilencer()
        self.mute_timer = None
        self.silence_gen = 0
        atexit.register(self.silencer.restore)

        self.hud = HUD()
        self.hud_gen = 0
        self.hud_hide_timer = None
        self.stream_queue = None
        self.stream_stop = None
        self.stream_thread = None
        self.stream_failed = False
        self._last_level = 0.0
        self.model_path_str = ""
        self.setup_window = None

        self.status_item = rumps.MenuItem("Model loading...")
        self.hotkey_item = rumps.MenuItem(
            f"Hotkey:{key_name(cfg['hotkey_keycode'])}"
        )
        self.auto_enter_item = rumps.MenuItem(
            "Press Enter After Pasting", callback=self.toggle_auto_enter
        )
        self.auto_enter_item.state = 1 if cfg.get("auto_enter") else 0
        self.restore_item = rumps.MenuItem(
            "Restore clipboard after pasting", callback=self.toggle_restore
        )
        self.restore_item.state = 1 if cfg.get("restore_clipboard") else 0
        self.mute_item = rumps.MenuItem(
            "Mute other sounds during dictation", callback=self.toggle_mute
        )
        self.mute_item.state = 1 if cfg.get("mute_audio", True) else 0

        self.menu = [
            self.status_item,
            None,
            self.hotkey_item,
            rumps.MenuItem("Rebind Hotkey…", callback=self.begin_rebind),
            None,
            self.auto_enter_item,
            self.restore_item,
            self.mute_item,
            None,
            rumps.MenuItem("Setup Wizard…", callback=self.open_setup),
            rumps.MenuItem("Check Permissions…", callback=self.check_permissions),
            rumps.MenuItem("Reconnect microphone", callback=self.reconnect_microphone),
            rumps.MenuItem("Edit Hotwords…", callback=self.edit_hotwords),
            rumps.MenuItem("Test floating window", callback=self.test_hud),
            rumps.MenuItem("Open log", callback=self.open_log),
            rumps.MenuItem(f"About Dictate {VERSION}", callback=self.about),
            rumps.MenuItem("Exit", callback=self.quit),
        ]

        self.tap = HotkeyTap(
            on_press=self.on_hotkey_press,
            on_release=self.on_hotkey_release,
            on_cancel=self.on_cancel,
            on_bind=self.on_bind,
        )
        self.tap.keycode = int(cfg["hotkey_keycode"])

    # -- Start ---------------------------------------------------------------
    def start(self) -> None:
        threading.Thread(target=self.load_model, daemon=True).start()
        self.tap.start()
        trusted = AXIsProcessTrusted()
        monitoring = input_monitoring_status()
        mic = microphone_status()
        logging.info(
            "Permission Status: Microphone=%s, accessibility=%s, input monitoring=%s",
            mic,
            "Authorized" if trusted else "Not authorized",
            monitoring,
        )
        permissions_ok = (
            mic in ("Authorized", "Unknown") and trusted and monitoring == "Authorized"
        )
        if monitoring != "Authorized":
            request_input_monitoring()
        if not trusted:
            AXIsProcessTrustedWithOptions({kAXTrustedCheckOptionPrompt: True})
            logging.warning("Accessibility permission has not been obtained, and the system authorization prompt has popped up.")
        if not self.cfg.get("first_run_completed", False) or not model_ready(
            resolve_model_path(self.cfg.get("model", DEFAULT_CONFIG["model"]))
        ) or not permissions_ok:
            if not permissions_ok:
                logging.warning("System permissions are incomplete, open the setup wizard")
            ui_thread(self.open_setup)

    def open_setup(self, _sender=None) -> None:
        if self.setup_window is None:
            self.setup_window = SetupWindow.alloc().initWithApp_(self)
        self.setup_window.show()

    def confirm_model_download(self) -> bool:
        model_path = resolve_model_path(
            self.cfg.get("model", DEFAULT_CONFIG["model"])
        )
        return bool(
            rumps.alert(
                "Download speech model",
                "First time use requires downloading approximately 1.8GB of Qwen3-ASR model.\n\n"
                f"Save location:{model_path}\n\n Continue downloading?",
                ok="Download",
                cancel="Cancel",
            )
        )

    def reload_model(self) -> None:
        if self.session is None:
            threading.Thread(target=self.load_model, daemon=True).start()

    def restart(self) -> None:
        self._unsilence()
        logging.info("Restart Dictate")
        os.execv(sys.executable, [sys.executable, *sys.argv])

    def load_model(self) -> None:
        from mlx_qwen3_asr import Session

        model = self.cfg.get("model", DEFAULT_CONFIG["model"])
        model_path = resolve_model_path(model)
        started = time.perf_counter()
        logging.info("Load model:%s", model_path)
        if not model_ready(model_path):
            logging.warning("Model not ready:%s", model_path)
            self._set_state("error", "Missing voice model, please open the setup wizard in the menu")
            return
        try:
            self.model_path_str = str(model_path)
            self.session = Session(str(model_path))
            self.context = load_context()
            elapsed = time.perf_counter() - started
            logging.info("Model loading completed, time consuming %.2fs", elapsed)
            self._set_state("idle", f"Ready (model loaded {elapsed:.1f}s）")
        except Exception as exc:
            logging.exception("Model loading failed")
            self._set_state("error", f"Model loading failed:{exc}")

    # -- Status ---------------------------------------------------------------
    def _set_state(self, state: str, status: str | None = None) -> None:
        self.state = state
        # SF Symbols: Monochrome, follow menu bar light and dark, than emoji clean
        symbols = {
            "loading": ("hourglass", "⏬"),
            "idle": ("mic", "🎙"),
            "recording": ("record.circle.fill", "🔴"),
            "processing": ("waveform", "⏳"),
            "error": ("exclamationmark.triangle", "⚠️"),
        }
        symbol, fallback = symbols.get(state, ("mic", "🎙"))

        def update():
            self._set_menubar_icon(symbol, fallback)
            if status is not None:
                self.status_item.title = status

        ui_thread(update)

    def _set_menubar_icon(self, symbol: str, fallback: str) -> None:
        """Use SF Symbol as a menu bar icon; returns to the original text if it cannot be retrieved."""
        try:
            image = NSImage.imageWithSystemSymbolName_accessibilityDescription_(
                symbol, "Dictate"
            )
            item = getattr(getattr(self, "_nsapp", None), "nsstatusitem", None)
            if image is None or item is None:
                self.title = fallback
                return
            image.setTemplate_(True)
            image.setSize_((17.0, 17.0))
            item.setImage_(image)
            self.title = ""  # Clear the text and leave only the icon (there are already image, will not fall back to name)
        except Exception:
            logging.exception("Failed to set menu bar icon Return to ready after")
            self.title = fallback

    def _error(self, message: str) -> None:
        logging.error(message)
        self._set_state("error", message)
        play_sound("Basso")
        # 2 seconds to prevent the menu bar from staying in the error state.
        threading.Timer(2.0, lambda: self._set_state("idle", "Ready")).start()

    # -- Floating subtitles -----------------------------------------------------------
    def _hud_show(self, status: str = "● Listening...") -> None:
        self.hud_gen += 1
        if self.hud_hide_timer is not None:
            self.hud_hide_timer.cancel()
            self.hud_hide_timer = None
        ui_thread(lambda: self.hud.show(status))

    def _hud_hide_later(self, delay: float, gen: int) -> None:
        def run():
            if self.hud_gen == gen:
                ui_thread(self.hud.hide)

        self.hud_hide_timer = threading.Timer(delay, run)
        self.hud_hide_timer.daemon = True
        self.hud_hide_timer.start()

    # -- Live subtitles -----------------------------------------------------------
    def _on_audio_block(self, block: np.ndarray) -> None:
        q = self.stream_queue
        if q is not None:
            q.put(block)
        if self.stream_failed:
            return
        now = time.perf_counter()
        if now - self._last_level >= 0.12:
            self._last_level = now
            rms = float(np.sqrt(np.mean(block**2) + 1e-12))
            level = "▁▂▃▄▅▆▇█"[min(7, int(rms * 120))]
            ui_thread(lambda bar=level: self.hud.set_status(f"● Listening {bar}"))

    def _start_stream(self) -> None:
        self.stream_failed = False
        self.stream_queue = queue.Queue()
        self.stream_stop = threading.Event()
        self.stream_thread = threading.Thread(
            target=self._stream_worker,
            args=(self.stream_queue, self.stream_stop),
            daemon=True,
        )
        self.stream_thread.start()

    def _stop_stream(self) -> None:
        if self.stream_stop is not None:
            self.stream_stop.set()
        if self.stream_thread is not None:
            self.stream_thread.join(timeout=1.5)
        self.stream_queue = None
        self.stream_stop = None
        self.stream_thread = None

    def _stream_worker(self, q: queue.Queue, stop: threading.Event) -> None:
        from mlx_qwen3_asr import streaming as st

        chunk_len = int(0.6 * SR)
        try:
            state = st.init_streaming(
                model=self.model_path_str,
                context=self.context,
                language=self.language,
                chunk_size_sec=0.6,
                endpointing_mode="energy",
            )
        except Exception:
            logging.exception("Live subtitle initialization failed")
            self.stream_failed = True
            ui_thread(lambda: self.hud.set_status("● Listening (live subtitles not available)"))
            return
        if stop.is_set():
            return

        pending = np.empty(0, dtype=np.float32)
        while not stop.is_set():
            try:
                block = q.get(timeout=0.1)
            except queue.Empty:
                continue
            pending = np.concatenate([pending, block])
            while len(pending) >= chunk_len and not stop.is_set():
                try:
                    state = st.feed_audio(pending[:chunk_len], state)
                except Exception:
                    logging.exception("Real-time subtitle decoding failed")
                    self.stream_failed = True
                    ui_thread(
                        lambda: self.hud.set_status("● Listening (live subtitles not available)")
                    )
                    return
                pending = pending[chunk_len:]
                text = to_simplified(
                    strip_context_echo(state.text, self.context)
                )
                ui_thread(lambda t=text: self.hud.set_text(t))

    # -- System mute -----------------------------------------------------------
    def _silence_later(self) -> None:
        """Silent output when recording starts; etc. Tink Mute the sound after playing to avoid cutting off the prompt sound."""
        if not self.cfg.get("mute_audio", True):
            return
        self.silence_gen += 1
        gen = self.silence_gen
        self.mute_timer = threading.Timer(0.6, lambda: self._silence_now(gen))
        self.mute_timer.daemon = True
        self.mute_timer.start()

    def _silence_now(self, gen: int) -> None:
        if gen != self.silence_gen:
            return  # The recording has ended, please do not mute the sound again.
        self.mute_timer = None
        if self.silencer.mute():
            logging.info("System output muted")

    def _unsilence(self) -> None:
        self.silence_gen += 1
        if self.mute_timer is not None:
            self.mute_timer.cancel()
            self.mute_timer = None
        if self.silencer.restore():
            logging.info("System output has been restored")

    # -- Hotkey ---------------------------------------------------------------
    def on_hotkey_press(self) -> None:
        if self.state == "recording":
            return
        if self.state == "processing":
            play_sound("Basso")
            return
        if self.session is None:
            play_sound("Basso")
            if self.state == "error":
                self._set_state("error", "The model is not ready, please open the setup wizard from the menu")
            else:
                self._set_state("loading", "The model is still loading, please wait...")
            return
        # Hot words may have been edited between recordings and must be read again each time.
        self.context = load_context()
        self._hud_show("● Listening...")
        self._start_stream()
        try:
            self.recorder.start()
        except MicrophoneUnavailable as exc:
            logging.warning("Unable to start recording:%s", exc)
            self._stop_stream()
            ui_thread(self.hud.hide)
            self._error(str(exc))
            return
        except Exception as exc:
            logging.exception("Failed to start recording")
            self._stop_stream()
            ui_thread(self.hud.hide)
            self._error(f"Recording failed:{exc}")
            return
        play_sound("Tink")
        self._silence_later()
        self._set_state("recording", "Recording...Release to end")
        max_sec = float(self.cfg.get("max_record_seconds", 60))
        self.record_timer = threading.Timer(max_sec, self.on_hotkey_release)
        self.record_timer.daemon = True
        self.record_timer.start()

    def on_hotkey_release(self) -> None:
        if self.state != "recording":
            return
        self._unsilence()
        if self.record_timer is not None:
            self.record_timer.cancel()
            self.record_timer = None
        try:
            pcm = self.recorder.stop()
        except Exception as exc:
            logging.exception("Failed to stop recording")
            self._stop_stream()
            ui_thread(self.hud.hide)
            self._error(f"Failed to stop recording:{exc}")
            return
        self._stop_stream()
        duration = len(pcm) / SR
        logging.info("Recording ends, duration %.2fs", duration)
        if duration < 0.3:
            ui_thread(self.hud.hide)
            self._set_state("idle", "The recording is too short and has been ignored.")
            return
        play_sound("Pop")
        ui_thread(lambda: self.hud.set_status("⏳ Recognizing..."))
        self._set_state("processing", f"Recognizing ({duration:.1f}s）…")
        threading.Thread(target=self._transcribe, args=(pcm,), daemon=True).start()

    def on_cancel(self) -> None:
        if self.state != "recording":
            return
        self._unsilence()
        if self.record_timer is not None:
            self.record_timer.cancel()
            self.record_timer = None
        self.recorder.cancel()
        self._stop_stream()
        ui_thread(self.hud.hide)
        play_sound("Basso")
        self._set_state("idle", "Canceled")
        logging.info("This recording has been canceled")

    def begin_rebind(self, _sender) -> None:
        self.tap.begin_learning()
        self._set_state("idle", "Please click the key you want to use as a hotkey...")

    def on_bind(self, keycode: int) -> None:
        name = key_name(keycode)
        self.cfg["hotkey_keycode"] = int(keycode)
        self.cfg["hotkey_name"] = name
        save_config(self.cfg)
        self.tap.keycode = int(keycode)
        logging.info("Hotkey changed to %s（keycode=%s）", name, keycode)
        ui_thread(lambda: setattr(self.hotkey_item, "title", f"Hotkey:{name}"))
        self._set_state("idle", f"The hotkey has been changed to ”{name}」")

    # -- Recognition and screen display ---------------------------------------------------------
    def _transcribe(self, pcm: np.ndarray) -> None:
        started = time.perf_counter()
        with self.transcribe_lock:
            try:
                result = self.session.transcribe(
                    pcm,
                    context=self.context,
                    language=self.language,
                    verbose=False,
                )
                text = to_simplified(
                    strip_context_echo(
                        getattr(result, "text", "") or "", self.context
                    )
                )
            except Exception as exc:
                logging.exception("Recognition failed")
                message = f"Recognition failed:{exc}"
                ui_thread(self.hud.hide)
                ui_thread(lambda: self._error(message))
                return
        elapsed = time.perf_counter() - started
        gen = self.hud_gen
        if not text:
            logging.info("The recognition result is empty and time-consuming %.2fs", elapsed)
            ui_thread(lambda: self.hud.set_status("No content recognized"))
            self._hud_hide_later(0.8, gen)
            self._set_state("idle", "No content recognized")
            return
        if self.cfg.get("log_transcriptions", False):
            logging.info("Recognition completed %.2fs：%s", elapsed, text)
        else:
            logging.info("Recognition completed %.2fs，%d words", elapsed, len(text))

        ui_thread(lambda: self.hud.set_text(text))
        ui_thread(lambda: self.hud.set_status("✓ entered"))
        ok = paste_text(
            text,
            restore=bool(self.cfg.get("restore_clipboard", True)),
            auto_enter=bool(self.cfg.get("auto_enter", False)),
        )
        if ok:
            self._set_state("idle", f"Entered:{text[:30]}")
        else:
            ui_thread(
                lambda: self.hud.set_status("has been entered (if it does not appear, press Cmd+V）")
            )
            self._set_state("idle", "has been entered; if it does not appear, please press Cmd+V(Accessibility function not authorized)")
        self._hud_hide_later(1.0, gen)

    # -- Menu callback -----------------------------------------------------------
    def toggle_auto_enter(self, sender) -> None:
        self.cfg["auto_enter"] = not bool(self.cfg.get("auto_enter"))
        sender.state = 1 if self.cfg["auto_enter"] else 0
        save_config(self.cfg)

    def toggle_restore(self, sender) -> None:
        self.cfg["restore_clipboard"] = not bool(self.cfg.get("restore_clipboard", True))
        sender.state = 1 if self.cfg["restore_clipboard"] else 0
        save_config(self.cfg)

    def toggle_mute(self, sender) -> None:
        self.cfg["mute_audio"] = not bool(self.cfg.get("mute_audio", True))
        sender.state = 1 if self.cfg["mute_audio"] else 0
        save_config(self.cfg)
        if not self.cfg["mute_audio"]:
            self._unsilence()

    def test_hud(self, _sender) -> None:
        self.hud_gen += 1
        gen = self.hud_gen

        def show():
            self.hud.show(
                "● Listening ▃▅▂",
                "This is a floating subtitle test:Claude Code Help me change this interface to streaming output,"
                "Then run the test to see if there are any errors. If the text continues to increase, this floating window will automatically"
                "Grows upwards and displays up to six lines. Any longer and only the latest content will be retained.",
            )

        ui_thread(show)
        self._hud_hide_later(3.0, gen)

    def check_permissions(self, _sender) -> None:
        trusted = AXIsProcessTrusted()
        monitoring = input_monitoring_status()
        mic = microphone_status()
        detail = (
            f"Microphone:{mic}\n"
            f"Auxiliary functions:{'Authorized' if trusted else 'Not authorized'}\n"
            f"Input monitoring:{monitoring}\n\n"
        )
        if not trusted or monitoring != "Authorized" or mic not in ("Authorized", "Unknown"):
            detail += (
                "Please go to System Settings → Privacy and security, respectively, in ”Microphone”, ”Accessibility” and"
                "Check ”Input Monitoring” Dictate(when running from source it may be Python），"
                "Then restart the program.\n\n"
                "Note that these are three different lists, and all three must be opened."
            )
        rumps.alert("Dictate Permissions", detail)

    def reconnect_microphone(self, _sender) -> None:
        """Reinitialize the audio system and enumerate input devices; used for exceptions after wake-up or hot-plugging."""
        if self.state == "recording":
            rumps.alert("Recording", "Please release the dictation key before reconnecting the microphone.")
            return

        def run():
            try:
                import sounddevice as sd

                sd._terminate()
                sd._initialize()
                devices = sd.query_devices()
                try:
                    default_input = sd.default.device[0]
                except Exception:
                    default_input = None
                index, info = pick_input_device(
                    devices, default_input, self.cfg.get("device")
                )
            except Exception as exc:
                logging.exception("Failed to reconnect microphone")
                message = f"Failed to reconnect microphone:{exc}"
                ui_thread(lambda: self._set_state("error", message))
                return
            if index is None:
                ui_thread(lambda: self._error(NO_MIC_MESSAGE))
                return
            name = info.get("name", f"Equipment {index}")
            logging.info("Microphone reconnected successfully:%s(Device %d）", name, index)
            ui_thread(lambda: self._set_state("idle", f"Microphone connected:{name}"))

        threading.Thread(target=run, daemon=True).start()

    def edit_hotwords(self, _sender) -> None:
        if not HOTWORDS_FILE.exists():
            HOTWORDS_FILE.write_text(DEFAULT_HOTWORDS, encoding="utf-8")
        subprocess.Popen(["open", "-t", str(HOTWORDS_FILE)])
        rumps.alert(
            "Edit hot words",
            "After the modification is saved, the next recording will automatically take effect without restarting.",
        )

    def about(self, _sender) -> None:
        rumps.alert(
            f"Dictate {VERSION}",
            "Press and hold the dictation key to speak, release to auto-paste. Hotkeys can be re-bound in the menu bar.\n\n"
            "Recognition is completely offline:Qwen3-ASR + MLX, the recording will not leave this station Mac。\n\n"
            f"Configuration:{CONFIG_FILE}\n"
            f"Log:{LOG_FILE}\n"
            f"Model:{resolve_model_path(self.cfg.get('model', DEFAULT_CONFIG['model']))}",
        )

    def open_log(self, _sender) -> None:
        subprocess.Popen(["open", "-e", str(LOG_FILE)])

    def quit(self, _sender) -> None:
        self._unsilence()
        rumps.quit_application()


# ---------------------------------------------------------------------------
# Entrance
# ---------------------------------------------------------------------------

def main() -> None:
    if os_import_error is not None:
        sys.exit(f"missing macOS Dependency:{os_import_error}")

    ensure_app_dirs()
    setup_logging()
    migrate_legacy_files()
    cfg = load_config()

    logging.info(
        "Start Dictate %s(Configuration %s, log %s）",
        VERSION,
        CONFIG_FILE,
        LOG_FILE,
    )
    logging.info("Hotkey %s", key_name(int(cfg["hotkey_keycode"])))
    app = DictateApp(cfg)
    app.start()
    # Start shell exec is Python.app, will be treated as normal by default GUI Program,
    # resulting in Dock appears in Python icons and menu bar "Python" name.
    NSApplication.sharedApplication().setActivationPolicy_(
        NSApplicationActivationPolicyAccessory
    )
    app.run()


if __name__ == "__main__":
    main()
