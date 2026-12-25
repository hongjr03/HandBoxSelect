# Hand Box Select

[English](README.md) | [中文说明](README_ZH.md)

Desktop-style **marquee box selection** for hand cards in **Balatro**.  
Lightweight, standalone **Lovely** mod (zero Steamodded dependency), with optional **Steamodded 1.0+** in-game config menu support.

![Hand Box Select Demo](assets/demo.gif)

---

## Why Box Select Instead of Swipe?

Most card multi-select mods use *swipe/hover-trigger* selection — once your cursor sweeps over a card, pulling back won't undo it. **Hand Box Select** treats selection as a live rectangular region:

- **Pull back to undo immediately**: Overshot a card? Shrink the box and it drops right back down in real time.
- **Clear visual feedback**: Semi-transparent rounded marquee box, color-coded mode (**Blue** = Add, **Red** = Deselect, **Gold** = Replace / Limit), and a compact `selected/limit` counter pill.
- **Cancel mid-drag**: Press `Esc` or click Right-Click while left-dragging to cancel and restore your previous selection.
- **Overlap & anti-jitter aware**: Only visually exposed card strips trigger hits, and vertical bounds include both resting and lifted positions so lifting a card never oscillates.
- **Vanilla-safe**: Protects **Cerulean Bell** (`forced_selection`) cards, preserves quick Right-Click clear-all, and automatically disables itself in shop/pause/overlay/scoring states.

---

## Controls

| Action | Behavior |
| :--- | :--- |
| **Left-Drag on empty space** | Draw a marquee box to select hand cards |
| **Right-Drag anywhere** | Box-select even when starting directly on top of a hand card |
| **Quick Right-Click** | Keeps vanilla behavior: deselect all hand cards |
| **Shift + Left-Drag** | Box-select starting directly on hand cards without reordering (short click still toggles a single card) |
| **Smart Toggle (default)** | If every card inside the box was already selected, mode automatically switches to **Deselect (Red)**; otherwise **Add (Blue)** |
| **Ctrl + Drag** | **Replace (Gold)**: select only the boxed cards (keeps forced-selection cards) |
| **Alt + Drag** | Force **Deselect (Red)** mode |
| **Esc / Right-Click while left-dragging** | Cancel the drag and restore the pre-drag selection |

### Extra Polish
- **Live preview** of lifted cards and poker hand score type while dragging.
- **Direction-aware order**: dragging Left → Right adds cards left-to-right; Right → Left adds right-to-left.
- **Tooltip suppression**: hides noisy card hover popups while actively dragging.
- **Slide SFX**: subtle, frame-throttled audio feedback matching Balatro's feel.
- **Supported states**: `SELECTING_HAND`, `TAROT_PACK`, `SPECTRAL_PACK`, and `SMODS_BOOSTER_OPENED`.

---

## Compatibility Note (Handy)

If you also use **[Handy (HandyBalatro)](https://github.com/SleepyG11/HandyBalatro)**, disable Handy's **`Hand selection`** module inside `Mods → Handy` so both mods do not compete for mouse-drag input. Short right-click to clear all will continue to work seamlessly.

---

## Installation

1. **Install [Lovely Injector](https://github.com/ethangreen-dev/lovely-injector/releases)** (one-time setup):
   - Download the Windows archive and copy `winmm.dll` (Lovely `v0.10.0+`; older versions used `version.dll`) into your Balatro game directory (next to `Balatro.exe`).
2. **Install Hand Box Select**:
   - **Manual / GitHub / NexusMods**: Extract the `HandBoxSelect/` folder into:
     ```text
     %APPDATA%\Balatro\Mods\HandBoxSelect\
     ```
     (Make sure `lovely.toml`, `box_select.lua`, `config.lua`, `main.lua`, and `mod.json` sit directly inside `Mods\HandBoxSelect\`, not nested inside a second folder.)
   - **Thunderstore**: Install via your mod manager as usual.
3. **Launch Balatro** — works immediately with Lovely alone (no Steamodded required) and also shows up nicely under `Mods` if Steamodded is installed.

---

## Configuration

- **Standalone Lovely**: Edit `HandBoxSelect/config.lua` to customize toggles, `drag_threshold`, `live_preview`, `show_counter`, `play_sounds`, box styling, and mode colors.
- **Steamodded 1.0+**: Open `Mods → Hand Box Select → Config` in game (auto-switches between English and Chinese based on your game language).

---

## Development & Tests

Run the verification script (checks `mod.json`, `manifest.json`, `lovely.toml`, unique pattern matches against `Balatro.exe`, `icon.png` dimensions, LuaJIT 5.1 syntax via Balatro's `lua51.dll`, and 15 behavioral tests):

```powershell
py -3.14 tests/run_tests.py
```

---

## License

[MIT](LICENSE)
