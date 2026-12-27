# HandyDoctor design

**Idea:** hospital signs. Navy boards, big plain words, and one arrow-shaped plate that says where to go.
Source of truth: `frontend/src/app.css`.

## Colour
| Use | Value |
|---|---|
| Boards, top bar, side bar | navy `#0d1526`, `#1a2740` |
| Main button, active tab | gold `#d4a017` |
| Page | `#f4f7ff` light, `#080d1a` dark |
| Text | `#0f172a` light, `#e8edf9` dark |

Five care levels, always with an icon and words: home `#41c795`, pharmacist `#a5d86e`, GP `#f3c13a`,
today `#f7923a`, 999 `#cf2a30`. Red is only for emergencies, errors and deleting. Don't use the level colours for decoration.

## Type
Atkinson Hyperlegible Next, made by the Braille Institute for easy reading. One family, weight makes the hierarchy.

## Parts
- **Sign:** the arrow plate. One per answer, always first.
- **Sheet:** slides up, follows the finger, resists at the top, closes with a flick. Focus returns to the button that opened it.
- **Get help now:** red, on every page, works offline.
- **Panel:** white or navy surface for grouped rows. No cards inside cards.

## Motion
Springs only for things you can drag. Everything else is a short fade. With reduced motion on, nothing slides.

## Words
Say what to do first, then why. Buttons name the action ("Check my symptoms"). No jargon, no exclamation marks.
