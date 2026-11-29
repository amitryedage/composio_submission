import argparse
import hashlib
from pathlib import Path
from .pipeline import run
from .publish import publish
from .sources import ROOT,read

def main():
    p=argparse.ArgumentParser(description='Research the Composio app roster')
    sub=p.add_subparsers(dest='cmd',required=True)
    runp=sub.add_parser('run')
    group=runp.add_mutually_exclusive_group(required=True)
    group.add_argument('--all',action='store_true')
    group.add_argument('--app',metavar='NAME_OR_ID')
    runp.add_argument('--model',action='store_true',help='Enable optional paid OpenAI extraction and verifier')
    runp.add_argument('--refresh',action='store_true',help='Refetch the sources, including failed URLs')
    runp.add_argument('--workers',type=int,choices=range(1,17),default=8,metavar='1..16')
    runp.add_argument('--out',type=Path)
    verify=sub.add_parser('verify')
    verify.add_argument('--out',type=Path,default=ROOT/'results')
    args=p.parse_args()
    if args.cmd=='verify':
        manifest=read(args.out/'manifest.json')
        for name,digest in manifest.items():
            if Path(name).name!=name or hashlib.sha256((args.out/name).read_bytes()).hexdigest()!=digest:
                p.exit(1,'Checksum mismatch: '+name+'\n')
        print(f'Verified {len(manifest)} files.')
        return
    dest=args.out or (ROOT/'results' if args.all else ROOT/'single_run')
    try:
        rows=run(args.app,args.refresh,args.model,args.workers)
        publish(rows,dest)
    except (OSError,ValueError) as e:
        p.exit(1,str(e)+'\n')
    print(f'{len(rows)} app(s) researched. Open {(dest/"index.html").resolve()}')

if __name__=='__main__':
    main()
