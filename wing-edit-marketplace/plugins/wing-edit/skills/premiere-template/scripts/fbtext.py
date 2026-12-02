import struct,re
def find_text(b):
    """return (field_pos, str_pos, str_len) for the main UTF-8 text string (longest JP string)"""
    best=None
    for s in range(12,len(b)-4,4):
        L=struct.unpack_from('<I',b,s)[0]
        if 1<=L<=400 and s+4+L<len(b) and b[s+4+L]==0:
            raw=b[s+4:s+4+L]
            try: t=raw.decode('utf-8')
            except: continue
            if any(ord(c)>0x3000 for c in t) or re.search(r'[0-9A-Za-z?!]',t) and not re.match(r'^[A-Za-z0-9-]+$',t):
                # find referencing field
                refs=[f for f in range(12,s,4) if struct.unpack_from('<i',b,f)[0]==s-f]
                if refs and (best is None or L>best[2]): best=(refs[0],s,L,t)
    return best
def set_text(b,newtext):
    f,s,L,old=find_text(b)
    e=s+4+((L+1+3)//4)*4
    nb=newtext.encode('utf-8')
    ns=struct.pack('<I',len(nb))+nb+b'\0'
    ns+=b'\0'*((-len(ns))%4)
    delta=len(ns)-(e-s)
    out=bytearray(b[:s]+ns+b[e:])
    n=len(b)
    def newpos(p): return p if p<s else p+delta
    skip=set()
    for q in range(12,n-4,4):
        Lq=struct.unpack_from('<I',b,q)[0]
        if 2<=Lq<=200 and q+4+Lq<n and b[q+4+Lq]==0:
            raw=b[q+4:q+4+Lq]
            if all(32<=c<127 for c in raw) or (q==s):
                for k in range(q+4,q+4+Lq+1): skip.add(k)
    for p in range(12,n-3,2):
        if s<=p<e: continue
        if any(k in skip for k in range(p,p+4)): continue
        if p%4: continue
        v=struct.unpack_from('<i',b,p)[0]
        if v==0 or abs(v)>=n: continue
        np_=newpos(p)
        nv=None
        # uoffset forward
        if v>0 and p<s and p+v>=e and (p+v)<n: nv=v+delta
        # soffset vtable = p - v
        elif v<0 and p<s and p-v>=e and p-v<n: nv=v-delta
        elif v>0 and p>=e and p-v<s and p-v>=12: nv=v+delta
        if nv is not None: struct.pack_into('<i',out,np_,nv)
    struct.pack_into('<I',out,0,len(out)-12)
    return bytes(out),old
