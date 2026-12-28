# Morningstar rig builder (Claude skill)

Version 4.2, December 27, 2026. The viewer shows the same number beside its title.

A free Claude skill for planning, simulating and programming a Morningstar MC4 Pro, MC6 Pro or MC8 Pro with Claude. By Nate, The Lead-In.

## Disclaimer
This shows what I did on my own gear. It's general information shared for free, not professional advice. I'm not an expert. I'm not affiliated with, endorsed by or sponsored by Morningstar Engineering or Anthropic. Morningstar and Claude are their owners' trademarks. Claude makes mistakes, and so do I. Nothing here is guaranteed to work on your setup. A restore overwrites everything on your controller, so back up first. Check all power, wiring and settings against your gear's own manuals before you connect anything. You use any of this at your own risk, and I'm not responsible for lost settings, damaged gear or anything else that results. I don't offer support or program controllers for others.

## What it does
- **MC4 Pro, MC6 Pro, MC8 Pro:** plans your layout from your pedals' manuals, builds a simulator from your own backup, and previews every change (simulator plus typed steps) before you touch the controller. You type the steps into the Morningstar Editor yourself.
- **MC6 Pro on firmware 3.14.0 only:** can also build a restore file, through a script that refuses anything outside a short allowed list.
- **MC8 Pro and MC4 Pro:** typed steps only. Their backup format hasn't been proven on hardware yet. The skill checks your file's layout and has you compare one bank with the Editor before trusting anything.
- Tested on one MC6 Pro (3.14.0, a pre-release). The MC8 Pro and MC4 Pro code paths were tested on synthetic files only.

## Install and use
Follow BEGINNER-GUIDE.md. Short version:
1. In Claude, Settings, then Capabilities: turn on "Create and edit files".
2. Customize, then Skills, then +, Create skill, Upload a skill: pick this ZIP.
3. Back up all banks in the Morningstar Editor. Keep the original untouched.
4. New chat: "Use the Morningstar rig builder skill." Attach a copy of the backup and your pedal manuals.

## Files
- SKILL.md: instructions Claude follows
- BEGINNER-GUIDE.md: step by step for you
- references/models.md: the three models, from Morningstar's manuals
- references/mc6pro-format.md: what's proven about the MC6 Pro file
- scripts/mcbackup.py: inspect, verify, check, sheet, sim, preview, diff, rehash. Python standard library only, no network.
- scripts/viewer.html: the simulator page (same as the web viewer), with a demo rig. Four tabs: Play (press switches, see what each one does, edit them on the page and get a list of steps to type into the Editor), Check (gig check, compare two backups), Gig (rehearsal, printable stage sheet) and Setup (plain names for 12 pedals, aux switch, colors, programming sheet, help from Claude). `sim` and `preview` copy it with your backup built in.
- references/aux-switches.md: the aux switch library the viewer draws, and the rule for adding models.

- LICENSE-APACHE-2.0.txt: license for the OpenMIDI facts below.

MIT license. See LICENSE.

Some pedal facts in scripts/viewer.html use OpenMIDI by Morningstar Engineering and contributors, Apache License 2.0, https://github.com/Morningstar-Engineering/openmidi, commit 76a65f4. Names were reworded. Pedal names are their makers' trademarks.
