from pathlib import Path
import sys
p=Path(sys.argv[1])/'src/tss.c';s=p.read_text()
old='curl_easy_setopt(handle, CURLOPT_SSL_VERIFYPEER, 0);'
assert s.count(old)==1
s=s.replace(old,'curl_easy_setopt(handle, CURLOPT_SSL_VERIFYPEER, 1L);\n\t\tcurl_easy_setopt(handle, CURLOPT_SSL_VERIFYHOST, 2L);\n#ifdef _WIN32\n\t\tcurl_easy_setopt(handle, CURLOPT_SSL_OPTIONS, CURLSSLOPT_NATIVE_CA);\n#endif')
# Do not fall back to plaintext HTTP; keep the ordinary Apple signing protocol.
s=s.replace('"http://gs.apple.com','"https://gs.apple.com')
p.write_text(s)
