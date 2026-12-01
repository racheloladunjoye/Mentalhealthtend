# Tend — Brand & Design System

## Brand
- **Name:** Tend (see PRD for alternatives).
- **Idea:** care as a daily practice — small, steady, unhurried.
- **Voice:** warm, plain-spoken British English. Short sentences. Never clinical, never saccharine, never shaming. We say "patterns", not "causes"; "you checked in on 3 days", not "you missed 4".
- **Logo direction:** a single upright leaf in plum with a peach stem (`_macros.html → logo()`), set beside the wordmark in the serif face. Works at 16px as a favicon. A professional identity designer should refine the mark before launch.

## Colour — pastel purple
Pastel purple carries the brand on large surfaces and buttons; deep plum carries text and fine detail so everything stays readable (all text pairs pass WCAG AA; checked).

| Token | Light | Dark | Use |
|---|---|---|---|
| `--paper` | #f8f5fc | #17141d | Page background (soft lavender-white) |
| `--surface` | #fffdff | #1f1b27 | Cards |
| `--ink` | #2b2438 | #ede8f4 | Primary text (13.8:1) |
| `--muted` | #6b6378 | #a8a0b5 | Secondary text (5.3:1) |
| `--pastel` | #c9b6ef | #c7b3f2 | Primary buttons, selected chips, ticks, your chat bubbles |
| `--on-moss` | #2a1f40 | #211735 | Text on pastel (8.4:1) |
| `--moss-deep` | #e3d7f7 | #3a2f54 | Feature surfaces (check-in card, hero) |
| `--moss` | #6a4fa3 | #c7b3f2 | Plum accent: links, bars, chart line (6.0:1) |
| `--clay` / `--clay-soft` | #b8603f / #f5e3d8 | | Warm peach accent; crisis-help surfaces |
| `--m1…m5` | muted mauve → soft teal | | Mood scale — deliberately avoids red/"bad" signalling |

(Token names containing `moss` are historical and kept so nothing breaks; they now hold purple values.) No gradients beyond a subtle radial on the breathing orb. Dark mode follows the OS.

## Illustration
Original, drawn in code (`app/templates/_art.html`, colours `--art-*` in `app.css`), so it is crisp at any size, weighs almost nothing, needs no downloads or licences, and switches to a dusk palette in dark mode.
- **Style:** calm layered landscapes, botanical line work, simple celestial motifs. Flat pastel layers and soft shapes, with no faces, mascots or cartoon characters.
- **Scenes:** `hero` (landing and sign-in), `morning` / `afternoon` / `evening` (Today banner, chosen by time of day), one motif per toolkit category (ripples for breathing, stacked stones for grounding, a sprouting stem for mindfulness, moon and hills for sleep, overlapping circles for self-talk, calm waves for anxiety, a rising sun for emotional regulation), `sprout` (empty states), `constellation` (personality).
- **Rules:** always decorative (`aria-hidden`), so meaning lives in the text. Never place text over busy areas. Motion is limited to a slow sun "breath" that respects reduced-motion settings.

## Typography
- **Display:** system old-style serif stack (Iowan Old Style / Palatino / Georgia) — humane, bookish, calm.
- **UI/body:** system sans stack.
- No web-font requests: faster, and no third-party IP logging (a real GDPR consideration with hosted fonts).

## Components (all in `app/static/css/app.css`)
Cards (`card`, `card soft`, `card moss`), tiles, pills, buttons (`primary`, `ghost`, `quiet`, `light`, `danger`), chips (checkbox pills), option cards (radio), mood picker, range sliders, alerts, support box, chart, progress bars, week dots, goal tick, entry card, chat bubbles, composer, breathing orb, empty states.

## Principles
1. **One calm thing per screen region.** Generous spacing; hierarchy from type, not colour.
2. **Every screen has a next step.** Empty states teach and link onwards.
3. **Help is always one tap away.** "Need help now?" sits in the sidebar and mobile header on every page.
4. **Motion is gentle and optional.** 200–450 ms ease-out; `prefers-reduced-motion` disables it.
5. **Accessible by default.** Semantic HTML, labelled controls, visible focus, 44px targets, works without JavaScript for every core flow.
