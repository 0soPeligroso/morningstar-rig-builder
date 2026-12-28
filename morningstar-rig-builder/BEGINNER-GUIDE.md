# Beginner guide: program a Morningstar MC4 Pro, MC6 Pro or MC8 Pro with Claude

No MIDI, Morningstar or Claude experience needed. Do the parts in order. Don't skip the checks.

Read the disclaimer in README.md first. You are responsible for your gear.

## What you get, honestly
- **A plan built from your pedals' manuals**, with the page number for every MIDI number.
- **A simulator**: a web page that looks like your controller. Click a switch and it shows what messages that switch would send. It's a preview only. It doesn't send MIDI and doesn't know how your pedals react.
- **A preview of each change before you make it**: Claude shows the new layout in the simulator plus a step list. You type the steps into the Morningstar Editor yourself.
- **MC6 Pro on firmware 3.14.0 only**: Claude can also make a ready-to-restore file. MC8 Pro and MC4 Pro always use typed steps. Their file format hasn't been proven yet, and guessing could wreck your settings.

## Words you'll see
- **MIDI**: the language your controller uses to tell pedals what to do.
- **MIDI channel (1-16)**: like a radio channel. Each pedal listens on one. Two pedals on one channel both react.
- **CC (Control Change)**: a message like "turn delay on". A number plus a value (0-127).
- **PC (Program Change)**: a message that recalls a saved preset on a pedal.
- **Preset**: what one switch does. **Page**: one screen of presets. **Bank**: a set of pages. **Toggle**: a switch that alternates between two states.
- **Backup**: a .json file holding everything on your controller. **Restore**: loading a backup onto the controller. It replaces what's there.

## Your controller at a glance (from Morningstar's manuals)
| | MC4 Pro | MC6 Pro | MC8 Pro |
|---|---|---|---|
| Foot switches | 4 (A-D) | 6 (A-F) | 8 (A-H) |
| Pages per bank | 4 | 4 | 3 |
| Bank up / down | B+D / A+C | B+C / A+B | C+D / A+B |
| Manual | [MC4 Pro](https://help.morningstar.io/en/article/mc4-pro-user-manual-1p5o2cp/) | [MC6 Pro](https://help.morningstar.io/en/article/mc6-pro-user-manual-psevjy/) | [MC8 Pro](https://help.morningstar.io/en/article/mc8-pro-user-manual-1yqqr1r/) |

## Part 0. What you need
- Your controller and its USB cable
- A computer with Google Chrome, Opera or Brave (the Editor supports only these)
- A Claude account (free works) at https://claude.ai
- The manual for every pedal you want to control (PDF or the maker's web page)

## Part 1. Set up Claude (once)
1. Sign in at https://claude.ai.
2. Open Settings, then Capabilities. Turn on **Create and edit files** (older layout: "Code execution and file creation").
   - Check: the switch shows on.
3. Download morningstar-rig-builder.zip. Don't unzip it.
4. Go to Customize, then Skills. Click **+**, then **+ Create skill**, then **Upload a skill**. Pick the ZIP.
   - Check: "morningstar-rig-builder" is in your skills list with its switch on.
   - Anthropic advises installing skills only from sources you trust. This one is plain text plus one Python script (scripts/mcbackup.py). The script only reads and writes files in Claude's workspace and never connects to the internet. You can open it and read it.
- Help: https://support.claude.com/en/articles/12512180-use-skills-in-claude

## Part 2. Connect to the Morningstar Editor
1. Plug the USB cable into the controller's **USB Device** port (not USB Host) and into your computer.
2. In Chrome, Opera or Brave, open https://editor-mkii.morningstar.io/
3. If the browser asks to allow MIDI access, allow it.
   - Check: the Editor shows your controller connected.
   - Not connecting? https://help.morningstar.io/en/article/editor-connection-troubleshooting-ohtgf5/ . Usual fixes: right port, close other music apps, restart the browser, then the computer.
4. Find your firmware version (digits like 3.14.0). Morningstar's manuals don't say where it's shown. Look at the controller's screen as it powers on and at the Editor's Firmware Update tab. Can't find it? Tell Claude "unknown". You'll get typed steps instead of a restore file. That avoids file restores, but every change still needs testing.
   - Don't update firmware for this project.

## Part 3. Back up (every session, before anything else)
1. In the Editor, open the **Controller Backup** tab and back up **all banks** (not just the current bank). Your browser saves a .json file.
2. Make a folder named with today's date, for example `MC backup 2026-12-07`, and move the file there.
3. Never edit or rename this file. It's your way back.
   - Check: the file is several megabytes (an MC6 Pro all-banks backup is about 11 MB). A tiny file means something went wrong. Back up again.

## Part 4. First chat
1. Start a new chat (not inside a Project).
2. Attach a copy of your backup and your pedal manuals.
3. Paste this, filled in:

```
Use the Morningstar rig builder skill. I'm new to MIDI.
Controller: [MC4 Pro / MC6 Pro / MC8 Pro]
Firmware: [exact digits, or "unknown"]
Browser and computer: [for example Chrome on Windows]
What I want: [in your own words]
Pedals in signal order: [exact model names]
Before you build anything, list your assumptions and questions.
Only use numbers from the manuals I attached or the makers' official sites, with page numbers.
```

4. Answer Claude's questions.
5. **MC8 Pro and MC4 Pro only:** Claude asks you to compare bank 1 in the Editor with its sheet. Do it carefully. If anything differs, the tool can't read your model reliably and Claude switches to hand-written plans.

## Part 5. Make changes (the preview loop)
1. Tell Claude what you want changed, in plain words. Example: "Bank 2, switch C: turn my delay on and off."
2. Claude restates it. Reply "yes" only if it's right.
3. Claude gives you two files:
   - **plan_vN.html**: the simulator with your change. Open it, pick the bank, press the switch, and read what it does. Show MIDI has the exact messages. To try your own change first, load your backup in the web viewer, tap a switch name on its screen, choose Edit, and test it there. Setup, then Change list, has the steps to type.
   - **plan_vN.md**: the exact steps to type into the Editor.
4. Not right? Say what's wrong and repeat. Nothing has touched your controller yet.
5. Right? Type the steps into the Editor, one bank at a time, and save.
6. Next session, back up again (Part 3) and attach the new backup. Claude always works from your newest backup.

**MC6 Pro on firmware 3.14.0:** Claude can give you a restore file instead of steps:
1. Read Claude's change list. Reply "approved" only if every line is something you asked for.
2. Back up again first (Part 3).
3. In the Editor's Controller Backup tab, use the restore option and pick Claude's file (its name ends in a version like `_v1.json`). If the screen doesn't match what you expect, stop and send Claude a screenshot.
4. Don't unplug or close the tab until it's finished.

## Part 6. Test
1. In the Editor, open the MIDI Monitor: https://help.morningstar.io/en/article/midi-monitor-monitoring-your-midi-messages-bga9ps/
   - It shows messages sent over USB only, and keeps the last 100. Don't clear it unless Claude asks.
2. Press each changed switch. Compare the monitor with what the simulator showed. Take a screenshot.
3. Send the screenshots to Claude. It compares every line.
4. Then test with your pedals connected, at low volume.

## Part 7. If something goes wrong
In order. Stop when it's fixed.
1. Don't factory reset and don't update firmware. A factory reset wipes your banks.
2. Typed a step wrong? Fix it in the Editor, or restore your untouched backup from Part 3.
3. Restore failed or shows an error code? Close other apps that use MIDI, quit and reopen the browser, restart the computer, then restore your original again. Other Morningstar users have reported this fixed similar errors. Not guaranteed.
4. Still stuck: email help@morningstarfx.com with your model, firmware version, the exact error and a screenshot. Attach your original backup.

## Official links
- Editor manual: https://help.morningstar.io/en/article/morningstar-editor-user-manual-81kpjn/
- Editor connection troubleshooting: https://help.morningstar.io/en/article/editor-connection-troubleshooting-ohtgf5/
- MIDI Monitor: https://help.morningstar.io/en/article/midi-monitor-monitoring-your-midi-messages-bga9ps/
- Claude skills: https://support.claude.com/en/articles/12512180-use-skills-in-claude
- Claude file creation setting: https://support.claude.com/en/articles/12111783-create-and-edit-files-with-claude
