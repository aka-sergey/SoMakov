# Metric geometry and assembly

Stage only scripts/construct.py. Use Python 3.9+ from the skill folder. Outputs require a fresh path. Inputs are UTF-8 and limited to 16 MB. Never overwrite source plans.

## From images or drawings

1. Inspect the views and source revision. Prefer dimensions printed on the drawing. A known reference lets you estimate coplanar segments in an orthographic or rectified view. Do not scale across depth planes.
2. Run `python3 scripts/construct.py measure anchors.json measurements.json` with pixel endpoints and the real control length in metres.
   `{"reference":[[5,0],[205,0]],"metres":1,"segments":{"seat_width":[[13,52],[103,52]]}}`
   Compare a second known dimension independently. Reconcile discrepancies before fitting 3D surfaces. Label measurements derived from pixels as estimates.
3. For an ASCII DXF run `python3 scripts/construct.py dxf plan.dxf segments.json --unit mm` only after confirming drawing units. Supported units are m, cm, mm, in and ft. This extracts straight planar model-space LINE and LWPOLYLINE segments plus layers. Review skipped counts, including blocks, curves and paperspace. Never take the result as a complete drawing. For PDF or DWG use an available converter and inspect scale, fonts and unresolved blocks. Trace scans explicitly.
4. Distinguish wall centre lines from wall faces, furniture and annotations. Register storeys to a common datum. Obtain heights, opening sills and wall thicknesses from independent sections. Record uncertainties about doors, roofs, stairs and service voids. Review 2D before 3D.

## Build a scene

Run `python3 scripts/construct.py build source.json scene.json`. Set title, units and parts or walls. A minimal input follows.

```json
{
  "title":"Wall study","units":"m","accuracy":"Illustrative",
  "parts":[
    {"id":"base","label":"Base","pos":[2,0,0.1],"size":[4,0.3,0.2],"color":"#556677","after":[],"offset":[0,0,-0.5]},
    {"id":"cap","label":"Cap","pos":[2,0,2.7],"size":[4,0.2,0.2],"after":["west"],"offset":[0,0,2]}
  ],
  "walls":[
    {"id":"west","label":"Wall","group":"Level 1","a":[0,0],"b":[4,0],"z":0.2,"height":2.4,"thickness":0.18,"course":0.2,"openings":[[1,0.8,1.2,1.2]],"after":["base"],"offset":[0,0.8,0.4],"spread":0.05}
  ]
}
```

All distances in metres. X and Y span the floor. Z is up. Each box has a unique string id, absolute centre pos and positive size along XYZ. Do not use rotations. Optional color is #RRGGBB. Optional label, group, after (IDs of prior pieces) and offset (added to rest pose for explosion) have defaults. Add a source field for provenance. Split compound objects into non-overlapping solids. Use neutral colours for installed parts. Use distinct IDs for repeated fasteners.

Walls require axis-aligned centreline endpoints a and b, bottom elevation z, height, thickness and course height. Trim adjoining wall ends to meet without overlap. Each opening is [distance along line from a, sill above z, width, height]. The builder subtracts rectangular openings and splits courses at opening heights. It creates dependencies from row to row. A reference to a wall ID resolves to its last row. Offset is shared by a wall. Spread adds vertical separation per row. Generated seams at non-course heights are for illustration. Model sloped roofs, notches, openings requiring real cuts, structural members and detailed connectors separately.

## Check and deliver

- For a manual, map each figure to stable part IDs and predecessor IDs. Keep fastener counts and page references. Compare with the real manual. Use a straight offset in the documented insertion direction when testing motion. Assembly order and attractive exploded layout may need different paths.
- Build rejects missing IDs, cycles and invalid sizes. The topologically sorted result contains at most 2,000 parts. Use only visible groups for a cheap pilot.
- Run `python3 scripts/construct.py check scene.json`. Exit 0 means no flags. Exit 1 may indicate flagged pairs or invalid input, inspect stdout and stderr. The report lists counts plus the first 24 pairs. Test order is assembled overlap, straight insertion of the later part with earlier parts fixed and simultaneous linear explosion of both pieces. Pairs already overlapping at rest are only counted once. Each interval is normalized to 0–1. Touching is allowed. Only axis-aligned boxes with no rotation are checked. Test changed paths again. This does not test tool access, balance, loads, hidden fasteners or arbitrary curves.
- For a cut run `python3 scripts/construct.py section scene.json cut.json --axis x --at 2.2`. This retains the side with coordinates at or below the plane, trims boxes and reconnects surviving dependencies. Use x, y or z. Keep the uncut original for physical checks. Highlight exposed surfaces and preserve the camera across the transition.
