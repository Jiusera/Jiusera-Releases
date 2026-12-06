"""Generate the standalone website bootstrap from the packaged verifier."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def build(target):
    head=ROOT/'plugins/wechat-ecosystem/wce/website_release.py'
    tail=ROOT/'scripts/website_bootstrap_tail.py'
    source=head.read_bytes()+b'\n'+tail.read_bytes()
    compile(source,str(target),'exec')
    with target.open('xb') as file:
        file.write(source)
    return sha256(source).hexdigest()


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('target',type=Path)
    args=parser.parse_args()
    print(build(args.target))
