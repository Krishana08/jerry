# Rig data format (`rigdata.ts`)

All coordinates are **design-sheet pixels** (absolute). `o` = feet centre; the engine re-bases to it and scales by `K * s`.

| field | meaning |
|---|---|
| `o`, `H`, `sw` | origin (feet centre), height, stroke width |
| `out: [x,y,j?][]` | continuous head+body outline; `j` = jaw weight (0 skull … 1 lower jaw) |
| `neck: [y0,y1]`, `pivot` | head-weight blend band and head rotation pivot |
| `tail: [x,y,halfWidth][]`, `tip` | tail spine; `tailU/tailL` optional exact upper/lower edges; `tailMaskY` hides body line at the root |
| `spikes: {t,b,w}[]` | back spikes (tip, base, width) |
| `legs[]` | `cx, tw, heel, toe, top, fh, toes[], tr` |
| `arms[]` | `[far, near]`: shoulder `s`, segment `len`, widths `w`, hand radius `hr` (mitten hand) |
| `belly`, `band/bandPoly`, `spots` | belly patch, stripe band, spots `[x,y,r]` |
| `eyes[]` | `[far, near]`: centre/radii, pupil centre/radii, `clipY` for lids |
| `cheek`, `nostrils`, `nose`, `ring` | face details & accessories |

## Pose (all optional, `{}` = design rest pose)
`lean sq hipY` · `headRot headDx headDy` · `armN armF: [upperDeg, foreBend]` · `walk walkAmt legN legF` · `tail tailAmp` · `eyeOpen lookX lookY happyEyes pupil` · `browUp browTilt` (drives eyelids if the design has no brows) · `mOpen mWide mRound smile blush`.
