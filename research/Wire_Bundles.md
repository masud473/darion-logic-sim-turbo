# Wire bundles: design for later

Built and tested on 2026-12-26, then taken out because it was too much to learn at once. The working code is in `scratch/2026-12-26-wire-bundles/with-bundles/` (only on this machine, not in git).

## The idea

Select some wires and press `B`. They meet at a point, run as one line, and split again near their pins.

```
A0 ──┐              ┌── B0
A1 ──┤      4       ├── B1
A2 ──┼══════/═══════┼── B2
A3 ──┘              └── B3
```

**A bundle is only a picture.** Each wire keeps its own signal and its own two pins. So there is no splitter, no bit order to set, and no change in the engine. Logisim's splitter has to be told which bit goes where; here each wire already knows.

## How it looks and works

- A double line, 6 units wide (a wire is 3), the same for 4 or 32 wires. A slash and the number of wires, as in schematics.
- One neutral colour, because the wires inside can be on and off at the same time.
- Click the double line: selects all its wires. Click an end: selects one wire and lights it up at both ends.
- `B` on wires that are already in one bundle takes them out.

## How to build it

Each step can be tested before the next one.

1. **The list.** A bundle remembers its branches as input pin -> wire. An input pin has only one wire, so the pin says which branch is meant. A branch counts only while the pin still has that same wire. Deleting and undo then work without extra code.
2. **Two points.** *Meet* lies a little in front of the outputs, *split* a little before the inputs (`meeting_points`). Leave a third of the gap for the shared part when the gates are close.
3. **The paths.** Each wire goes output -> meet -> shared middle -> split -> input, using the normal `route()` for each part.
4. **Overlap.** `LineMap` keeps signals off each other's lines. Wires of one bundle must be allowed to share, so it needs a list of owners that don't count.
5. **Drawing.** Cut all paths into pieces. Where two or more wires share a piece, draw the double line on top (`shared_pieces`).
6. **Undo and saving.** One undo command that moves branches in or out. In the project file, each input pin gets a bundle number, like its wire number. Old files have none and still open.

## Traps found while building

- When one gate moves, all wires of its bundle move. Update them together before drawing, or they lag one frame behind.
- A click can arrive right after a wire was cut, before the bundle is updated. Update it first.
- A bundle needs two different outputs. Branches of one output share a line already.

## Open

- Moving the two points by hand. In the JK counter, the bundle into the AND gate took a long way round.
- Multi-bit inputs with numbered points, and connecting a whole group in one drag. Match by number, not by position, so a flipped part can't reverse the bits.
