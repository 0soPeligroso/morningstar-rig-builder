# MC6 Pro backup format (verified)

Verified on one MC6 Pro, firmware 3.14.0 (a pre-release. Latest stable is 3.13.6 per Morningstar's GitHub releases), from real backups and hardware tests (Nov to Dec 2026). Anything not listed here is unverified. Use sheet mode for it.

## File
- Top level: `schemaVersion` (1), `dumpType` ("allBanks"), `deviceModel` (6 = MC6 Pro), `downloadDate`, `hash`, `data` {`bankArray`[128], `controller_settings`}, `description`
- `hash` = Java String.hashCode (signed 32-bit, h = 31*h + char) of `json.dumps(data, separators=(',',':'), ensure_ascii=False)`
- The whole file is written in that same compact form. A re-save of an unedited backup must match byte for byte.
- 24 presets per bank (switches A to X, 4 pages of 6). 32 message slots per preset.

## What file mode may change (enforced by `rehash`)
Everything else is locked and the gate refuses it.
- Preset: `shortName, toggleName` (plain keyboard text, max 32 per Morningstar's SysEx doc, warning above 9), `toToggle`, `nameColor, nameToggleColor, backgroundColor, toggleBackgroundColor, ledColor, ledToggleColor` (only color numbers already used somewhere in the user's own backup)
- Bank: `bankName`, `backgroundColor, textColor` (same color rule), `pageLimit` (0 or a value already used)
- Message: `data, c, t, a, tg` only. `m` and `mi` are locked.
- Message types allowed with free values: 2 CC, 13 Bank Jump (page 1 or last used), 14 Toggle Page, 22 Toggle Preset, 24 MIDI Clock Tap, 27 Engage Preset. Bank on-enter: 2 CC, 10 Delay.
- Every other type: only an exact copy (type and all 18 data bytes) of a message already on the user's device.
- Locked: expression settings (`expPresetArray`), controller settings, every top-level field, any key, list length or value type.
- Firmware: user must type 3.14.0. dumpType must be "allBanks".

## Preset fields seen
`shortName, toggleName, toToggle, toMsgScroll, nameColor, nameToggleColor, backgroundColor, toggleBackgroundColor, ledColor, ledToggleColor, msgArray[32]`

## Message
`{data[18], c (MIDI channel, 1-based), t (type), a (action), tg (toggle position), mi:""}`
- Action `a` (IDs from Morningstar's SysEx documentation, ACTION TYPES): 1 Press, 2 Release, 3 Long Press, 4 Long Press Release, 5 Double Tap, 6 Double Tap Release, 7 Long Double Tap, 8 Long Double Tap Release, 9 Release All, 10 Long Press Scroll, 11 On Disengage, 12 On First Engage. Before v3.2 this file listed 5 as Long Press Release and 7 as Double Tap. That was wrong.
- File mode may write actions 1, 2, 3, 5, 7 only. Anything else: typed steps.
- Toggle position `tg`: 0 Pos 1, 1 Pos 2, 2 Both

## Preset message types `t`
- 2 CC `[cc, val]`
- 13 Bank Jump `[bank-1, 0, 6]` (6 = page 1). Last used bank/page = `[0, 126, 6]`
- 14 Toggle Page `[1 up | 2 down]`
- 17 Select Exp `[input, 0, 0, maskHi, maskLo]`
- 22 Toggle Preset (no data)
- 24 MIDI Clock Tap
- 27 Engage Preset `[bank-1, presetIdx, action]`
- 32 CC Value Scroll `[(op<<4)|counter, cc, step|0x40]` (0x40 = wrap)
- 33 PC Number Scroll `[((1 up|2 down)<<4)|counter, 0, 0]`
- 36 Utility: `[1]` Clear Global Preset Toggles, `[4, (4<<4)|counter]` reset counter
- 40 Relay `[4 (Port A), tip, ring]`: 3 Engage, 4 Disengage, 5 Toggle
- 44 Preset Rename: ASCII bytes
- NOT verified on hardware: every other type. The tools name the ones below and mark them †. File mode still refuses them unless they are an exact copy already on the device.

## Read-only names, not hardware tested (†)
Sources: the open-source FootSmart and mc6-palettes projects on GitHub, and Morningstar's SysEx documentation. Use them to read a backup, never to program one.
- 1 PC `[pc]`, 3 Note On, 4 Note Off, 5 Real Time, 7 MIDI Clock, 10 Bank Up, 11 Bank Down, 12 Bank Change Mode, 15 Set Toggle, 16 MIDI Thru, 18 Looper Mode, 23 Delay `[ms/10]`, 25 Song Position, 26 CC Waveform, 31 CC Sequence, 34 PC on several channels, 41 MMC, 42 Trigger Messages
- 13 Bank Jump data[2]: 7 = page 2, 14 = page 3, 15 = page 4. 14 Toggle Page 3 to 6 = go to page 1 to 4. 27 Engage Preset with presetIdx 64 or higher = current bank
- Bank messages: 1 PC, 3 and 4 notes, 5 Real Time, 6 Set Toggle, 11 Song Position, 13 and 14 PC scroll, 15 Engage Preset, 16 Utility, 17 PC on several channels, 18 MIDI Clock, 19 Relay, 20 MMC
- Bank message action: 2 On exit, 3 On enter once, 4 On exit once, 5 and 6 On enter page 1 and 2, 7 and 8 On toggle to page 1 and 2
- Toggle position 3 = Shift
- Unknown: type 35

## Bank on-enter messages (`bankMsgArray`, action 1 = On Enter Bank)
- 10 Delay `[ms/10]`, 7 Select Exp (same mask), 2 CC
- Bank `backgroundColor/textColor` 127 = IGNORE (keeps the previous bank's color). Set explicit colors.
- `pageLimit`: 0 = no limit, N = N pages

## Colors (palette index, partial)
0 black, 2 blue, 3 purple, 7 white, 9 red, 12 olivedrab, 16 checkered blue, 32 steelblue, 33 lightsteelblue, 39 teal, 62 slategray, 63 lightgray. Others unverified.

## Device behavior (verified on hardware)
- Toggle Mode flips on ANY action, long press included. Switches with a hold: Toggle Mode OFF plus a Toggle Preset (t=22) on Release. Switches with no hold: Toggle Mode ON.
- Pos 1 is sent on the first press. ON messages in Pos 1, OFF in Pos 2.
- A bank jump on a long press acts when the switch is released. Morningstar's Action Type List: Bank Jump messages only run at the end of the cycle. Other long press messages: Morningstar says they fire once the switch has been held (600 ms default), not verified here.
- Engage Preset does NOT flip the target preset's toggle.
- Bank up/down combos wrap: bank 1 down goes to bank 128. Every reachable bank needs a way back.
- Older programs may restrict a MIDI channel's ports. `sendToPort` 4095 = all ports.
- The Editor's MIDI Monitor keeps only the last 100 messages.
