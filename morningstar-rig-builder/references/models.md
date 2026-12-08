# Supported models (from Morningstar's official user manuals, read 2026-12-07)

| | MC4 Pro | MC6 Pro | MC8 Pro |
|---|---|---|---|
| Foot switches | 4 (A-D) | 6 (A-F) | 8 (A-H) |
| Banks | 128 | 128 | 128 |
| Pages per bank x switches per page | 4 x 4 | 4 x 6 | 3 x 8 |
| Switch presets per bank | 16 | 24 | 24 |
| Expression presets per bank | 2 | 4 | 4 |
| Messages per preset | 32 | 32 | 32 |
| Bank up / bank down | B+D / A+C | B+C / A+B | C+D / A+B |
| Page up / page down | C+D / A+B | see manual | G+H / E+F |
| Omniports | 2 | 4 | 4 |
| Profiles | 8 | 8 | 8 |
| Device model ID in backup (`deviceModel`) | 9 | 6 | 8 |
| Manual | https://help.morningstar.io/en/article/mc4-pro-user-manual-1p5o2cp/ | https://help.morningstar.io/en/article/mc6-pro-user-manual-psevjy/ | https://help.morningstar.io/en/article/mc8-pro-user-manual-1yqqr1r/ |

All three: Editor at https://editor-mkii.morningstar.io/ (Chrome, Opera or Brave only), connect with the USB Device port, backup and restore on the Editor's Controller Backup tab. A full backup restore overwrites all controller data.

Device model IDs come from Morningstar's SysEx documentation. MC6 Pro = 6 is confirmed by a real backup. MC8 Pro = 8 and MC4 Pro = 9 are from the doc only until a real backup confirms them (`inspect` reports what the file says).

## What's proven per model
- **MC6 Pro:** file format, hash, message decoding and the behaviors in mc6pro-format.md, on firmware 3.14.0. New backup files allowed through the rehash gate.
- **MC8 Pro and MC4 Pro:** nothing proven yet. `inspect` checks whether a backup has the same layout as the MC6 Pro. If it does, the simulator, sheet and preview work, but message names are decoded with MC6 Pro rules: the user compares one bank with the Editor before trusting them. Programming sheet only. No backup files.

## How a model gets promoted (needs a volunteer, never assumed)
1. `inspect` passes on a real all-banks backup.
2. The user programs a few known messages in the Editor (one CC, one bank jump, one toggle), backs up, and the sheet matches the Editor exactly.
3. The behaviors in mc6pro-format.md are retested on that model's hardware.
4. A test restore of an unedited re-save, then a one-field edit, works on the hardware.
Only then may the maintainer add it to the code. A chat cannot promote a model.
