# Deny Everything: The Cat on the Keyboard

[![make.fun](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
[![rank](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/kampungamanah/cat-keyboard-b25/rank.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
[![reward](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/kampungamanah/cat-keyboard-b25/reward.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)

One-frame picture entry for the make.fun bounty "Deny Everything: The Cat
on the Keyboard". The program draws a single 1024x1024 PNG: a big orange
cat sitting on a keyboard, caught mid-crime, denying everything while
the evidence collapses around it.

## The gag

The cat is the defendant and its alibi fails on specifics. One paw is
raised in a "no no" wave and the speech bubble insists **"I WAS
ASLEEP."** — but the glowing screen behind it reads **EMAIL SENT
03:47 AM** over two huge lines of keyboard gibberish
(`ASDFGHJKL;;;;` / `QWERTYUIOP!!!!`), a red **SENT TO BOSS** stamp
marks where the gibberish went, paw prints trail across the desk to
the keyboard, and the cat's other paw is still planted on the big
yellow **ENTER** key. The twist: its striped tail is pressing ENTER
a second time under a **SENT AGAIN!** burst, with keycaps flying off
the board. The face carries the denial — huge glossy eyes slid
up toward the viewer, raised worried brows, a small flat wavy mouth.

## Drafts considered

Seven angles were drafted against the benchmark (denial undercut by
concrete evidence — timestamps, paw prints, a sent email — plus a
final twist):

1. Cat defendant with a collapsing alibi: "I WAS ASLEEP" against a
   03:47 sent stamp, paw prints, and a paw still on ENTER. *(chosen)*
2. Cat pointing one paw at an empty chair, blaming nobody.
3. Cat in tiny lawyer glasses saying "OBJECTION".
4. Cat holding a "NOT ME" sign that is itself typed gibberish.
5. Halo cat whose devil tail types behind its back.
6. Both front paws raised in surrender while the cat's bottom
   types the message.
7. Cat frozen mid-lick, screen showing the message already sent
   to the boss.

Draft 1 won because every piece of evidence is a large, countable
visual (timestamp, stamp, prints, ENTER key) that reads at thumbnail
size, and the tail pressing ENTER again gives the frame a second
beat without needing a caption.

## How it is built

`main.py` is pure Python 3 standard library — no Pillow, no network,
no randomness. A small original rasterizer (rectangles, ellipses,
polygons, thick lines, arcs and a hand-built 5x7 bitmap font) draws
the scene at 2x supersampling; the result is box-downsampled to
1024x1024 and encoded as a PNG with `zlib`. Output is byte-identical
on every run.

Before writing the file, the program self-checks its own output:
PNG signature, exact 1024x1024 dimensions, the 1 MiB size cap,
deterministic re-encoding, and pixel-count checks that the cat's
face, the screen gibberish and the yellow ENTER key actually
rendered at readable size. Any failure exits non-zero with a
`FAIL:` line instead of writing a broken entry.

## Run

```sh
python3 -P -s main.py
```

Writes `/output/entry.png` (or `./entry.png` when `/output` does not
exist) and prints PASS lines with the byte count and sha256.

## License

MIT — see `LICENSE`.
