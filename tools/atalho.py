# Builds the "Jambook" iPhone shortcut from docs/atalho-iphone.md, has it signed (sign.shortcuty.app: free, no account, gets only the
# shortcut) and checks that what came back is the same shortcut, with a certificate chain that ends at Apple's root.
# Usage: python3 tools/atalho.py [v91 …]   official file, plus one for each test address. Needs: pip install pyliblzfse cryptography
import json, os, plistlib, re, struct, subprocess, sys
import liblzfse
from cryptography import x509
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); HOST = "'https://jambook.pages.dev/#add='"
code = re.search(r'```js\n(.*?)\n```', open(os.path.join(R, 'docs/atalho-iphone.md'), encoding='utf-8').read(), re.S).group(1); assert code.count(HOST) == 1
def wf(js): return {'WFWorkflowMinimumClientVersion': 900, 'WFWorkflowMinimumClientVersionString': '900', 'WFWorkflowClientVersion': '2302.0.4', 'WFWorkflowHasShortcutInputVariables': True,
    'WFWorkflowIcon': {'WFWorkflowIconStartColor': 4282601983, 'WFWorkflowIconGlyphNumber': 59790}, 'WFWorkflowImportQuestions': [], 'WFWorkflowTypes': ['ActionExtension'], 'WFQuickActionSurfaces': [],
    'WFWorkflowInputContentItemClasses': ['WFSafariWebPageContentItem'], 'WFWorkflowOutputContentItemClasses': [], 'WFWorkflowHasOutputFallback': False,
    'WFWorkflowActions': [{'WFWorkflowActionIdentifier': 'is.workflow.actions.runjavascriptonwebpage', 'WFWorkflowActionParameters': {'WFJavaScript': js, 'WFInput': {'Value': {'Type': 'ExtensionInput'}, 'WFSerializationType': 'WFTextTokenAttachment'}}}]}
def unpack(b):  # Apple Encrypted Archive, signed only: auth data, then an LZFSE archive with Shortcut.wflow
    n = struct.unpack('<I', b[8:12])[0]; a = liblzfse.decompress(b[n + 0x495c:]); i = 0
    while a[i:i + 4] == b'AA01':
        hs = struct.unpack('<H', a[i + 4:i + 6])[0]; h = a[i + 6:i + hs]; j = 0; p = ''; s = 0
        while j < len(h):
            k, t = h[j:j + 3].decode(), h[j + 3:j + 4].decode(); j += 4
            if t == 'P': m = struct.unpack('<H', h[j:j + 2])[0]; p = h[j + 2:j + 2 + m].decode() if k == 'PAT' else p; j += 2 + m
            elif t in 'ABC': m = {'A': 2, 'B': 4, 'C': 8}[t]; s = int.from_bytes(h[j:j + m], 'little') if k == 'DAT' else s; j += m
            elif t != '*': j += {'1': 1, '2': 2, '4': 4, '8': 8, 'S': 8, 'T': 12}[t]
        i += hs
        if p == 'Shortcut.wflow': return plistlib.loads(b[12:12 + n])['SigningCertificateChain'], plistlib.loads(a[i:i + s])
        i += s
def check(b, w):
    assert b[:4] == b'AEA1', b[:200]; C, q = unpack(b); C = [x509.load_der_x509_certificate(c) for c in C]
    for x, y in zip(C, C[1:]): x.verify_directly_issued_by(y)
    assert 'Apple Root CA' in C[-1].subject.rfc4514_string()
    d = {k for k in set(q) | set(w) if q.get(k) != w.get(k)} - {'WFWorkflowClientVersion'}; assert not d, d
if __name__ == '__main__':
    only = '--check' in sys.argv
    for v in [''] + [a for a in sys.argv[1:] if re.fullmatch(r'v\d+', a)]:
        n = 'Jambook' + (v and '-' + v); f = os.path.join(R, 'api', n + '.shortcut'); w = wf(code.replace(HOST, HOST.replace('//', '//' + v + '.')) if v else code)
        if not only:
            b = subprocess.run(['curl', '-sS', '--fail-with-body', '-m', '60', '-H', 'Content-Type: application/json', '--data-binary', '@-', 'https://sign.shortcuty.app/sign'], input=json.dumps({'shortcutName': n, 'shortcut': plistlib.dumps(w).decode()}).encode(), stdout=subprocess.PIPE).stdout
            check(b, w); open(f, 'wb').write(b)
        check(open(f, 'rb').read(), w); print('OK', n)
