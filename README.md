# Archive toolkit

When a photo archive has been moved between disks or servers several times, filenames and folder counts are poor evidence that the files survived.

This tool records relative paths, sizes and SHA-256 hashes, reports byte-identical copies, and compares two inventories. It streams file contents rather than loading photographs into memory.

```sh
python3 archive.py scan /path/to/archive > before.json
python3 archive.py duplicates before.json
python3 archive.py scan /path/to/copied/archive > after.json
python3 archive.py compare before.json after.json
python3 -m unittest discover -s tests -v
```

The scanner never deletes, renames or rewrites source files. It skips symbolic links, reports read errors, and checks whether a file changed while it was being hashed. The comparison marks results incomplete if either scan reported errors. Exit code 1 indicates an incomplete scan/report and 2 an invalid operation.

It recognizes common photographic extensions, including camera RAW formats. It does not decode images, inspect EXIF, detect perceptual duplicates or infer which copy should be kept. A rename appears as an addition and a missing path. It is intended for a stable, trusted archive rather than a directory being actively modified by an adversary; use a read-only snapshot for important migrations.

The [example report](examples/output.json) uses three synthetic byte fixtures. No photographs, private paths or customer metadata are included. Real manifests may themselves contain private filenames and should be handled accordingly.

Python 3.11+, standard library only.
