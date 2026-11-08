"""Locate app-bundled tools without modifying PATH/settings or executing anything."""
from pathlib import Path
import os,shutil,sys

def optional_tool(name):
    base=Path(sys.executable).resolve().parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parent.parent
    path=base/'native-tools'/(name+'.exe')
    if sys.platform=='win32':
        if path.is_file():return str(path)
        if (base/'native-tools'/'PROVENANCE.json').is_file():return None # damaged bundle: do not silently select PATH tools
    return shutil.which(name)
