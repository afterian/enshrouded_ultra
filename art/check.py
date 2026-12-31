"""Validate Kiln source inputs independently of any game installation."""
import hashlib
import json
from pathlib import Path
import struct
from urllib.request import urlopen
import jsonschema

project = Path(__file__).resolve().parents[1] / "src/Ultra"
data = json.loads((project/'blocks/forestry.json').read_bytes())
schema_url = "https://raw.githubusercontent.com/Kiln-Team/kiln/v0.2.0-dev.33.47/schema/kiln-blocks.schema.json"
with urlopen(schema_url, timeout=30) as stream:
    schema_bytes = stream.read()
jsonschema.validate(data, json.loads(schema_bytes))
press = data['stations']['amber-press']
seal = data['items']['amber-seal']
assert press['placement']['inBase'] and seal['recipe']['station'] == 'amber-press'
cook = json.loads((project/'assets/cook.json').read_bytes())['steps'][0]
assert press['visual']['model'] == cook['guid']
assert cook['pixelSizes'] == [0, .05] and len(cook['lods']) == 1
for block in (press, seal):
    png = (project / block['visual']['icon']).read_bytes()
    assert png[:8] == b'\x89PNG\r\n\x1a\n' and struct.unpack_from('>II', png, 16) == (256, 256)
    assert png[25] == 6  # truecolor + alpha
counts = []
for file in [cook['gltf'], *cook['lods']]:
    raw = (project/'assets'/file).read_bytes()
    header, version, length, size, chunk = struct.unpack_from('<4sIII4s', raw)
    assert (header, version, length, chunk) == (b'glTF', 2, len(raw), b'JSON')
    doc = json.loads(raw[20:20+size])
    assert len(doc['materials']) == 5
    parts = [p for m in doc['meshes'] for p in m['primitives']]
    assert 0 < len(parts) <= 8
    for p in parts:
        assert {'POSITION', 'NORMAL', 'TEXCOORD_0', 'TANGENT'} <= p['attributes'].keys()
        assert p.get('mode', 4) == 4 and 'material' in p
    bounds = [doc['accessors'][p['attributes']['POSITION']] for p in parts]
    assert abs(min(b['min'][1] for b in bounds)) < .001
    assert 1.70 < max(b['max'][1] for b in bounds) < 1.75
    counts.append(sum(doc['accessors'][p['indices']]['count'] for p in parts)//3)
    print(file, 'triangles', counts[-1], 'parts', len(parts))
assert 0 < counts[1] < counts[0] < 20000
print('PASS model, icons and Kiln schema', hashlib.sha256(schema_bytes).hexdigest())
