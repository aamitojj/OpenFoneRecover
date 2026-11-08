"""Audited local GPL/LGPL derivative patch; only apply to pinned upstream text."""
from pathlib import Path
import sys
root=Path(sys.argv[1]);p=root/'src/activation.c';text=p.read_text()
a='curl_easy_setopt(handle, CURLOPT_SSL_VERIFYPEER, 0);'
b='curl_easy_setopt(handle, CURLOPT_FOLLOWLOCATION, 1L);'
assert text.count(a)==1 and text.count(b)==1
text=text.replace(a,'curl_easy_setopt(handle, CURLOPT_SSL_VERIFYPEER, 1L);\n\tcurl_easy_setopt(handle, CURLOPT_SSL_VERIFYHOST, 2L);\n\tcurl_easy_setopt(handle, CURLOPT_CONNECTTIMEOUT, 15L);\n\tcurl_easy_setopt(handle, CURLOPT_TIMEOUT, 120L);')
text=text.replace(b,'curl_easy_setopt(handle, CURLOPT_FOLLOWLOCATION, 0L); /* fail closed: no identifier-bearing redirects */')
p.write_text(text)
p=root/'tools/ideviceactivation.c';text=p.read_text();old='printf("ideviceactivation %s\\n", PACKAGE_VERSION);'
assert text.count(old)==1
p.write_text(text.replace(old,'printf("ideviceactivation %s ofr-tls-apple-1\\n", PACKAGE_VERSION);'))
