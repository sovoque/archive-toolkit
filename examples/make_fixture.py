from pathlib import Path
import tempfile
import json
from archive import inventory,duplicates

# Minimal byte fixtures, not real photographs.
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    (p/'frame-001.jpg').write_bytes(b'synthetic-frame-one')
    (p/'copy.jpg').write_bytes(b'synthetic-frame-one')
    (p/'frame-002.jpg').write_bytes(b'synthetic-frame-two')
    data=inventory(p)
    print(json.dumps({'inventory':data,'duplicates':duplicates(data)},indent=2))
