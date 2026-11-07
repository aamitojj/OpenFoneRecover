# v0.4 — source-only Device Recovery upgrade

This is **not a Windows installer or patched portable runtime**. Extract
openfonerecover-v0.4-source.zip to a new folder, not into the historical v0.2
portable bundle or an existing backup. Use Python 3.11+ and a fresh environment:

```
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -e ".[gui]"
python -m openfonerecover gui
```

Core inspection/preflight need no external Python dependencies:

```
python -m openfonerecover firmware-inspect path/to/selected.ipsw
python -m openfonerecover recovery-prepare path/to/selected.ipsw --preference keep
python -m openfonerecover recovery-prepare path/to/selected.ipsw --product iPhone10,6 --board d221ap --chip-id 0x8015 --board-id 0x0e --preference erase --backup unknown
```

The last example merely demonstrates USER-ENTERED syntax, not a verified device
identity or a firmware recommendation. Output remains INCOMPLETE/BLOCKED. Choose
your own exact returned identity, not those example values. Inspect reads bounded
metadata and streams SHA256; it cannot prove Apple origin/current signing.

GUI Device Recovery: select local IPSW, choose target observation (or explicitly
manual unknown fields), choose Keep My Data / Erase Device and backup status,
then Inspect + prepare. Changes invalidate the immutable plan; Recheck rehashes
the file. No operation performs a restore or asks for an account password.

`recovery-execute` deliberately returns an error with exact blockers. Actual
Windows Qt loading/driver testing, platform packaging and authorized hardware /
real IPSW / personalized Apple authorization / backend transaction validation are
still outstanding. Use Apple's supported Finder/Apple Devices route for actual
update/restore after reviewing its erase and activation consequences. Existing
Windows NSIS/proxy/Qt blockers were not retried; no new huge runtime generated.
