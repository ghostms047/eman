# Face engine: reference analysis

Status: analysis only. No renderer exists yet. Do not redraw or restyle the art.

## References received (to be uploaded to assets/faces/reference/)

| Owner's file | Content |
|---|---|
| 1000031902.jpg (266x223) | green smirk face |
| 1000031907.jpg (266x223) | red angry eyes with gradient, small outlined mouth |
| 1000031909.png (1536x1024) | sheet of 20 expressions, 4 rows x 5 columns |

## Sheet catalogue

Names are proposals for the owner to confirm. Colours are sampled, approximate.

| Pos | Proposed name | Colour | Eyes | Mouth | Extra |
|---|---|---|---|---|---|
| 1-1 | neutral | #0AFBA7 | capsule | smirk | |
| 1-2 | happy | #09FBA9 | upward arcs | open smile | |
| 1-3 | wink | #09FBA7 | capsule + chevron | smirk | |
| 1-4 | surprised | #09FBA6 | capsule | round | |
| 1-5 | blank | #09FBA7 | capsule | flat bar | |
| 2-1 | sad | #20D3FB | capsule | frown | |
| 2-2 | crying | #23C7FC | capsule | frown | tear streams |
| 2-3 | angry | #FC0530 | slanted | frown | |
| 2-4 | love | #FA3889 | hearts | smile | |
| 2-5 | shy | #1DF58D | capsule | smile | pink blush lines |
| 3-1 | cool | #5C6AFB | half domes | smile | pixel glasses |
| 3-2 | sleeping | #5C6CFB | closed shapes | round | "zZ" |
| 3-3 | confused | #FDE93D | round capsule | tilted | "?" |
| 3-4 | alert | #E4F144 | round capsule | wide frown | "!!" |
| 3-5 | nervous | #21E8F9 | uneven | tilted | sweat drop |
| 4-1 | mischievous | #FD0703 | slanted capsule | wavy smirk | horns |
| 4-2 | upset | #663EC6 | flattened top | frown | |
| 4-3 | idle_white | #DEDDDE | capsule | tilted | |
| 4-4 | starstruck | #FDE32E | stars | smile | |
| 4-5 | dizzy | #53E465 | crosses | wavy | |

## Consequences for the design

- No pupils or separate eyebrows. Gaze moves whole eyes; brow-like looks are
  part of each eye shape.
- Colour belongs to the expression, so transitions must interpolate colour.
- Layers: eye_left, eye_right, mouth, any number of effects (tears, blush,
  glasses, symbols, horns). Eyelid masks are optional, for blinking.
- Expressions are data: one entry per expression naming its layers, positions,
  colour and transition timing. No list is hard-coded.
- Different shapes cannot morph by transforms alone: cross-fade with
  squash/stretch, or the owner also supplies SVG outlines.

## Measured geometry of the green smirk (266x223, about +/-1 px)

| Element | x | y | size |
|---|---|---|---|
| Left eye | 18-122 | 41-110 | 105x70 |
| Right eye | 146-250 | 41-110 | 105x70 |
| Mouth | 105-207 | 129-185 | 103x57 |

Foreground about #00FF91 on #000000. This differs slightly from the sheet's green.

## PNG delivery format

- Transparent background, one element per file, same canvas size for all.
- Native display resolution or higher.
- Persian lip-sync mouths (proposed minimum): closed, small, open, wide, rounded,
  in a form that can be tinted to the expression colour.

## Open questions for the owner

1. The red 266x223 face uses a gradient and an outlined mouth; the sheet's red
   faces are flat. Which style is final?
2. Is the canvas 266x223 the real display resolution?
