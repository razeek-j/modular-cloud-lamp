# BOREALIS — one aurora on the ceiling

A semi-flush ceiling light made of **one continuous glowing ribbon**, about 1.53 × 0.80 m, with no centre and no circle. A real auroral arc is a single curtain that folds, and this ribbon does the same:
- it opens with a curl at one corner and sweeps across the top;
- it throws an **S-fold**;
- it turns at the far side, runs back through the middle, pleats deep and runs out along the bottom.

One ribbon means **one neon strip** in the hem, **one** in the crown, **one** plywood rail and **one** ceiling cable. Nothing is joined, bridged or boxed.

**Where the wow comes from**

- **It lights like a real aurora.** The ribbon is a hollow fin, 12.4 mm thick. A neon strip lies in its closed hem and shines up, and a second neon strip at the ceiling shines down. Like a real aurora, the ribbon is brightest at its lower border, and the glow fades and mixes as it rises.
- **Lithophane rays.** The skins are 2.2 mm thick, and 202 vertical rays are carved into them down to 0.8 mm. When lit, the rays show as streaks that bunch, spread and fade, the way aurora rays do. With the lamp off they disappear.
- **Aurora mode.** With RGB neon, the hem runs oxygen green and the crown nitrogen violet, the same layering as the real sky. In warm white it is a calm sculptural light.
- **Folds you see from a low room.** The depth swells from 40 mm at the ends to 172 mm in the fold and the pleat, so the low side views show overlapping layers of light. There are no posts and no legs.
- **The power is inside the design.** The driver lies inside the plywood rail, in a straight stretch through the middle, and the ceiling cable drops straight into it. From below and from the side there is nothing to see except the ribbon.

Renders are in `renders/`. They are physically lit Cycles renders: the neon strips are the only lamps, and the PETG absorbs light with thickness, so the brighter rays come from thinner material, not from painting.

| view | file |
|---|---|
| from below (orthographic) | `renders/below.png`, `renders/below_aurora.png` |
| low side, eye 0.45 m below the ceiling, 2.6 m away | `renders/side_low_045.png`, `renders/side_low_045_aurora.png` |
| low end view, eye 0.35 m below | `renders/side_low_035_end.png` |
| low side, eye 0.60 m below | `renders/side_low_060.png` |
| 3/4 hero | `renders/hero.png`, `renders/hero_aurora.png` |

## Construction

```
 ceiling ──────────────────────────────────────────────────────
 ┌ rail, top layer 18 mm ┐  driver pocket (middle stretch) + 24 V groove
 ├ rail, bottom layer 9 mm ┤  crown neon in a routed groove, emits ↓
 ═══╤═══════════════╤═══   ← 30 mm flange, 3.5 × 10 screws into the 9 mm layer
    │ ░ 2.2 skin  ░ │      8 mm cavity
    │ ░ rays 0.8  ░ │      (light mixes in the cavity)
    │  [hem neon ↑] │      6 × 12 side-bend neon on the hem floor
    └───────────────┘      closed hem 1.6 mm
```

* **Ribbon:** 2.2 mm skins, an 8 mm cavity and a closed 1.6 mm hem, opening at the top into a 30 × 2.4 mm flange. Both ends are closed with 6 mm walls.
* **Path:** 5.23 m long. Tightest plan bend 76 mm (the S-fold lobes are drawn as 85–90 mm circle arcs so the neon can follow). Wherever the ribbon passes itself, the gap is at least 139 mm.
* **Seams:** a 14 mm half-lap, with the skins and hem split in halves so the wall thickness stays constant. Each seam is nudged to sit midway between two rays.
* **Rail:** one continuous rail, 56 mm wide, cut along the ribbon as two glued plywood layers (18 mm on top, 9 mm below). It is 27 mm thick all the way round and painted the ceiling colour.

## Power: one ceiling cable, built into the rail

Your ceiling has one cable and no void. So the power lives inside the rail.

```
 ceiling cable (L, N, E + spare cores) ── drops straight down
        ▼
 ┌─ pocket 400 × 34 mm through the 18 mm top layer (straight middle stretch) ─┐
 │  slim class II 24 V driver   L/N → driver terminals (its own cord clamp)    │
 │  E + spare cores: each capped in a lever connector, never cut short         │
 └────────────┬───────────────────────────────────────────────────────────────┘
              │ 24 V, 2-core 0.75 mm², in a 10 × 5 mm groove in the rail's top face
              ▼  2.1 m along the rail
   Ø12 hole at the ribbon's end ─► hem neon ∥ crown neon (each ONE run, 5.2 m)
```

* **Driver pocket:** sits where the ribbon runs straight through the middle (a driver is straight, so this stretch is straight to within 2.5 mm over 400 mm). It goes through the 18 mm top layer only. The 9 mm layer underneath stays whole, so the crown neon runs on unbroken below it and nothing changes from below.
* **Placing the lamp:** the ceiling cable must come down **inside the pocket**. That puts the cable about 21 cm from the lamp's visual centre, along the middle run. Before you cut anything, print `print/templates/rail_top_18mm.svg` at 1:1, hold it up with the pocket over the cable, and turn it until the ribbon runs the way you want.
* **Feed:** 24 V runs in the top-face groove from the pocket to the ribbon's end, then down a Ø12 hole into the cavity. There it feeds one hem neon and one crown neon in parallel. **Cut both neons so the lead is at the ribbon's end.**
* **Screws:** the flange screws are 3.5 × 10 mm and bite only into the 9 mm bottom layer, so they can never reach the driver or the groove.
* **Mains safety:** only the driver touches mains. Have an **electrician** identify the live core (the extra red and blue cores may be a second switched line), make the connection and test it. Everything after the driver is 24 V SELV.

## Print plan — Snapmaker U1 (270 mm bed)

| | |
|---|---|
| Parts | 17 ribbon panels R01–R17, plus the T1 test coupon |
| Orientation | **flange flat on the bed, hem up**. No supports: the hem is an 8 mm bridge. |
| Material | milky / translucent PETG, one colour for every part so the rays match |
| Settings | 0.4 nozzle, 0.2 mm layers, 4 walls (the 2.2 mm skin is solid perimeters, which keeps the rays crisp), 100 % infill, ironing off, brim off (the flange gives the grip) |
| Mass | ≈ 3.6 kg PETG (2847 cm³) |
| Time | ≈ 88 h in total, ≈ 2–8 h per panel. **Estimate** from volume at 9 mm³/s; not sliced, because the Orca CLI crashes on process profiles. |
| Files | `print/panels/R*.stl`, `print/test/T1_coupon.stl`, `data/parts.json` (sizes, mass and hours per part), `data/checks.txt` |

Every STL is watertight, has outward normals and fits within 246 × 246 × 173 mm. `scripts/export_print.py` checks all of this again whenever you rerun it.

### Order

1. **T1 coupon first.** It is a 150 mm closed piece at the ribbon's deepest point. Put 150 mm of each neon in it, run it at full power for 1 h, and check:
   (a) the ray contrast;
   (b) the skin temperature, which must stay below 50 °C;
   (c) whether the neon dots or the hem glow are acceptable.
2. Print R01 + R02 and dry-fit the lap.
3. Print the rest.

## Non-printed parts

| part | spec |
|---|---|
| Neon (hem) | 6 × 12 mm **side-bend** silicone neon, 24 V, bend radius ≤ 70 mm, light from the narrow face. **One run of 5.20 m.** Buy a reel rated for at least 5.2 m fed from one end. Use about 4.8 W/m or less, so the two runs together stay under 50 W and the T1 heat test passes. Warm white 2700 K, or RGB(W) for aurora mode. |
| Neon (crown) | the same strip, one run of 5.20 m. It lies in a **6.5 × 4 mm groove routed along the rail's centreline**, on the underside of the 9 mm layer, fixed with silicone adhesive and emitting down. |
| Rail | Two layers cut from the same outline, about 1.53 × 0.80 m each, from 2440 × 1220 sheets. Templates are 1:1 in `print/templates/`.<br>• `rail_top_18mm.svg` is the ceiling side: outline, driver pocket, orange 24 V groove (10 × 5 mm), blue Ø12 feed hole and green ceiling fixings.<br>• `rail_bottom_9mm.svg` is the curtain side (mirrored): crown-neon groove, red flange pilot holes (2 mm), countersinks and feed hole.<br>Glue the two layers together and paint the rail the ceiling colour. It weighs about 4.8 kg. |
| Driver | **One slim class II LED driver, 24 V constant voltage, 60 W**, at most 320 × 30 × 18 mm. It must be double-insulated, rated for independent use, with integral terminal covers and a cord clamp, and marked for mounting on wood or furniture. Examples of this size class: Dehner 60W-MM, TT Electronics 60 W slim (304.6 × 30 × 16.7) and Syndeo 24V 60W slimline (320 × 30 × 18). **Check the datasheet before cutting the pocket.** Choose a TRIAC-dimmable version if your wall switch is a dimmer. |
| Aurora mode | Use RGB neon, two 4-core flat cables in the groove and a slim 24 V RGB controller in line with the driver. The pocket's 80 mm of spare length suits a controller up to about 75 mm long. Otherwise lengthen `POCKET_L` in `scripts/wiring.py`, but the middle run must stay straight over the new length. |
| Screws | 88 × 3.5 × 10 mm white pan-head wood screws for the flanges, and 25 × 5 × 60 mm countersunk screws in plugs suited to your ceiling (concrete: 6 mm nylon plugs) for the rail. |

## Assembly

1. Cut both rail layers. Rout the 24 V groove into the top face of the 18 mm layer, and the crown-neon groove into the underside of the 9 mm layer. Cut the pocket through the 18 mm layer only. Glue the layers together, then drill the feed hole, the pilot holes and the countersunk ceiling fixings.
2. Glue the crown neon into its groove. Lay the 24 V cable in the top groove, from the pocket to the feed hole, and join it to the hem and crown leads there. Leave about 300 mm of hem lead hanging.
3. With the rail held up to the ceiling, the cable's slack and the driver go into the pocket. The electrician connects the driver (L/N) and caps the spare cores. Then screw the rail up through the 25 fixings, and fill and paint it.
4. Work along the ribbon from R01. Lay the hem neon into each panel's hem, push the panel up so the crown neon slides into the cavity top, and screw the flange. Each panel's **socket** closes over the previous panel's **tongue**.
   * Dry fit first. A drop of clear epoxy in each lap is optional; leave it out if you want to be able to service the neon.
5. To service the neon, unscrew panels back to the one you need; everything comes off downward. The driver sits above the rail, so changing it means taking the rail down. Slim drivers are rated for about 50 000 h.

## Regenerating

```bash
.venv/bin/python scripts/borealis_design.py      # length, depth range, min bend radius
.venv/bin/python scripts/wiring.py               # driver pocket and 24 V feed
.venv/bin/python scripts/export_print.py         # STLs, rail templates, checks
.venv/bin/python scripts/plot_plan.py out.png    # plan coloured by bend radius
/Applications/Blender.app/Contents/MacOS/Blender -b -P scripts/blender_scene.py -- --save
/Applications/Blender.app/Contents/MacOS/Blender -b -P scripts/blender_scene.py -- --colour aurora --views hero,side_low_045,below
```

The design lives in `scripts/borealis_design.py`, under `BANDS["R"]`: the plan points and the depth profile, both placed by hand. If you edit the middle run, `wiring.py` must still find a straight 400 mm stretch for the driver.

## Honest limits

* The ray contrast and the falloff between hem and crown depend on your PETG. The render assumes 1 mm⁻¹ absorption; the T1 coupon tells you the real value.
* Side-bend neon bend radius varies by brand. The ribbon's tightest bend is 76 mm, so the neon must be rated ≤ 70 mm.
* A 5.2 m neon fed from one end can dim slightly toward its far end. If the reel you buy allows only 5 m from one feed, extend the top-face groove from the pocket to the ribbon's start as well (2.7 m) and feed both ends.
* The cable has to land in the pocket, about 21 cm from the visual centre. If your cable is somewhere else, the whole lamp shifts with it.
* Expect a faint line at each lapped seam when lit.
* The driver sits in a closed wooden pocket. Use one marked for furniture or wood mounting, keep its load under about 85 %, and note that it is reached only by taking the rail down.
* Light output is feature or ambient level (≈ 50 W of neon), not task light.
