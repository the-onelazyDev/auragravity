# Real MP4 Video Drop-In Guide for `/world`

Just drop any `.mp4` clip into `d:\auragravity\assets\world\` using these exact filenames, then `git push`.
`https://auragravity.in/world` **automatically detects and plays every `.mp4` full-screen** with real audio on unmute (`🔊`), and seamlessly falls back to the 3D `.jpg` for any scene you haven't uploaded yet!

## 1. Room & Action Clips (Drop into `assets/world/`)
| Target MP4 Filename | Start Frame (and End Frame) | Copy-Paste Motion Prompt (Kling / Veo 3 / Runway / Hailuo) |
|---|---|---|
| `entryway.mp4` | Start: `entryway.jpg` | Pixar 3D animation. The chubby brown husband bear scratches his head sheepishly, blinking and smiling shyly while the cream wife bear with the pink bow laughs warmly on the wooden bench, gesturing playfully with her paw. Natural fur motion, steady cinematic camera, warm hallway lighting. |
| `entryway-shirt.mp4` | Start: `entryway.jpg` → End: `entryway-shirt.jpg` | Pixar 3D comedy animation. The chubby brown husband bear playfully pulls his periwinkle blue polo shirt up over his head like a funny ghost hood, exposing his round fuzzy caramel belly and wiggling his arms while the cream wife bear with the pink bow leans back on the wooden bench laughing with amused side-eye. Smooth cinema motion. |
| `kitchen.mp4` | Start: `kitchen.jpg` | Pixar 3D comedy animation. Inside the warm wooden kitchen, steam rises from the metal kettle and chai mugs. The brown husband bear points dramatically in comedic shock at the almost-empty red noodle bowl with wide eyes and jaw dropping, while the cream wife bear with the pink bow twirls the last bite of noodles on her fork smiling innocently. |
| `livingroom.mp4` | Start: `livingroom.jpg` | Pixar 3D comedy animation. On the plush beige sofa behind the popcorn bowl, the chubby brown husband bear lunges playfully forward trying to grab the TV remote while the giggling cream wife bear with the pink bow pulls the remote high away out of his reach, kicking her feet happily. |
| `bedroom.mp4` | Start: `bedroom.jpg` | Pixar 3D comedy animation at night under warm bedside lamp light. The cream wife bear with the pink bow sleeps peacefully wrapped tightly in almost the entire fluffy cream duvet, letting out a cozy sigh, while the chubby brown husband bear sits shivering comically on the mattress edge clutching one tiny corner of the sheet looking defeated. |
| `balcony.mp4` | Start: `balcony.jpg` | Pixar 3D cozy animation at golden hour sunset. Fairy lights softly twinkle along the wooden railing and steam curls gently from two ceramic chai mugs. The brown husband bear and cream wife bear lean toward each other and gently clink their chai mugs together, smiling lovingly as a soft evening breeze sways the hanging ferns. |
| `house-exterior.mp4` | Start: `house-exterior.jpg` | Pixar 3D animation. Gentle breeze sways the green trees and bushes outside the two-story walnut-and-stone cottage while fluffy clouds drift slowly across the golden sky. Up on the fairy-lit wooden balcony, the brown husband bear and cream wife bear wave enthusiastically and smile down toward the camera. |

## 2. Daily Episode Custom Videos (Optional!)
Want a custom video for a specific calendar day of their journey? Just name it:
- `day-1.mp4` (Dec 29, 2026)
- `day-2.mp4` (Dec 30, 2026)
- `day-3.mp4` (Dec 31, 2026 — New Year's Eve!)
- `day-4.mp4` (Jan 1, 2027)
- ...and so on!

`/world` checks `day-<N>.mp4` **first** before falling back to the room `.mp4` or `.jpg`.

## Quick Tip for Fast Mobile Loading
Keep each 5s–8s MP4 around **2–6 MB** (`720p` H.264 `.mp4`, `-movflags +faststart`) so it starts playing instantly full-screen on 4G/5G phones.
