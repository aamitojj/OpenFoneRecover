"""Windowed entry point with visible startup errors (no hidden traceback files)."""
import sys


def main():
    try:
        from .gui import run
        return run()
    except Exception as exc:
        message = f"OpenFoneRecover could not start.\n\n{type(exc).__name__}: {exc}\n\nWindows prerequisite: Microsoft Visual C++ 2015–2022 x64 runtime.\nSee WINDOWS.md in this bundle. No device changes were made."
        if sys.platform == 'win32':
            import ctypes
            ctypes.windll.user32.MessageBoxW(None,message,'OpenFoneRecover startup error',0x10)
        elif sys.stderr is not None:
            print(message,file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
