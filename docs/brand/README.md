# The identity: Dōgubako in Kakishibu

The mark of fortran-toolchains, in the Sumi family's hand (the brushed marks, the carved seal and the AMR ground of
the other Fortran sites): **Dōgubako** 道具箱, a carpenter's open toolbox with five tools standing in it, one per
compiler vendor (the saw, the chisel, the hammer, the square and the ink line's reel). The one thing in colour is the
hammer's head, **Kakishibu** 柿渋, the persimmon tannin a wooden box is finished with; the seal, lower right, is in the
same colour.

| Role | Washi (light) | Night (dark) |
|---|---|---|
| ground | `#f3ede1` | `#0e1116` |
| ink | `#1d1b18` | `#e8ecf0` |
| accent (fills: the mark, the seal, the icons) | `#9f563a` | `#e39a6a` |
| text, links, buttons | `#8a4a30` (white on it) | `#e39a6a`, `#e8a57a` (dark text on it) |

Every text pair is at least 4.5:1 (WCAG AA); the generator prints the table and exits 1 if one is not.

## Regenerate

```bash
python3 docs/brand/dogubako.py      # needs numpy; the PNG favicons need rsvg-convert or ImageMagick
```

It writes `docs/public/` (the logos, the nav marks, the favicons, `icons/`). Every stroke is seeded: two runs write the
same bytes, so a change in `docs/public/` after a run is a change of the design. `brush.py` is the family's brush
engine, PENF's copy; the tokens in `docs/.vitepress/theme/custom.css` repeat the palette above.
