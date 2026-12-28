#!/usr/bin/env python3
"""Morningstar MC Pro backup tool (MC4 Pro, MC6 Pro, MC8 Pro).

Read-only commands work for all three: inspect, verify, check, sheet, sim, diff, preview.
Only the MC6 Pro (deviceModel 6, schemaVersion 1, firmware 3.14.0) may get a new
backup file, through rehash and its safety gate. Everything else is a programming
sheet the user types into the Morningstar Editor.

Usage:
  mcbackup.py inspect BACKUP.json
  mcbackup.py preview ORIGINAL.json EDITED.json OUTNAME   (writes OUTNAME.md steps + OUTNAME.html simulator, never JSON)
  mcbackup.py verify BACKUP.json
  mcbackup.py rehash ORIGINAL.json EDITED.json OUT.json --firmware 3.14.0
  mcbackup.py diff OLD.json NEW.json
  mcbackup.py check BACKUP.json
  mcbackup.py sheet BACKUP.json [--banks 1-6] > sheet.md
  mcbackup.py sim BACKUP.json OUT.html [--banks 1-6]
  mcbackup.py version
"""
import html
import json
import sys

VERSION = "4.0"  # keep in step with viewer.html (tab title, badge, footer) and the ZIP name
VERIFIED = {(6, 1)}  # (deviceModel, schemaVersion) proven byte-for-byte and by hash
# From the official user manuals at help.morningstar.io (read 2026-12-07) and the
# device model IDs in Morningstar's SysEx documentation (MC6PRO 0x06, MC8PRO 0x08, MC4PRO 0x09).
MODELS = {
    6: {"name": "MC6 Pro", "per_page": 6, "pages": 4, "presets": 24, "cols": 3,
        "bank_up": "B+C", "bank_down": "A+B", "manual": "https://help.morningstar.io/en/article/mc6-pro-user-manual-psevjy/"},
    8: {"name": "MC8 Pro", "per_page": 8, "pages": 3, "presets": 24, "cols": 4,
        "bank_up": "C+D", "bank_down": "A+B", "manual": "https://help.morningstar.io/en/article/mc8-pro-user-manual-1yqqr1r/"},
    9: {"name": "MC4 Pro", "per_page": 4, "pages": 4, "presets": 16, "cols": 4,
        "bank_up": "B+D", "bank_down": "A+C", "manual": "https://help.morningstar.io/en/article/mc4-pro-user-manual-1p5o2cp/"},
}
DECODE_VERIFIED = {6}  # message decoding proven against hardware only on these models


def model_of(d):
    return MODELS.get(d.get("deviceModel"))


def model_name(d):
    m = model_of(d)
    return m["name"] if m else f"unknown Morningstar model (deviceModel {d.get('deviceModel')})"
# Action IDs from Morningstar's SysEx documentation (ACTION TYPES), the same IDs the Editor writes to "a" in backups.
ACTIONS = {1: "Press", 2: "Release", 3: "Long Press", 4: "Long Press Release", 5: "Double Tap", 6: "Double Tap Release",
           7: "Long Double Tap", 8: "Long Double Tap Release", 9: "Release All", 10: "Long Press Scroll",
           11: "On Disengage", 12: "On First Engage", 13: "On First Engage Send Only This"}
GATE_ACTIONS = {1, 2, 3, 5, 7}  # actions file mode may write (unchanged from v3.1). Others: typed steps only
TOGGLE_POS = {0: "Pos 1", 1: "Pos 2", 2: "Both"}
SWITCHES = "ABCDEFGHIJKLMNOPQRSTUVWX"


# ---------- file format ----------
def java_hash(s):
    h = 0
    for ch in s:
        h = (31 * h + ord(ch)) & 0xFFFFFFFF
    return h - (1 << 32) if h >= 1 << 31 else h


def compact(obj):
    return json.dumps(obj, separators=(",", ":"), ensure_ascii=False)


def load(path):
    raw = open(path, "rb").read()
    return raw, json.loads(raw)


def model_key(d):
    return (d.get("deviceModel"), d.get("schemaVersion"))


def verify(path, quiet=False):
    raw, d = load(path)
    ok_rt = compact(d).encode() == raw
    calc = java_hash(compact(d["data"]))
    ok_hash = calc == d.get("hash")
    verified = model_key(d) in VERIFIED
    if not quiet:
        print(f"model: {model_name(d)} (deviceModel {d.get('deviceModel')}, schema {d.get('schemaVersion')})")
        print(f"dump type: {d.get('dumpType')}  banks: {len(d['data'].get('bankArray', []))}")
        print(f"byte-for-byte re-save: {'PASS' if ok_rt else 'FAIL'}")
        print(f"hash recomputes ({d.get('hash')}): {'PASS' if ok_hash else 'FAIL'}")
        print(f"verified model for writing files: {'YES' if verified else 'NO, programming sheet only'}")
    return ok_rt and ok_hash and verified


VERIFIED_FIRMWARE = {"3.14.0"}
NAME_MAX = 32  # MC6 PRO name length limit, Morningstar SysEx documentation glossary
NAME_WARN = 9  # longest name proven to display on hardware so far
PRESET_FIELDS = {"shortName", "toggleName", "toToggle", "nameColor", "nameToggleColor",
                 "backgroundColor", "toggleBackgroundColor", "ledColor", "ledToggleColor"}
BANK_FIELDS = {"bankName", "backgroundColor", "textColor", "pageLimit"}
MSG_FIELDS = {"data", "c", "t", "a", "tg"}
COLOR_FIELDS = {"nameColor", "nameToggleColor", "backgroundColor", "toggleBackgroundColor",
                "ledColor", "ledToggleColor", "textColor"}


def shape_errors(a, b, path, out):
    """Structure lock: same keys, same list lengths, same value types everywhere."""
    if type(a) is not type(b):
        out.append(f"{path}: type changed ({type(a).__name__} -> {type(b).__name__})"); return
    if isinstance(a, dict):
        if set(a) != set(b):
            out.append(f"{path}: keys added or removed {sorted(set(a) ^ set(b))}"); return
        for k in a:
            shape_errors(a[k], b[k], f"{path}.{k}", out)
    elif isinstance(a, list):
        if len(a) != len(b):
            out.append(f"{path}: length changed {len(a)} -> {len(b)}"); return
        for i, (x, y) in enumerate(zip(a, b)):
            shape_errors(x, y, f"{path}[{i}]", out)


def seen_values(d):
    s = {"colors": set(), "pageLimit": set()}
    for bk in d["data"]["bankArray"]:
        s["pageLimit"].add(bk["pageLimit"])
        for f in ("backgroundColor", "textColor"):
            s["colors"].add(bk[f])
        for p in bk["presetArray"]:
            for f in COLOR_FIELDS & set(p):
                s["colors"].add(p[f])
    return s


def zeros(x):
    return all(v == 0 for v in x)


def msg_errors(m, where, bank_msg):
    e = []
    t, dd, c, a, tg = m["t"], m["data"], m["c"], m["a"], m["tg"]
    if t == 0:
        return e  # slot cleared
    if not all(isinstance(v, int) and 0 <= v <= 127 for v in dd) or len(dd) != 18:
        e.append(f"{where}: data bytes must be 18 whole numbers 0-127")
        return e
    if not 1 <= c <= 16:
        e.append(f"{where}: MIDI channel {c} is outside 1-16")
    if bank_msg:
        if a != 1:
            e.append(f"{where}: bank messages must use action 1 (On Enter Bank)")
        if t == 2 and not zeros(dd[2:]):
            e.append(f"{where}: CC uses only the first 2 data bytes")
        elif t == 10 and not (1 <= dd[0] <= 127 and zeros(dd[1:])):
            e.append(f"{where}: Delay must be [1-127] (x10 ms) with the rest 0")
        elif t not in (2, 10):
            e.append(f"{where}: bank message type {t} is not verified. It can only be an exact copy of a message already on your device. Set it up in the Editor instead")
        return e
    if a not in GATE_ACTIONS:
        e.append(f"{where}: action {a} ({ACTIONS.get(a, 'unknown')}) is not allowed in file mode. Use typed steps")
    if tg not in TOGGLE_POS:
        e.append(f"{where}: toggle position {tg} unknown")
    rules = {
        2: (lambda: zeros(dd[2:]), "CC uses only the first 2 data bytes"),
        13: (lambda: dd[1] in (0, 126) and dd[2] == 6 and zeros(dd[3:]), "Bank Jump must be [bank-1, 0, 6] (page 1) or [x, 126, 6]"),
        14: (lambda: dd[0] in (1, 2) and zeros(dd[1:]), "Toggle Page must be [1] up or [2] down"),
        22: (lambda: zeros(dd), "Toggle Preset has no data"),
        24: (lambda: zeros(dd), "MIDI Clock Tap has no data"),
        27: (lambda: dd[1] <= 23 and dd[2] in GATE_ACTIONS and zeros(dd[3:]), "Engage Preset must be [bank-1, switch 0-23, action]"),
    }
    if t in rules:
        ok, why = rules[t]
        if not ok():
            e.append(f"{where}: {why}")
    else:
        e.append(f"{where}: type {t} is not verified. It can only be an exact copy of a message already on your device. Set it up in the Editor instead")
    return e


def proven_messages(d):
    out = set()
    for bk in d["data"]["bankArray"]:
        for arr in [bk["bankMsgArray"]] + [p["msgArray"] for p in bk["presetArray"]]:
            for m in arr:
                if m["t"]:
                    out.add((m["t"], tuple(m["data"])))
    return out


def gate(orig, edited, firmware):
    """Return a list of blocking problems and a list of warnings. Empty first list = the gate allows writing the file."""
    errs, warns = [], []
    if load(orig)[1].get("deviceModel") != 6:
        errs.append(f"this is a {model_name(load(orig)[1])}. New backup files are made for the MC6 Pro only. Use preview and the programming sheet.")
    if firmware not in VERIFIED_FIRMWARE:
        errs.append(f"firmware {firmware!r} is not verified for writing files (verified: {', '.join(sorted(VERIFIED_FIRMWARE))}). Use the programming sheet.")
    if not verify(orig, quiet=True):
        errs.append("the ORIGINAL backup failed verify (not an untouched MC6 Pro backup, or hash wrong). Make a fresh backup in the Editor.")
    _, a = load(orig)
    _, b = load(edited)
    if a.get("dumpType") != "allBanks":
        errs.append(f"dumpType is {a.get('dumpType')!r}. Only full 'allBanks' backups are verified.")
    for k in set(a) | set(b):
        if k not in ("data", "hash") and a.get(k) != b.get(k):
            errs.append(f"top-level field {k!r} changed. Only bank and preset contents may change.")
    shape = []
    shape_errors(a["data"], b["data"], "data", shape)
    errs += shape
    if shape:
        return errs, warns
    if a["data"]["controller_settings"] != b["data"]["controller_settings"]:
        errs.append("controller settings changed. Change those in the Editor, not in the file.")
    seen, proven = seen_values(a), proven_messages(a)
    changes = 0
    for bi, (ba, bb) in enumerate(zip(a["data"]["bankArray"], b["data"]["bankArray"])):
        bw = f"bank {bi + 1}"
        for k in ba:
            if k in ("presetArray", "bankMsgArray"):
                continue
            if ba[k] != bb[k]:
                changes += 1
                if k not in BANK_FIELDS:
                    errs.append(f"{bw}: field {k!r} is locked")
                elif k == "bankName":
                    errs += name_errors(bb[k], f"{bw} name", warns)
                elif k in COLOR_FIELDS and bb[k] not in seen["colors"]:
                    errs.append(f"{bw} {k}: color {bb[k]} not already used on your device")
                elif k == "pageLimit" and bb[k] not in seen["pageLimit"] | {0}:
                    errs.append(f"{bw} pageLimit {bb[k]} not already used on your device")
        changes += msgs_check(ba["bankMsgArray"], bb["bankMsgArray"], f"{bw} on-enter", True, proven, errs)
        for pa, pb in zip(ba["presetArray"], bb["presetArray"]):
            pw = f"{bw} switch {SWITCHES[pa['presetNum']] if pa['presetNum'] < 24 else pa['presetNum']}"
            for k in pa:
                if k == "msgArray" or pa[k] == pb[k]:
                    continue
                changes += 1
                if k not in PRESET_FIELDS:
                    errs.append(f"{pw}: field {k!r} is locked")
                elif k in ("shortName", "toggleName"):
                    errs += name_errors(pb[k], f"{pw} {k}", warns)
                elif k in COLOR_FIELDS and pb[k] not in seen["colors"]:
                    errs.append(f"{pw} {k}: color {pb[k]} not already used on your device")
            changes += msgs_check(pa["msgArray"], pb["msgArray"], pw, False, proven, errs)
    for bi, (ba, bb) in enumerate(zip(a["data"]["bankArray"], b["data"]["bankArray"])):
        if ba["expPresetArray"] != bb["expPresetArray"]:
            errs.append(f"bank {bi + 1}: expression settings are locked. Set those in the Editor.")
    if changes == 0:
        errs.append("no changes found between the original and the edited file")
    return errs, warns


def name_errors(s, where, warns):
    e = []
    if not all(32 <= ord(ch) <= 126 for ch in s):
        e.append(f"{where}: {s!r} has characters outside plain keyboard text")
    if len(s) > NAME_MAX:
        e.append(f"{where}: {s!r} is longer than {NAME_MAX} characters")
    elif len(s) > NAME_WARN:
        warns.append(f"{where}: {s!r} is {len(s)} characters. It may not fit on screen. Check it on the controller after restoring.")
    return e


def msgs_check(old, new, where, bank_msg, proven, errs):
    n = 0
    for i, (ma, mb) in enumerate(zip(old, new)):
        if ma == mb:
            continue
        n += 1
        w = f"{where} message {i + 1}"
        for k in ma:
            if ma[k] != mb[k] and k not in MSG_FIELDS:
                errs.append(f"{w}: field {k!r} is locked")
        e = msg_errors(mb, w, bank_msg)
        if any("exact copy of a message already" in x for x in e) and (mb["t"], tuple(mb["data"])) in proven:
            e = [x for x in e if "exact copy of a message already" not in x]
        errs += e
    return n


def rehash(orig, edited, out, firmware):
    errs, warns = gate(orig, edited, firmware)
    for w in warns:
        print("WARN", w)
    if errs:
        for x in errs:
            print("BLOCKED", x)
        sys.exit(f"REFUSED: {len(errs)} problem(s). No file written. Your original is untouched.")
    _, d = load(edited)
    d["hash"] = java_hash(compact(d["data"]))
    data = compact(d).encode()
    import os
    if os.path.exists(out):
        sys.exit("REFUSED: output file already exists. Pick a new name. Nothing is ever overwritten.")
    open(out, "wb").write(data)
    if not verify(out, quiet=True):
        sys.exit("FAIL: re-check of the new file failed. Do not restore it.")
    print(f"wrote {out}  hash {d['hash']}  (gate PASS, re-check PASS)")


# ---------- diff ----------
def walk(a, b, path, out):
    if type(a) != type(b):
        out.append((path, a, b)); return
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            walk(a.get(k), b.get(k), f"{path}.{k}", out)
    elif isinstance(a, list):
        if len(a) != len(b):
            out.append((path + " (length)", len(a), len(b)))
        for i, (x, y) in enumerate(zip(a, b)):
            walk(x, y, f"{path}[{i}]", out)
    elif a != b:
        out.append((path, a, b))


def diff(old, new):
    _, a = load(old)
    _, b = load(new)
    out = []
    walk(a.get("data"), b.get("data"), "data", out)
    for k in sorted(set(a) | set(b)):
        if k not in ("data", "hash", "downloadDate") and a.get(k) != b.get(k):
            out.append((k, a.get(k), b.get(k)))
    for p, x, y in out:
        print(f"{p}: {x!r} -> {y!r}")
    print(f"{len(out)} field(s) differ (hash and downloadDate not counted)")


# ---------- decoding ----------
# Same decoder as viewer.html. Message types tested on an MC6 Pro are plain. Every other type is read from other owners'
# published work (FootSmart and mc6-palettes on GitHub) and Morningstar's SysEx documentation, and is marked with DAGGER.
# This only names messages. It does not widen what the rehash gate may write.
DAGGER = "\u2020"
SHOW_POS = {**TOGGLE_POS, 3: "Shift"}  # display only. The gate keeps using TOGGLE_POS
BANK_ACTIONS = {1: "On enter", 2: "On exit", 3: "On enter (once)", 4: "On exit (once)", 5: "On enter, page 1",
                6: "On enter, page 2", 7: "On toggle to page 1", 8: "On toggle to page 2"}
HW_PRESET = {2, 13, 14, 17, 22, 24, 27, 32, 33, 36, 40, 44}
HW_BANK = {2, 7, 10}
REALTIME = ["Nothing", "Start", "Stop", "Continue"]
MMC = ["Nothing", "Stop", "Play", "Deferred Play", "Fast Forward", "Rewind", "Record Strobe", "Record Exit",
       "Record Pause", "Pause", "Eject", "Chase", "MMC Reset"]
SET_TOGGLE = {1: "disengage", 2: "engage", 3: "toggle", 4: "shift", 5: "shift+", 6: "unshift"}
JUMP_PAGE = {7: 2, 14: 3, 15: 4}  # Bank Jump data[2]. 6 = page 1 is hardware tested
UTILITY = ["Set Message Scroll Counter", "Clear Global Preset Toggles", "MIDI clock BPM up 1", "MIDI clock BPM down 1",
           "Set Scroll Counter Values", "Set MIDI Output Mask", "Manage Preset Scroll", "Set Bank Colors", "Set Preset Colors"]
RELAY_STATE = ["nothing", "tap (NO)", "tap (NC)", "engage", "disengage", "toggle", "sync clock 8 taps"]
RELAY_PORT = ["Omniport 1", "Omniport 2", "Omniport 3", "Omniport 4", "port A", "port B"]
PC_SCROLL = ["send current", "up", "down", "update counter", "reset counter", "counter up, no send", "counter down, no send"]


def pick(names, i, other):
    return names[i] if 0 <= i < len(names) else other


def switch_name(i):
    return SWITCHES[i] if i < 24 else str(i)


def exp_slots(dd):
    """Select Exp slots, 1-based: byte 4 holds slots 1 to 6, then 7 per byte going down."""
    out = []
    for value, count, first in ((dd[4], 6, 1), (dd[3], 7, 7), (dd[2], 7, 14), (dd[1], 7, 21), (dd[0] >> 2, 5, 28)):
        out += [first + i for i in range(count) if value >> i & 1]
    return out


def exp_text(dd):
    return f"Select Exp (input {(dd[0] & 3) + 1}, slots {', '.join(map(str, exp_slots(dd))) or 'none'})"


def set_toggle_text(m):
    on = [SWITCHES[i] for i in range(24) if m["data"][i // 7] >> (i % 7) & 1]
    return f"Set Toggle: {SET_TOGGLE.get(m.get('c'), '? (%s)' % m.get('c'))} {', '.join(on) or '(no switches)'}"


def engage_text(dd):
    bank = "current bank" if dd[1] >= 64 else f"bank {dd[0] + 1}"
    return f"Engage Preset {bank} switch {switch_name(dd[1] & 63)} action {ACTIONS.get(dd[2], dd[2])}"


def utility_text(dd):
    name = pick(UTILITY, dd[0], None)
    return f"Utility: {name}" if name else f"Utility {dd[0]}"


def relay_text(dd):
    port = pick(RELAY_PORT, dd[0], f"? ({dd[0]})")
    return f"Relay {port}: tip {pick(RELAY_STATE, dd[1], dd[1])}, ring {pick(RELAY_STATE, dd[2], dd[2])}"


def midi_text(t, dd, c):
    """Types 1 to 5 have the same number in preset and bank messages."""
    if t == 1:
        return f"PC {dd[0]} (ch {c})"
    if t == 2:
        return f"CC {dd[0]} = {dd[1]} (ch {c})"
    if t == 3:
        return f"Note On {dd[0]} velocity {dd[1]} (ch {c})"
    if t == 4:
        return f"Note Off, all notes (ch {c})" if dd[2] == 1 else f"Note Off {dd[0]} velocity {dd[1]} (ch {c})"
    if t == 5:
        return f"MIDI {pick(REALTIME, dd[0], f'real time {dd[0]}')}"
    return None


def clock_text(dd):
    return "MIDI Clock tap menu" if dd[2] & 1 else f"MIDI Clock {dd[1]} BPM" if dd[2] & 2 else "MIDI Clock stop"


def jump_text(dd):
    if dd[1] in (126, 127):
        return "Bank Jump: last used bank" + ("/page" if dd[1] == 126 else "")
    return f"Bank Jump to bank {dd[0] + 1}" + (f" page {JUMP_PAGE[dd[2]]}" if dd[2] in JUMP_PAGE else "")


def page_text(dd):
    return f"Go to page {dd[0] - 2}" if 3 <= dd[0] <= 6 else "Toggle Page " + {1: "up", 2: "down"}.get(dd[0], f"? ({dd[0]})")


def rename_text(dd, c):
    name = "".join(chr(x) for x in dd if 32 <= x < 127)
    return "Preset Rename: back to original name" if c == 2 else f'Preset Rename to "{name}"'


PRESET_TEXT = {
    7: lambda m, dd, c: clock_text(dd),
    10: lambda m, dd, c: "Bank Up",
    11: lambda m, dd, c: "Bank Down",
    12: lambda m, dd, c: "Bank Change Mode",
    13: lambda m, dd, c: jump_text(dd),
    14: lambda m, dd, c: page_text(dd),
    15: lambda m, dd, c: set_toggle_text(m),
    16: lambda m, dd, c: f"Set MIDI Thru {'on' if dd[0] else 'off'}",
    17: lambda m, dd, c: exp_text(dd),
    18: lambda m, dd, c: "Looper Mode off" if dd[0] & 3 == 2 else "Looper Mode",
    22: lambda m, dd, c: "Toggle Preset",
    23: lambda m, dd, c: f"Delay {dd[0] * 10} ms",
    24: lambda m, dd, c: "MIDI Clock Tap",
    25: lambda m, dd, c: f"Song Position {dd[1]}",
    26: lambda m, dd, c: "CC Waveform Generator " + ("start" if dd[1] >> 4 else "stop"),
    27: lambda m, dd, c: engage_text(dd),
    31: lambda m, dd, c: "CC Sequence Generator " + ("start" if dd[1] >> 4 else "stop"),
    32: lambda m, dd, c: f"CC Value Scroll CC {dd[1]} (ch {c})",
    33: lambda m, dd, c: f"PC Number Scroll {pick(PC_SCROLL, dd[0] >> 4, '?')} (ch {c})",
    34: lambda m, dd, c: f"PC {dd[0]} on several channels",
    36: lambda m, dd, c: utility_text(dd),
    40: lambda m, dd, c: relay_text(dd),
    41: lambda m, dd, c: f"MMC {pick(MMC, dd[0], dd[0])}",
    42: lambda m, dd, c: "Trigger Messages",
    44: lambda m, dd, c: rename_text(dd, c),
}
BANK_TEXT = {
    6: lambda m, dd, c: set_toggle_text(m),
    7: lambda m, dd, c: exp_text(dd),
    10: lambda m, dd, c: f"Delay {dd[0] * 10} ms",
    11: lambda m, dd, c: f"Song Position {dd[1]}",
    13: lambda m, dd, c: "PC Scroll Up",
    14: lambda m, dd, c: "PC Scroll Down",
    15: lambda m, dd, c: engage_text(dd),
    16: lambda m, dd, c: utility_text(dd),
    17: lambda m, dd, c: f"PC {dd[0]} on several channels",
    18: lambda m, dd, c: "MIDI Clock",
    19: lambda m, dd, c: relay_text(dd),
    20: lambda m, dd, c: f"MMC {pick(MMC, dd[0], dd[0])}",
}


def decode_with(m, table, tested, kind):
    t, dd, c = m.get("t", 0), m.get("data", []), m.get("c")
    txt = midi_text(t, dd, c) or (table[t](m, dd, c) if t in table else None)
    if txt is None:
        return f"{kind} {t} (UNVERIFIED, raw data {dd[:6]} ch {c})"
    return txt if tested(t, dd) else f"{txt} {DAGGER}"


def preset_tested(t, dd):
    """Tested types, minus the variants of them that were not tested."""
    return t in HW_PRESET and not (t == 13 and dd[2] != 6) and not (t == 14 and dd[0] > 2) and not (t == 27 and dd[1] >= 64)


def decode(m):
    return decode_with(m, PRESET_TEXT, preset_tested, "type")


def decode_bank(m):
    """Bank messages use their own type numbers."""
    return decode_with(m, BANK_TEXT, lambda t, dd: t in HW_BANK, "bank type")


def bank_when(m):
    return BANK_ACTIONS.get(m.get("a"), f"action {m.get('a')}")


def active(msgs):
    return [m for m in msgs if m.get("t", 0) != 0]


def bank_range(spec, n):
    if not spec:
        return [i for i in range(n)]
    a, _, b = spec.partition("-")  # bank numbers as shown on the MC6 (1-128)
    return [i for i in range(int(a) - 1, int(b or a)) if 0 <= i < n]


# ---------- desk check ----------
def check(path):
    _, d = load(path)
    banks = d["data"]["bankArray"]
    issues = []
    jumps = {}
    for i, bk in enumerate(banks):
        targets = set()
        for p in bk["presetArray"]:
            for m in active(p["msgArray"]):
                if m["t"] == 13 and m["data"][1] != 126:
                    targets.add(m["data"][0])
            if len(active(p["msgArray"])) > 32:
                issues.append(f"bank {i + 1} switch {SWITCHES[p['presetNum']]}: more than 32 messages")
            has_hold = any(m["a"] in (3, 4, 7, 8, 10) for m in active(p["msgArray"]))
            if has_hold and p.get("toToggle"):
                issues.append(f"bank {i + 1} switch {SWITCHES[p['presetNum']]}: has a long press with Toggle Mode ON (toggle flips on any action, long press included)")
        in_use = any(active(p["msgArray"]) for p in bk["presetArray"])
        if in_use and (bk.get("backgroundColor") == 127 or bk.get("textColor") == 127):
            issues.append(f"bank {i + 1}: color set to IGNORE (127), it keeps the previous bank's color")
        jumps[i] = targets
    seen, todo = {0}, [0]
    while todo:
        b = todo.pop()
        for t in jumps.get(b, ()):
            if t not in seen and 0 <= t < len(banks):
                seen.add(t); todo.append(t)
    for b in sorted(seen - {0}):
        if not jumps.get(b):
            issues.append(f"bank {b + 1} ({banks[b]['bankName']}): reachable by bank jump but has no bank jump of its own (check it has a way back)")
    print(f"banks reachable from bank 1 by bank jumps: {', '.join(str(b + 1) for b in sorted(seen))}")
    m = model_of(d) or {"bank_up": "?", "bank_down": "?"}
    print(f"NOT checked here: bank up ({m['bank_up']}) and bank down ({m['bank_down']}) combos. On the MC6 Pro they wrap (bank 1 down goes to 128). Check those by hand.")
    for x in issues:
        print("WARN", x)
    print(f"{len(issues)} warning(s)")


# ---------- programming sheet ----------
def sheet(path, spec=None):
    _, d = load(path)
    banks = d["data"]["bankArray"]
    print(f"# Programming sheet: {model_name(d)}\n")
    if d.get("deviceModel") not in DECODE_VERIFIED:
        print("> Message decoding is proven on the MC6 Pro only. On this model, compare one bank with the Editor before trusting this sheet.\n")
    print(f"> {DAGGER} = read from other owners' published work, not hardware tested. Check those messages in the Editor.\n")
    for i in bank_range(spec, len(banks)):
        bk = banks[i]
        rows = [(p, active(p["msgArray"])) for p in bk["presetArray"]]
        bmsgs = active(bk.get("bankMsgArray", []))
        if not any(m for _, m in rows) and not bmsgs:
            continue
        print(f"## Bank {i + 1}: {bk['bankName']}  (page limit {bk.get('pageLimit')})\n")
        for m in bmsgs:
            print(f"- {bank_when(m)}: {decode_bank(m)}")
        print("\n| Switch | Name / toggle name | Toggle mode | Action | Pos | Message |\n|---|---|---|---|---|---|")
        for p, msgs in rows:
            for m in msgs:
                print(f"| {SWITCHES[p['presetNum']]} | {p['shortName']} / {p['toggleName']} | {'on' if p['toToggle'] else 'off'} | "
                      f"{ACTIONS.get(m['a'], m['a'])} | {SHOW_POS.get(m['tg'], m['tg'])} | {decode(m)} |")
        print()



# ---------- inspect ----------
KNOWN_PRESET_KEYS = {"presetNum", "bankNum", "isExp", "shortName", "toggleName", "longName", "shiftName", "toToggle",
                     "toBlink", "toMsgScroll", "toggleGroup", "ledColor", "ledToggleColor", "ledShiftColor", "nameColor",
                     "nameToggleColor", "nameShiftColor", "backgroundColor", "toggleBackgroundColor",
                     "shiftBackgroundColor", "msgArray"}
KNOWN_MSG_KEYS = {"data", "m", "c", "t", "a", "tg", "mi"}


def inspect(path):
    raw, d = load(path)
    m = model_of(d)
    print(f"model: {model_name(d)}  schema {d.get('schemaVersion')}  dump type {d.get('dumpType')}")
    if not m:
        print("STOP: unknown model. Programming sheet by hand only. Do not edit this file.")
        return False
    print(f"manual: {m['manual']}")
    print(f"per manual: {m['presets']} switch presets per bank, {m['pages']} pages of {m['per_page']}, bank up {m['bank_up']}, bank down {m['bank_down']}")
    banks = d.get("data", {}).get("bankArray", [])
    problems = []
    if len(banks) != 128:
        problems.append(f"{len(banks)} banks in file (manual says 128). A single-bank backup? Back up ALL banks.")
    sizes = {len(b.get("presetArray", [])) for b in banks}
    print(f"banks in file: {len(banks)}  presets per bank in file: {sorted(sizes)}")
    if any(n < m["presets"] for n in sizes):
        problems.append("fewer presets per bank than the manual says")
    pk = set().union(*[set(p) for b in banks for p in b.get("presetArray", [])]) if banks else set()
    mk = set().union(*[set(x) for b in banks for p in b.get("presetArray", []) for x in p.get("msgArray", [])]) if banks else set()
    slots = {len(p.get("msgArray", [])) for b in banks for p in b.get("presetArray", [])}
    print(f"message slots per preset: {sorted(slots)}")
    if pk != KNOWN_PRESET_KEYS:
        problems.append(f"preset fields differ from the MC6 Pro format: extra {sorted(pk - KNOWN_PRESET_KEYS)} missing {sorted(KNOWN_PRESET_KEYS - pk)}")
    if mk != KNOWN_MSG_KEYS:
        problems.append(f"message fields differ from the MC6 Pro format: extra {sorted(mk - KNOWN_MSG_KEYS)} missing {sorted(KNOWN_MSG_KEYS - mk)}")
    rt = compact(d).encode() == raw
    hs = java_hash(compact(d["data"])) == d.get("hash")
    print(f"byte-for-byte re-save: {'PASS' if rt else 'FAIL'}   hash: {'PASS' if hs else 'FAIL'}")
    for p in problems:
        print("WARN", p)
    if problems:
        print("RESULT: read what you can, but do not trust the sheet or simulator until each WARN is explained.")
    elif d.get("deviceModel") in DECODE_VERIFIED:
        print("RESULT: format matches. Simulator, sheet and preview OK. File mode still needs firmware 3.14.0 and the rehash gate.")
    else:
        print("RESULT: format matches the MC6 Pro layout. Simulator, sheet and preview OK. Message names are unproven on this model: "
              "compare one bank with the Editor first. File mode: NOT available, programming sheet only.")
    return not problems


# ---------- preview (any model): planned changes as typed steps + simulator, never a backup file ----------
def describe_msg(m, bank_msg):
    if m["t"] == 0:
        return "empty"
    txt = decode_bank(m) if bank_msg else decode(m)
    if bank_msg:
        return f"{txt}, runs: {bank_when(m)}"
    return f"{txt}, action {ACTIONS.get(m['a'], m['a'])}, toggle position {SHOW_POS.get(m['tg'], m['tg'])}"


def preview(orig, edited, outname):
    _, a = load(orig)
    _, b = load(edited)
    if not model_of(a):
        sys.exit(f"REFUSED: {model_name(a)}. Preview supports MC4 Pro, MC6 Pro and MC8 Pro only. Write the plan by hand.")
    if a.get("deviceModel") != b.get("deviceModel"):
        sys.exit("REFUSED: the two files are from different models")
    shape = []
    shape_errors(a["data"], b["data"], "data", shape)
    if shape:
        for x in shape:
            print("BLOCKED", x)
        sys.exit("REFUSED: structure changed. Plans may only change values that already exist.")
    lines = [f"# Planned changes: {model_name(a)}", "",
             "Type these into the Morningstar Editor yourself, one bank at a time. Back up first.",
             "Nothing here has touched your controller.", ""]
    if a.get("deviceModel") not in DECODE_VERIFIED:
        lines += ["> Message names are decoded with rules proven on the MC6 Pro only. If a step doesn't match what the Editor offers, stop and ask.", ""]
    lines += [f"> {DAGGER} = message name read from other owners' published work, not hardware tested. Check it in the Editor before you type it.", ""]
    per = (model_of(a) or {"per_page": 6})["per_page"]

    def where(p):
        i = p["presetNum"]
        return f"Switch {SWITCHES[i] if i < 24 else i} (page {i // per + 1}, foot switch {SWITCHES[i % per]})"

    n = 0
    for bi, (ba, bb) in enumerate(zip(a["data"]["bankArray"], b["data"]["bankArray"])):
        steps = []
        for k in ("bankName", "backgroundColor", "textColor", "pageLimit"):
            if ba.get(k) != bb.get(k):
                steps.append(f"- Bank setting {k}: {ba.get(k)!r} -> {bb.get(k)!r}")
        for i, (x, y) in enumerate(zip(ba["bankMsgArray"], bb["bankMsgArray"])):
            if x != y:
                steps.append(f"- Bank message {i + 1}: {describe_msg(x, True)} -> **{describe_msg(y, True)}**")
        for pa, pb in zip(ba["presetArray"], bb["presetArray"]):
            for k in pa:
                if k != "msgArray" and pa[k] != pb[k]:
                    steps.append(f"- {where(pa)}, {k}: {pa[k]!r} -> **{pb[k]!r}**")
            for i, (x, y) in enumerate(zip(pa["msgArray"], pb["msgArray"])):
                if x != y:
                    new = "clear this message slot" if y["t"] == 0 else describe_msg(y, False)
                    steps.append(f"- {where(pa)}, message {i + 1}: {describe_msg(x, False)} -> **{new}**")
        pl = bb.get("pageLimit") or 0
        hidden = sorted({SWITCHES[p["presetNum"]] for p, q in zip(ba["presetArray"], bb["presetArray"])
                         if p != q and pl and p["presetNum"] // per + 1 > pl})
        if hidden:
            steps.append(f"- WARNING: switch(es) {', '.join(hidden)} sit past this bank's page limit ({pl}). "
                         "You can't reach them with the page switches. Fine only if something else triggers them (aux switch, Engage Preset).")
        if ba["expPresetArray"] != bb["expPresetArray"]:
            steps.append("- Expression settings changed: describe these by hand, the tool doesn't decode them")
        if steps:
            lines += [f"## Bank {bi + 1}: {bb['bankName']}", ""] + steps + [""]
            n += len(steps)
    if a["data"]["controller_settings"] != b["data"]["controller_settings"]:
        lines += ["## Controller settings changed", "- Describe these by hand. The tool doesn't decode them.", ""]
        n += 1
    if n == 0:
        sys.exit("No changes found.")
    import os
    for ext in (".md", ".html"):
        if os.path.exists(outname + ext):
            sys.exit(f"REFUSED: {outname + ext} already exists. Pick a new name.")
    open(outname + ".md", "w").write("\n".join(lines))
    sim(edited, outname + ".html", None, label="PREVIEW of planned changes (not on your controller yet)")
    print(f"wrote {outname}.md ({n} step(s)) and {outname}.html. No backup file was written.")


# ---------- simulator (read-only) ----------
# The simulator is viewer.html (the same page as the project's index.html) with the backup built in.
# One page for both, so the skill's simulator always matches the web page.
def sim(path, out, spec=None, label="simulator (read-only)"):
    _, d = load(path)
    import os
    viewer = os.path.join(os.path.dirname(os.path.abspath(__file__)), "viewer.html")
    page = open(viewer, encoding="utf-8").read()
    if page.count("<!--PRELOAD-->") != 1:
        sys.exit("REFUSED: viewer.html is missing its preload marker. Reinstall the skill.")
    start = bank_range(spec, len(d["data"]["bankArray"]))
    pre = {"label": f"{model_name(d)} {label}", "name": os.path.basename(path), "preview": label.startswith("PREVIEW"),
           "bank": (start[0] + 1) if spec and start else None, "backup": d}
    blob = compact(pre).replace("<", "\\u003c")  # keeps the data from ending the script tag
    page = page.replace("<!--PRELOAD-->", f'<script type="application/json" id="preload">{blob}</script>')
    open(out, "w", encoding="utf-8").write(page)
    print(f"wrote {out}: {len(d['data']['bankArray'])} banks, opens at bank {pre['bank'] or 1}. Read-only. It never writes a backup file.")


def main(argv):
    if argv[1:] == ["version"]:
        print(f"Morningstar rig builder v{VERSION}")
        return
    if len(argv) < 3:
        sys.exit(__doc__)
    cmd = argv[1]
    spec = argv[argv.index("--banks") + 1] if "--banks" in argv else None
    if cmd == "inspect":
        sys.exit(0 if inspect(argv[2]) else 1)
    if cmd == "preview":
        preview(argv[2], argv[3], argv[4])
        return
    if cmd == "verify":
        sys.exit(0 if verify(argv[2]) else 1)
    if cmd == "rehash":
        if len(argv) != 7 or argv[5] != "--firmware":
            sys.exit("usage: mcbackup.py rehash ORIGINAL.json EDITED.json OUT.json --firmware X.Y.Z")
        rehash(argv[2], argv[3], argv[4], argv[6])
    elif cmd == "diff":
        diff(argv[2], argv[3])
    elif cmd == "check":
        check(argv[2])
    elif cmd == "sheet":
        sheet(argv[2], spec)
    elif cmd == "sim":
        sim(argv[2], argv[3], spec)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
