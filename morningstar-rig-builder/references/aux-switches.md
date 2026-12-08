# Aux switch library

Third-party aux switches for Morningstar MC Pro controllers. The web viewer (index.html / scripts/viewer.html) draws these. Anything not listed uses the generic template.

## Rule for adding a model
Add a model only with all of: the maker's product page, photos, and an owner who confirmed which button is aux switch 1, 2, 3 and so on (by pressing each one with the Editor's MIDI Monitor open). Requests come in through the viewer's "request your aux switch" form.

## Aux order with a resistor ladder
There is no fixed factory order. Morningstar's calibration guide has the user press each aux switch, read its value on the controller, and enter it as the Trigger Value of an aux switch slot. Whichever physical switch is entered in slot 1 is aux switch 1. So the viewer's on-screen numbering is a suggested order: calibrate in that order and the drawing matches the controller. TRS aux is different: Tip, Ring and Tip+Ring are fixed by the wiring.
Source: https://help.morningstar.io/en/article/calibrating-resistor-ladder-aux-switches-yv2i2o/

## What the viewer reads from a backup
- Resistor ladder aux: `controller_settings.data.resistor_ladder_aux.data[]`, one entry per switch: `switchNumber`, `triggerValue`, `f1` (function). Morningstar: up to 16 resistor ladder switches on Pro controllers, Omniport 1 only.
- `f1` 50 to 55 = run switch presets S to X (seen on Nate's MC6 Pro, firmware 3.14.0, hardware tested). Other `f1` values are not decoded: shown, not simulated.
- TRS aux (Tip, Ring, Tip+Ring per Omniport): set in `omniports`. Not decoded yet: layout only.

## Models
### PDLS3D 3+3 (3 footswitches, 3 arcade buttons)
- Shown in the viewer as: "PDLS3D 3+3 Button Aux Footswitch (+ Arcade Buttons)"
- Maker: PdLS 3D. Product page: https://pdls3d.myshopify.com/products/morningstar-mc6-pro-profile-matching-aux-switch-with-switchplate?variant=46617937445186 (the "MC6 Pro front DLX" option)
- Connection: resistor ladder on Omniport 1 (one TS cable), or TRS on two Omniports (maker's page)
- Button order (confirmed by Nate on his MC6 Pro, resistor ladder): footswitches left to right = aux 1 to 3, arcade buttons left to right = aux 4 to 6
- No manual or wiring info on the maker's page

### Pedalnetics (listed from the maker's pages, 2026-12-07. Button order NOT confirmed by an owner)
The viewer draws a top-view mockup of each from the maker's product photos (not to scale, positions approximate where the photos are unclear). MC8 Pro SideAux 4 and 6: from the maker's CAD drawings. MC8 Pro SideAux 3: same layout as the MC6 Pro SideAux 3 (per Nate). Side-mounted units (SideAux): the user picks left or right side. Left is the mirror image of the maker's right-side photos. Numbering on screen: back to front, and in each row the switch nearest the controller first, so numbers move with the side. Front bars: left to right. U-Aux 8: around the U. AUX 1 on screen = aux switch 1 in the controller settings. The real wiring order is not confirmed: users check each button with the Editor's MIDI Monitor.

| Model | Controller | Buttons | Wiring per maker's page | Page |
|---|---|---|---|---|
| MC4 Pro FrontAux3 Hybrid | MC4 Pro | 3 | not listed | https://pedalnetics.com/product/mc4-pro-frontaux3-hybrid-mc4-pro-frontaux3-hybrid/ |
| MC6 Pro SideAux 3 | MC6 Pro | 3 | Diode, Morningstar Resistor Ladder | https://pedalnetics.com/product/mc6-pro-sideaux-3-mc6-pro-sideaux-3/ |
| MC6 Pro Flat FrontAux 4 | MC6 Pro | 4 | Diode, Morningstar Resistor Ladder | https://pedalnetics.com/product/mc6-pro-flat-frontaux-4-mc6-pro-flat-frontaux-4/ |
| MC6 Pro SideAux 6 | MC6 Pro | 6 | Diode, Morningstar Resistor Ladder | https://pedalnetics.com/product/mc6-pro-sideaux-6-mc6-pro-sideaux-6/ |
| MC6 Pro CommandCenter Compact U-Aux 8 | MC6 Pro | 8 | Morningstar Resistor Ladder (one Omniport, expansion jack) | https://pedalnetics.com/product/mc6-pro-commandcenter-compact-u-aux-8/ |
| MC8 Pro SideAux 3 | MC8 Pro | 3 | Resistor ladder, TS cable to Omniport 1 | https://pedalnetics.com/product/mc8-pro-sideaux-3/ |
| MC8 Pro SideAux 4 | MC8 Pro | 4 | Resistor ladder, TS cable to Omniport 1 | https://pedalnetics.com/product/mc8-pro-sideaux-4/ |
| MC8 Pro SideAux 6 | MC8 Pro | 6 | Resistor ladder, TS cable to Omniport 1 | https://pedalnetics.com/product/mc8-pro-sideaux-6/ |
| MC8 Pro SideAux 8 | MC8 Pro | 8 | Resistor ladder, TS cable to Omniport 1 | https://pedalnetics.com/product/mc8-pro-sideaux-8/ |
| MC8 Pro Angled FrontAux 4 | MC8 Pro | 4 | Resistor ladder | https://pedalnetics.com/product/mc8-pro-angled-frontaux-4-mc8-pro-angled-frontaux-4/ |
