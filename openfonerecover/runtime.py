"""Locate app-bundled tools without modifying PATH/settings or executing anything."""
from pathlib import Path
import os,shutil,sys

def optional_tool(name):
    base=Path(sys.executable).resolve().parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parent.parent
    path=base/'native-tools'/(name+'.exe')
    return str(path) if os.name=='nt' and path.is_file() else shutil.which(name)
