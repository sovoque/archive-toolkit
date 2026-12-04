"""Read-only inventory and exact duplicate detection for a photo archive."""
import argparse
import hashlib
import json
import os
import stat
from collections import defaultdict
from pathlib import Path

EXTENSIONS={'.jpg','.jpeg','.png','.tif','.tiff','.webp','.raf','.cr2','.cr3','.nef','.arw','.dng','.rw2','.heic'}

def fingerprint(path):
    # No symlink following at the file-open boundary on supported systems.
    flags=os.O_RDONLY | getattr(os,'O_NOFOLLOW',0) | getattr(os,'O_NONBLOCK',0)
    fd=os.open(path,flags)
    with os.fdopen(fd,'rb') as f:
        before=os.fstat(f.fileno())
        if not stat.S_ISREG(before.st_mode):
            raise OSError('not a regular file')
        h=hashlib.sha256()
        for block in iter(lambda:f.read(1024*1024),b''):
            h.update(block)
        after=os.fstat(f.fileno())
        identity=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
        if identity(before)!=identity(after) or identity(after)!=identity(path.stat(follow_symlinks=False)):
            raise OSError('file changed while reading')
        return before.st_size,h.hexdigest()

def inventory(root):
    root=Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError('root must be a real directory')
    rows,errors=[],[]
    def onerror(exc):
        errors.append({'path':os.path.relpath(exc.filename,root),'error':type(exc).__name__})
    for folder,dirs,files in os.walk(root,followlinks=False,onerror=onerror):
        dirs[:]=sorted(d for d in dirs if not (Path(folder)/d).is_symlink())
        for name in sorted(files):
            path=Path(folder)/name
            if path.suffix.lower() not in EXTENSIONS or path.is_symlink():
                continue
            relative=path.relative_to(root).as_posix()
            try:
                size,digest=fingerprint(path)
                rows.append({'path':relative,'bytes':size,'sha256':digest})
            except OSError as exc:
                errors.append({'path':relative,'error':type(exc).__name__})
    return {'version':1,'files':sorted(rows,key=lambda x:x['path']),
            'errors':sorted(errors,key=lambda x:x['path'])}

def duplicates(manifest):
    groups=defaultdict(list)
    for row in manifest['files']:
        groups[(row['bytes'],row['sha256'])].append(row['path'])
    return [{'sha256':sha,'bytes_each':size,'paths':sorted(paths)}
            for (size,sha),paths in sorted(groups.items()) if len(paths)>1]

def compare(old,new):
    a={r['path']:r['sha256'] for r in old['files']}
    b={r['path']:r['sha256'] for r in new['files']}
    return {'added':sorted(b.keys()-a.keys()),'missing':sorted(a.keys()-b.keys()),
            'changed':sorted(p for p in a.keys() & b.keys() if a[p]!=b[p]),
            'complete':not old['errors'] and not new['errors']}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    for command in ('scan','duplicates'):
        sub.add_parser(command).add_argument('path',type=Path)
    p=sub.add_parser('compare')
    p.add_argument('old',type=Path);p.add_argument('new',type=Path)
    args=parser.parse_args()
    load=lambda p:json.loads(p.read_text())
    try:
        if args.command=='scan':
            result=inventory(args.path);status=int(bool(result['errors']))
        elif args.command=='duplicates':
            data=load(args.path);result=duplicates(data);status=int(bool(data['errors']))
        else:
            result=compare(load(args.old),load(args.new));status=int(not result['complete'])
        print(json.dumps(result,indent=2,ensure_ascii=True))
        return status
    except (OSError,ValueError,TypeError,KeyError) as exc:
        parser.exit(2,f'Cannot complete operation: {exc}\n')

if __name__=='__main__':
    raise SystemExit(main())
