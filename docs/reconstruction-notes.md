# Bagot's Castle tower house: reconstruction notes (version 2)

This file records **what each part of the 3D model is based on**, so the volunteers can check it
and say where it's wrong. Every number here is also at the top of
[`tools/build_tower.py`](../tools/build_tower.py). Change it there, re-run, and the model updates.

**Key**
- **Evidence:** from excavation records, the surviving ruins or the site interpretation boards
- **Measured:** taken from a Google Maps 3D screenshot using its 5 m scale bar (accurate to about ±1 m)
- **Assumption:** an informed guess based on typical late 14th-century English tower houses
- **Drawing:** follows the artist's drawing on the site interpretation board (itself an interpretation)

## Sources used (kept locally in `Reff/`, not published)

| File | What it is |
|---|---|
| `Concept image.jpg` | Site interpretation board: drawing of the tower and text ("about four storeys high", "entered from the east by a drawbridge across the ditch", built by Sir William Bagot in the 1380s or 1390s) |
| `siteplan.jpg` | Site plan board: tower at the north of the site, River Sowe and escarpment to the west |
| `bagington3.jpg`, `bagington4.jpg` | Photos of the surviving ruins: masonry type, cross walls, the rounded projection |
| `maps.png` | Google Maps 3D view with a 5 m scale bar |
| `my-reading-of-the-map.png` | Our annotated reading of the map (outlines and measurements) |

## The model, part by part

| Part | Version 2 | Basis | Questions for the volunteers |
|---|---|---|---|
| Footprint | 15.8 m E–W × 19.1 m N–S outside | **Evidence:** excavation records give 12.8 × 16.1 m, treated as the *internal* size, plus 1.5 m walls. **Measured:** the map gives roughly 16–18 × 19–20 m, which agrees | Is 12.8 × 16.1 m internal or external? Where does the other figure of 16 × 24 m come from? |
| Wall thickness | 1.5 m | **Evidence** | |
| Height | **3 floors of 4.8 m plus the roof level**; wall walk at 14.4 m; top of battlements about 16.3 m | **Evidence:** board says "about four storeys". **Assumption:** that the roof counts as the fourth (changed from v1, which had 4 floors of 3.6 m) | Did "four storeys" include the roof? Any evidence of floor levels (joist holes, vault springers)? |
| Internal layout | Cross wall about 5.8 m from the north end; two parallel N–S walls in the southern room | **Measured** from the map. *Not yet modelled: the outside only for now* | Were the parallel walls supports for a vaulted ground floor? |
| Stair turret | Half-round, 4.5 m across, on the **west** wall where the cross wall meets it; rises to 18.8 m with a conical lead cap; slit windows spiralling up | **Evidence:** rounded projection in the ruins, on the west side. **Assumption:** that it held a spiral stair, its height and the cap. **Drawing:** turret rising above the roof | Has anyone found steps or a newel (the central stair post) in it? |
| South-wall projection | 2.6 m wide, projects 1 m, rises to 11 m with a sloping top that stops below the parapet. Near the west end of the south wall | **Drawing.** Probably a **chimney breast** or a **garderobe (toilet) chute**; the shape fits either | Any trace of it in the ruins? A drain or chute at its base would suggest a garderobe |
| Entrance | Pointed oak door at ground level on the **east** wall, with a **lowered drawbridge** (4.5 m) on iron chains running through slots above the door, and a shallow recess for the raised bridge | **Evidence:** board says the tower was entered from the east by a drawbridge. **Drawing:** door and chains. **Assumption:** door position (3.5 m north of centre) | Where on the east wall was the door? |
| Parapet | Battlements on an oversailing corbel course, 0.25 m projection | **Drawing:** battlements on a projecting course. **Assumption:** the dimensions | |
| Roof | Flat, lead-covered, behind the parapet | **Assumption** (consistent with the drawing) | |
| Flag | On the north-east corner of the roof; cream with a red cross as a **placeholder** | **Drawing:** a flag on that corner | Does anyone know Sir William Bagot's coat of arms? It could go on the flag |
| Windows | Slits on the ground floor (storage); large pointed windows on the first floor (hall); smaller pointed windows on the second floor (chambers) | **Assumption:** typical of the period. Positions are invented | Any surviving window fragments or dressed stone? |
| Stonework | Coursed grey-buff sandstone with some red blocks, uneven course heights, exposed (no render) | **Evidence:** matched to the ruin photos. Whether it was **limewashed** is unknown (see below) | Did excavation find traces of render, plaster or limewash? |

### Removed since version 1
- The east entrance block (forebuilding) and its external stair, replaced by the drawbridge door as shown in the drawing
- The grass base, ditch, bridge and path: the model is now the tower on its own
- The north chimney stack: no evidence for it; the south-wall projection may be the chimney

## Was the stone exposed or covered?

Many medieval castles were **limewashed** (painted with a lime-and-water wash, usually white or
off-white, renewed every few years) or **rendered** (a thicker lime plaster, called harling in
Scotland, mostly used on rough rubble walls). It protected the stone from the weather and made the
building stand out in the landscape. The White Tower in London is named after its whitewashing in
the 1240s. Finely cut stone was sometimes left bare, and interiors were usually plastered and
often painted.

We don't know which applied at Bagot's Castle. Traces of render or limewash in excavation reports,
or on sheltered parts of the surviving masonry, would settle it. Version 2 shows the bare stone; a
limewashed version would be easy to add as a switchable option.

## Not in version 2 (ideas for later)

- The wider enclosure and ditch: the board says the tower was "probably on one side of an existing castle"
- Inside the tower: floors, the vaulted ground floor, the spiral stair
- A drawbridge that can be raised (an animation)
- A limewashed version you can switch to

## Model files

| File | Use |
|---|---|
| `models/bagots-tower-v2-tabletop.glb` | 1:40 scale, about 0.55 m tall. The QR-code demo uses this |
| `models/bagots-tower-v2-fullsize.glb` | Real size (1:1), for on-site AR later |
| `build/bagots-tower-v2.blend` | Blender file, regenerated on every build (not stored in git) |

Rebuild after changing any number:

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python tools\build_tower.py
```
