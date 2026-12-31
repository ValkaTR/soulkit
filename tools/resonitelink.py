import socket,os,base64,struct,json,itertools
class Link:
    def __init__(s,port):
        s.k=socket.create_connection(("localhost",port),5); s.k.settimeout(20); s.n=itertools.count()
        s.k.sendall((f"GET / HTTP/1.1\r\nHost: localhost:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {base64.b64encode(os.urandom(16)).decode()}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        h=b""
        while b"\r\n\r\n" not in h:
            c=s.k.recv(1)
            if not c: raise IOError(h)
            h+=c
        if b" 101 " not in h.split(b"\r\n")[0]: raise IOError(h)
    def frame(s,op,d):
        n=len(d); h=bytes([0x80|op])
        h+=bytes([0x80|n]) if n<126 else (b"\xfe"+struct.pack(">H",n) if n<65536 else b"\xff"+struct.pack(">Q",n))
        m=os.urandom(4); s.k.sendall(h+m+bytes(b^m[i&3] for i,b in enumerate(d)))
    def rd(s,n):
        b=bytearray()
        while len(b)<n:
            c=s.k.recv(n-len(b))
            if not c: raise IOError("closed")
            b+=c
        return bytes(b)
    def recv(s):
        out=b""
        while 1:
            a,b=s.rd(2); n=b&127
            if n==126:n=struct.unpack(">H",s.rd(2))[0]
            elif n==127:n=struct.unpack(">Q",s.rd(8))[0]
            d=s.rd(n); op=a&15
            if op==9: s.frame(10,d); continue
            if op==10: continue
            if op==8: raise IOError("closed by server")
            out+=d
            if a&128: return json.loads(out)
    def req(s,t,**kw):
        i=f"m{next(s.n)}"; s.frame(1,json.dumps({"$type":t,"messageId":i,**kw}).encode())
        while 1:
            r=s.recv()
            if r.get("sourceMessageId")==i:
                if not r.get("success"): raise RuntimeError(f"{t}: {r.get('errorInfo')}")
                return r
    def slot(s,id="Root",depth=0,comp=False): return s.req("getSlot",slotId=id,depth=depth,includeComponentData=comp)["data"]
    def comp(s,id): return s.req("getComponent",componentId=id)["data"]
