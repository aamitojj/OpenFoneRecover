"""Conditional official connection guidance; never infers lock/trust from USB."""
SOURCES=('https://support.apple.com/en-us/108643','https://support.apple.com/en-us/109054','https://support.apple.com/en-us/118106')
def connection_help(native_status='',pnp_status='',recovery_status=''):
    lines=['No verified device identity is available yet. This is not an Activation Lock diagnosis.',
     '1. Use a data-capable cable directly to the PC; try a different port/cable. Check the charging port.',
     '2. Install/update Apple Devices or Apple iTunes from the official Apple/Microsoft source, then check whether it sees the phone.',
     '3. In normal mode, unlock the phone and respond to its Trust This Computer prompt yourself if shown. This app does not pair silently.',
     '4. On Windows check Apple Mobile Device Service and Device Manager for a driver/service error. Restart the official service/PC only yourself; no drivers are replaced here.',
     '5. A Recovery/DFU device needs compatible upstream USB access; normal-mode service visibility alone does not prove recovery-driver compatibility.',
     '6. If locked/untrusted normal information is unavailable, use the official Apple model-specific manual Recovery instructions; then Check Device again. Do not guess model/chip IDs.',
     'Report the exact displayed error, phone model, Windows version, and whether Apple Devices sees it. Do not send passwords or private device identifiers.']
    return {'summary':'Connection needs attention — exact PC/device cause not established','steps':lines,'native_status':native_status,'pnp_status':pnp_status,'recovery_status':recovery_status,'sources':list(SOURCES),'changes_performed':False}
