import sys, hashlib, os
a_dir, b_dir = sys.argv[1], sys.argv[2]
for name in sys.argv[3:]:
    a = open(os.path.join(a_dir, name), 'rb').read().replace(b'\r\n', b'\n')
    b = open(os.path.join(b_dir, name), 'rb').read().replace(b'\r\n', b'\n')
    print(name, 'IDENTICAL after CRLF normalisation' if a == b else 'STILL DIFFERENT', len(a), len(b))
