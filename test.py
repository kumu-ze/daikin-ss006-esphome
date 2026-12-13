import ctypes as c,struct
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESCCM
dll=c.CDLL(str(Path("test.dll").resolve()))
err=dll.test_state()
assert not err,err
P=c.c_void_p
@c.CFUNCTYPE(c.c_int,P,c.c_int,P,P,P,c.c_size_t,P,c.c_size_t,P,P)
def encrypt(ctx,enc,key,nonce,aad,alen,msg,n,out,tag):
    assert enc==1
    ct=AESCCM(c.string_at(key,16),4).encrypt(c.string_at(nonce,12),c.string_at(msg,n),c.string_at(aad,alen))
    c.memmove(out,ct,n)
    c.memmove(tag,ct[n:],4)
    return 0
ops=(P*6)(None,None,c.cast(encrypt,P))
for i,(eid,fmt,x) in enumerate([(0x4c01,"f",23.5),(0x4c08,"f",54.25),(0x4c1c,"H",150),(0x4c1d,"H",925),(0x4c1f,"f",2)]):
    for t,fc in [(100,91),(120099,91),(120100,89)]:
        for counter in (255,256,0x12345678,0xfffffffe):
            b=c.create_string_buffer(32)
            n=dll.test_frame(i,t,c.c_uint32(counter),b,ops)
            assert n==15+struct.calcsize(fmt),n
            data=b.raw[:n]
            cnt=struct.pack("<I",counter)
            assert data[:5]==bytes([72,fc,81,102,cnt[0]]) and data[-7:-4]==cnt[1:]
            nonce=bytes([1,2,3,4,5,6,81,102])+cnt
            obj=AESCCM(bytes(range(16)),4).decrypt(nonce,data[5:-7]+data[-4:],b"\x11")
            assert obj==struct.pack("<HB"+fmt,eid,struct.calcsize(fmt),x)
print("PASS C/C++ conversion, state, rollover, missing HCHO, 5 x 180 bursts, 60 AESCCM packets")
err=dll.test_gatt()
assert err==0,err
print("PASS GATT properties_changed, AG2 fragmentation <=20 bytes")
