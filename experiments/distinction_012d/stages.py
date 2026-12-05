"""Execute one frozen phase; the catalogue cache is disposable, outside committed evidence."""
import argparse
from pathlib import Path
from .experiment import train,select,assess
from .wire import HERE,ROOT,EVID,digest,need


def check_design():
    for line in (HERE/"DESIGN.sha256").read_text().splitlines():
        expected,name=line.split("  ",1)
        need(digest((ROOT/name).read_bytes())==expected,"changed design "+name)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("phase",choices=("train","select","assess"))
    parser.add_argument("cache",type=Path)
    args=parser.parse_args()
    check_design()
    args.cache.mkdir(exist_ok=True)
    {"train":train,"select":select,"assess":assess}[args.phase](EVID,args.cache)
