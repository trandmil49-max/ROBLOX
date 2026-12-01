# New characters and worlds inside story.json

A story.json can bring its own characters and worlds; they are built on every drawing machine, nothing else to upload.

```
"new_characters": [ { "name": "nazim_usta", "like": "dad", "skin": "#d9a07a",
    "shirt": {"style": "vest", "color": "#33415c", "under": "#f1eee6"}, "pants": {"color": "#3b3b40"}, "shoes": "#3a2a1e",
    "hat": {"type": "flatcap", "color": "#55595f"}, "face_hair": {"type": "moustache", "color": "#4a4a50"} } ],
"new_sets": [ { "name": "cay_ocagi", "py": "<python source of build(rng, lk)>",
    "meta": {"use": "tea house ...", "look": "room", "surface": "wood", "stage": [-10,-2,10,6], "lanes": [], "spots": []} } ]
```
Then use the names in `cast` and `set`. Shirt styles: tee long polo hoodie vest suit apron sweater. Hats: flatcap beret beanie
fez cap bucket. Face hair: moustache goatee beard. Hair is borrowed from a bundled character and recoloured.
Ready-made: characters nazim_usta, hacer_teyze, cirak_ali, kasap_haci; world cay_ocagi (tea house).
