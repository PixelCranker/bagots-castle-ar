# Bagot's Castle tower house: reconstruction notes (version 1)

This file records **what each part of the 3D model is based on**, so the volunteers can check it
and say where it's wrong. Every number here is also at the top of
[`tools/build_tower.py`](../tools/build_tower.py). Change it there, re-run, and the model updates.

**Key**
- **Evidence:** from excavation records, the surviving ruins or the site interpretation boards
- **Measured:** taken from a Google Maps 3D screenshot using its 5 m scale bar (accurate to about ±1 m)
- **Assumption:** an informed guess based on typical late 14th-century English tower houses

## Sources used

| File in `Reff/` | What it is |
|---|---|
| `Concept image.jpg` | Site interpretation board: drawing of the tower and text ("about four storeys high", "entered from the east by a drawbridge across the ditch", built by Sir William Bagot in the 1380s or 1390s) |
| `siteplan.jpg` | Site plan board: tower at the north of the site, River Sowe and escarpment to the west |
| `bagington3.jpg`, `bagington4.jpg` | Photos of the surviving ruins: masonry type, cross walls, the rounded projection |
| `maps.png` | Google Maps 3D view with a 5 m scale bar |
| `my-reading-of-the-map.png` | Our annotated reading of the map (outlines and measurements) |

## The model, part by part

| Part | Version 1 | Basis | Questions for the volunteers |
|---|---|---|---|
| Footprint | 15.8 m E–W × 19.1 m N–S outside | **Evidence:** excavation records give 12.8 × 16.1 m, treated as the *internal* size, plus 1.5 m walls. **Measured:** the map gives roughly 16–18 × 19–20 m, which agrees | Is 12.8 × 16.1 m internal or external? Where does the other figure of 16 × 24 m come from? |
| Wall thickness | 1.5 m | **Evidence** | |
| Height | 4 storeys of 3.6 m; wall walk at 14.4 m; top of battlements about 16.3 m | **Evidence:** board says "about four storeys". Storey height is an **assumption** | Any surviving evidence of floor levels (joist holes, vault springers)? |
| Internal layout | Cross wall about 5.8 m from the north end; two parallel N–S walls in the southern room | **Measured** from the map. *Not yet modelled: the outside only for now* | Were the parallel walls supports for a vaulted ground floor? |
| Stair turret | Half-round, 4.5 m across, on the **west** wall where the cross wall meets it; rises to 18.8 m with a conical lead cap; small slit windows spiralling up | **Evidence:** rounded projection in the ruins, on the west side. **Assumption:** that it held a spiral stair, its height, and the cap (the board's drawing shows a turret rising above the roof) | Has anyone found steps or a newel (the central stair post) in it? |
| Parapet | Battlements on an oversailing corbel course, 0.25 m projection | **Assumption** (the board's drawing shows battlements; the corbelling is a typical detail) | |
| Roof | Flat, lead-covered, behind the parapet | **Assumption** (consistent with the board's drawing) | |
| Windows | Slits on the ground floor; pointed (Gothic) windows on the upper floors, largest on the first floor (hall) | **Assumption:** typical of the period. Positions are invented | Any surviving window fragments or dressed stone? |
| Entrance block (forebuilding) | On the **east** side, 4 m × 5 m, two storeys, battlemented; first-floor door reached by an external stone stair | **Evidence:** board says the tower was entered from the east. **Assumption:** the forebuilding and stair, loosely based on the board's drawing | Is there any trace of it on the east side? |
| Chimney | One stack on the north wall | **Assumption** | |
| Ditch and bridge | Ditch 6 m wide and 2.4 m deep, running N–S east of the tower, crossed by a timber bridge | **Evidence:** board mentions a ditched enclosure and a drawbridge on the east. **Assumption:** its exact position and size | Where did the ditch run? (The board says only the southern stretch survives) |
| Stonework | Coursed grey-buff sandstone with some red blocks, uneven course heights | **Evidence:** matched to the ruin photos | |

## Not in version 1 (ideas for later)

- The wider enclosure: the rest of the castle beyond the tower (the board says the tower was "probably on one side of an existing castle")
- The escarpment dropping west to the River Sowe
- Inside the tower: floors, the vaulted ground floor, the spiral stair
- Toilets (garderobes), probably built into the wall thickness
- A drawbridge that can be raised (an animation)

## Model files

| File | Use |
|---|---|
| `models/bagots-tower-v1-tabletop.glb` | 1:40 scale, about 0.55 m tall. The QR-code demo uses this |
| `models/bagots-tower-v1-fullsize.glb` | Real size (1:1), for on-site AR later |
| `build/bagots-tower-v1.blend` | Blender file, regenerated on every build (not stored in git) |

Rebuild after changing any number:

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python tools\build_tower.py
```
