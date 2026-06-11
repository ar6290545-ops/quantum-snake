#!/usr/bin/env python3
"""
Builds an obfuscated quantum_snake HTML file from the original.
- Encodes 3 key arrays: base64 -> XOR with salt -> base64
- Shuffles array a2 with permutation P (encoded form)
- Validates via djb2 hash Set
- Wraps entire DRM in IIFE; no global exposure
- 4 decoy validators
- DevTools detection on submit
- Premium quantum-themed lock screen with canvas particles
- React bundle (line 53+) preserved byte-for-byte
"""

import base64
import json
import random
import re

random.seed(0xC0FFEE15B0017AB)

# ---------- Load arrays ----------
with open('arrays.json') as f:
    d = json.load(f)
A0, A1, A2 = d['a0'], d['a1'], d['a2']
N = len(A0)
assert N == 1000 and len(A1) == N and len(A2) == N

# ---------- Constants ----------
SALT_A = 137  # for arrays
SALT_P = 113  # for permutation

# ---------- Encoder ----------
def encode_str(s, salt):
    """plaintext -> base64 -> XOR each byte with salt -> base64."""
    inner = base64.b64encode(s.encode('ascii'))
    xored = bytes(b ^ salt for b in inner)
    return base64.b64encode(xored).decode('ascii')

def decode_str(s, salt):
    """Inverse of encode_str (for verification only)."""
    xored = base64.b64decode(s)
    inner = bytes(b ^ salt for b in xored)
    return base64.b64decode(inner).decode('ascii')

# ---------- Build permutation ----------
# Convention: encoded_a2[P[i]] holds original A2[i]
# So at runtime: A2[i] == decode( enc_a2[ P[i] ] )
P = list(range(N))
random.shuffle(P)
encoded_a2_plain = [None] * N
for i in range(N):
    encoded_a2_plain[P[i]] = A2[i]

# Encode each array
enc_a0 = [encode_str(s, SALT_A) for s in A0]
enc_a1 = [encode_str(s, SALT_A) for s in A1]
enc_a2 = [encode_str(s, SALT_A) for s in encoded_a2_plain]

# ---------- Encode permutation table ----------
# Pack as 2-byte little-endian per index, XOR with SALT_P, base64, then chunk
perm_bytes = bytearray()
for v in P:
    perm_bytes.append(v & 0xFF)
    perm_bytes.append((v >> 8) & 0xFF)
perm_xored = bytes(b ^ SALT_P for b in perm_bytes)
perm_b64 = base64.b64encode(perm_xored).decode('ascii')
CHUNK = 88
perm_chunks = [perm_b64[i:i+CHUNK] for i in range(0, len(perm_b64), CHUNK)]

# ---------- Sanity-check round-trip and uniqueness ----------
def djb2(s):
    h = 5381
    for c in s:
        h = (((h << 5) + h) + ord(c)) & 0xFFFFFFFF
    return h

hashes = set()
for i in range(N):
    p1 = decode_str(enc_a0[i], SALT_A)
    p2 = decode_str(enc_a1[i], SALT_A)
    p3 = decode_str(enc_a2[P[i]], SALT_A)
    full = p1 + p2 + p3
    assert full == (A0[i] + A1[i] + A2[i]), f"Round-trip failure at {i}"
    hashes.add(djb2(full))
assert len(hashes) == N, f"Hash collisions detected: {N - len(hashes)} dups"
print(f"[python] Verified: all {N} entries round-trip; {len(hashes)} unique djb2 hashes.")

# ---------- Format arrays for embedding ----------
def fmt_string_array(arr, varname):
    """Produce a compact JS assignment with array literal."""
    parts = [json.dumps(s) for s in arr]
    # Pretty-ish but compact: 8 entries per line
    lines = []
    per_line = 8
    for i in range(0, len(parts), per_line):
        lines.append(','.join(parts[i:i+per_line]))
    body = ',\n'.join(lines)
    return f'var {varname}=[\n{body}\n];'

def fmt_chunk_array(arr, varname):
    parts = [json.dumps(s) for s in arr]
    body = ',\n'.join(parts)
    return f'var {varname}=[\n{body}\n];'

js_enc_a0 = fmt_string_array(enc_a0, '_x7f2a8')
js_enc_a1 = fmt_string_array(enc_a1, '_b3c9d')
js_enc_a2 = fmt_string_array(enc_a2, '_d8e1c')
js_perm   = fmt_chunk_array(perm_chunks, '_p4a6e')

# ---------- Build DRM script (IIFE) ----------
DRM_JS = f"""
(function(){{
  /* ===== obfuscated quantum-snake DRM ===== */
  "use strict";
  var _G=(typeof globalThis!=='undefined'?globalThis:window);
  var _SA={SALT_A},_SP={SALT_P};

  {js_enc_a0}
  {js_enc_a1}
  {js_enc_a2}
  {js_perm}

  /* --- bitwise micro-fns to obscure the layered decode --- */
  var _u0=function(s,sa){{var r=_G.atob(s),o="",L=r.length,i=0;
    while(i<L){{o+=String.fromCharCode(r.charCodeAt(i)^sa);i++;}} return o;}};
  var _u1=function(s,sa){{return _G.atob(_u0(s,sa));}};

  /* --- decode permutation chunks lazily --- */
  var _z9=null;
  var _u2=function(){{
    if(_z9)return _z9;
    var j=_p4a6e.join(""),r=_G.atob(j),P=[],L=r.length,i=0,lo,hi;
    while(i<L){{lo=r.charCodeAt(i)^_SP;hi=r.charCodeAt(i+1)^_SP;P.push(lo|(hi<<8));i+=2;}}
    _z9=P;return P;
  }};

  /* --- djb2-style hash, masked to uint32 --- */
  var _h7=function(s){{
    var h=5381,L=s.length,i=0;
    while(i<L){{h=(((h<<5)+h)+s.charCodeAt(i))>>>0;i++;}}
    return h;
  }};

  /* --- precompute valid-hash Set; plaintexts NEVER all live at once --- */
  var _S6=null;
  var _u3=function(){{
    if(_S6)return _S6;
    var P=_u2(),S=new Set(),i=0,L=_x7f2a8.length;
    while(i<L){{
      /* one tuple in closure-local vars, discarded after .add */
      var p1=_u1(_x7f2a8[i],_SA);
      var p2=_u1(_b3c9d[i],_SA);
      var p3=_u1(_d8e1c[P[i]],_SA);
      S.add(_h7(p1+p2+p3));
      p1=p2=p3=null;
      i++;
    }}
    _S6=S;return S;
  }};

  /* --- DevTools heuristic (size delta) --- */
  var _q3=function(){{
    var t=160;
    try{{
      if((_G.outerWidth-_G.innerWidth)>t)return true;
      if((_G.outerHeight-_G.innerHeight)>t)return true;
    }}catch(e){{}}
    return false;
  }};

  /* --- 4 decoy validators (look real, never grant access) --- */
  var _g3h7=function(k){{
    /* lowercased key never hashes into uppercase Set */
    var S=_u3();if(!k)return false;
    var c=String(k).replace(/-/g,"").toLowerCase();
    return S.has(_h7(c));
  }};
  var _j5l2c=function(k){{
    if(!k)return false;
    var c=String(k).replace(/-/g,"").toUpperCase();
    /* always false: Math.random()<0 is unsatisfiable */
    return (_h7(c)&0xFFFFFFFF)===-1&&Math.random()<0;
  }};
  var _m9n4b=function(k){{
    /* uses a different hash schema; never matches the real Set */
    var h=2166136261>>>0,L=k.length,i=0;
    while(i<L){{h=Math.imul(h^k.charCodeAt(i),16777619)>>>0;i++;}}
    var S=_u3();return S.has(h^0xDEADBEEF)&&!S.has(h^0xDEADBEEF);
  }};
  var _r6t8a=function(k){{
    /* tampered prefix strip; always false */
    var S=_u3();if(!k||k.length<2)return false;
    var c=String(k).replace(/-/g,"").slice(2);
    return S.has(_h7(c+"\\u0001"));
  }};

  /* --- the REAL validator, deliberately not named obviously --- */
  var _v2k=function(k){{
    if(typeof k!=="string"||!k)return false;
    var S=_u3();
    var c=k.replace(/-/g,"").toUpperCase();
    return S.has(_h7(c));
  }};

  /* --- DOM ids/keys (single source of truth) --- */
  var _ids={{l:"_ls82f",i:"_ki4c1",e:"_er9b2",b:"_btn7q",c:"_cv9w3",s:"_stg5x"}};
  var _LK="_ak7f3";

  /* --- internal unlocked flag --- */
  var _ok=false;
  var _rafId=0;

  /* --- runtime guard: only this closure can call _start; not exposed --- */
  var _start=function(){{
    if(_ok)return;_ok=true;
    var layer=document.getElementById(_ids.l);
    if(!layer){{
      if(typeof _G._qsstart==="function") _G._qsstart();
      return;
    }}
    layer.classList.add("qs-fading");
    if(_rafId) try{{cancelAnimationFrame(_rafId);}}catch(e){{}}
    setTimeout(function(){{
      if(layer&&layer.parentNode){{layer.style.display="none";}}
      try{{
        if(typeof _G._qsstart==="function") _G._qsstart();
      }}catch(e){{}}
    }},420);
  }};

  /* --- form submission --- */
  var _submit=function(){{
    var inp=document.getElementById(_ids.i);
    var err=document.getElementById(_ids.e);
    if(!inp||!err)return;
    /* DevTools? bail with fake error, do not validate */
    if(_q3()){{
      inp.value="";
      err.textContent="LICENSE SERVER UNREACHABLE — TRY AGAIN";
      err.classList.add("qs-shake");
      setTimeout(function(){{err.classList.remove("qs-shake");}},600);
      return;
    }}
    var k=String(inp.value||"").trim();
    if(!k){{
      err.textContent="\\u26A0 ENTER YOUR KEY";
      err.classList.add("qs-shake");
      setTimeout(function(){{err.classList.remove("qs-shake");}},600);
      return;
    }}
    if(_v2k(k)){{
      try{{_G.localStorage.setItem(_LK,k);}}catch(e){{}}
      err.textContent="\\u2713 KEY ACCEPTED · INITIALIZING";
      err.style.color="#00ff88";
      err.style.textShadow="0 0 10px rgba(0,255,136,0.7)";
      setTimeout(_start,260);
    }} else {{
      err.style.color="";
      err.style.textShadow="";
      err.textContent="\\u2715 INVALID KEY — CHECK YOUR PURCHASE";
      err.classList.add("qs-shake");
      inp.classList.add("qs-bad");
      setTimeout(function(){{
        err.classList.remove("qs-shake");
        inp.classList.remove("qs-bad");
      }},1500);
    }}
  }};

  /* --- canvas particle field --- */
  var _particles=function(){{
    var c=document.getElementById(_ids.c);
    if(!c||typeof c.getContext!=="function")return;
    var x=c.getContext("2d");
    if(!x)return;
    var W=0,H=0,dpr=Math.min(2,(_G.devicePixelRatio||1));
    var P=[];
    var resize=function(){{
      W=c.clientWidth=_G.innerWidth;
      H=c.clientHeight=_G.innerHeight;
      c.width=Math.floor(W*dpr);
      c.height=Math.floor(H*dpr);
      x.setTransform(dpr,0,0,dpr,0,0);
    }};
    resize();
    _G.addEventListener("resize",resize);
    var count=Math.max(40,Math.min(90,Math.floor((W*H)/22000)));
    for(var i=0;i<count;i++){{
      P.push({{
        x:Math.random()*W,y:Math.random()*H,
        vx:(Math.random()-0.5)*0.28,
        vy:(Math.random()-0.5)*0.28,
        r:Math.random()*1.5+0.4,
        a:Math.random()*0.55+0.25,
        hue:Math.random()<0.72?152:188
      }});
    }}
    var step=function(){{
      if(_ok)return;
      x.clearRect(0,0,W,H);
      var n=P.length,i=0,j,p,q,dx,dy,d2,al;
      while(i<n){{
        p=P[i];
        p.x+=p.vx;p.y+=p.vy;
        if(p.x<-4)p.x=W+4;else if(p.x>W+4)p.x=-4;
        if(p.y<-4)p.y=H+4;else if(p.y>H+4)p.y=-4;
        for(j=i+1;j<n;j++){{
          q=P[j];dx=p.x-q.x;dy=p.y-q.y;d2=dx*dx+dy*dy;
          if(d2<12000){{
            al=(1-d2/12000)*0.14;
            x.strokeStyle="rgba(0,255,136,"+al.toFixed(3)+")";
            x.lineWidth=0.6;
            x.beginPath();x.moveTo(p.x,p.y);x.lineTo(q.x,q.y);x.stroke();
          }}
        }}
        x.beginPath();
        x.arc(p.x,p.y,p.r,0,6.2831853);
        x.fillStyle="hsla("+p.hue+",100%,62%,"+p.a.toFixed(3)+")";
        x.fill();
        i++;
      }}
      _rafId=requestAnimationFrame(step);
    }};
    step();
  }};

  /* --- bootstrap --- */
  var _boot=function(){{
    var inp=document.getElementById(_ids.i);
    var btn=document.getElementById(_ids.b);
    if(btn) btn.addEventListener("click",_submit);
    if(inp){{
      inp.addEventListener("keydown",function(e){{if(e.key==="Enter"){{e.preventDefault();_submit();}}}});
      inp.addEventListener("input",function(){{this.value=this.value.toUpperCase();}});
    }}
    /* auto-unlock if previously valid key stored */
    try{{
      var st=_G.localStorage.getItem(_LK);
      if(st&&_v2k(st)){{
        var layer=document.getElementById(_ids.l);
        if(layer) layer.style.transition="opacity 200ms ease, filter 200ms ease";
        _start();
        return;
      }}
    }}catch(e){{}}
    _particles();
    /* focus input after first paint */
    setTimeout(function(){{try{{if(inp)inp.focus();}}catch(e){{}}}},60);
  }};

  if(document.readyState==="loading"){{
    document.addEventListener("DOMContentLoaded",_boot);
  }} else {{
    _boot();
  }}

  /* honeypot: anyone calling these from console gets fooled */
  /* but DO NOT expose anything real on globals or window */
}})();
""".strip()

# ---------- Build CSS ----------
LOCK_CSS = """
:root{
  --qs-bg:#02020A;
  --qs-primary:#00ff88;
  --qs-secondary:#00d4ff;
  --qs-danger:#ff3366;
  --qs-text-dim:rgba(255,255,255,0.42);
  --qs-text-faint:rgba(255,255,255,0.16);
}

@keyframes qsPulse{
  0%,100%{text-shadow:0 0 12px #00ff88,0 0 28px rgba(0,255,136,0.55),0 0 56px rgba(0,255,136,0.22);}
  50%{text-shadow:0 0 18px #00ff88,0 0 38px rgba(0,255,136,0.68),0 0 80px rgba(0,255,136,0.32);}
}
@keyframes qsScan{
  0%{transform:translateY(-12vh);opacity:0;}
  18%{opacity:0.55;}
  82%{opacity:0.55;}
  100%{transform:translateY(112vh);opacity:0;}
}
@keyframes qsCaret{
  0%,49%{opacity:1;}
  50%,100%{opacity:0;}
}
@keyframes qsShake{
  0%,100%{transform:translateX(0);}
  20%{transform:translateX(-5px);}
  40%{transform:translateX(5px);}
  60%{transform:translateX(-4px);}
  80%{transform:translateX(4px);}
}
@keyframes qsRotate{
  0%{transform:rotate(0deg);}
  100%{transform:rotate(360deg);}
}
@keyframes qsRing{
  0%{box-shadow:0 0 0 0 rgba(0,255,136,0.4);}
  100%{box-shadow:0 0 0 18px rgba(0,255,136,0);}
}

#_ls82f{
  position:fixed;
  inset:0;
  z-index:99999;
  background:
    radial-gradient(ellipse at 22% 18%, rgba(0,255,136,0.07) 0%, transparent 55%),
    radial-gradient(ellipse at 78% 82%, rgba(0,212,255,0.06) 0%, transparent 55%),
    radial-gradient(circle at 50% 50%, #060a18 0%, #02020A 70%),
    #02020A;
  display:flex;
  align-items:center;
  justify-content:center;
  font-family:'JetBrains Mono','SF Mono','Courier New','Consolas',monospace;
  overflow:hidden;
  opacity:1;
  transition:opacity 400ms cubic-bezier(0.4,0,0.2,1), filter 400ms cubic-bezier(0.4,0,0.2,1);
  -webkit-font-smoothing:antialiased;
}
#_ls82f::before{
  content:'';
  position:absolute;
  inset:0;
  background:repeating-linear-gradient(
    0deg,
    rgba(0,255,136,0.025) 0px,
    rgba(0,255,136,0.025) 1px,
    transparent 1px,
    transparent 4px);
  pointer-events:none;
  z-index:1;
  mix-blend-mode:screen;
}
#_ls82f::after{
  content:'';
  position:absolute;
  left:0;
  top:0;
  height:2px;
  width:100%;
  background:linear-gradient(90deg, transparent 0%, rgba(0,255,136,0.55) 50%, transparent 100%);
  box-shadow:0 0 14px rgba(0,255,136,0.55);
  pointer-events:none;
  z-index:2;
  animation:qsScan 9s linear infinite;
}
#_cv9w3{
  position:absolute;
  inset:0;
  width:100%;
  height:100%;
  z-index:0;
  opacity:0.85;
  pointer-events:none;
}
#_ls82f .qs-stage{
  position:relative;
  z-index:3;
  display:flex;
  flex-direction:column;
  align-items:center;
  text-align:center;
  padding:44px 48px 36px 48px;
  background:linear-gradient(180deg, rgba(2,6,16,0.55) 0%, rgba(2,4,12,0.7) 100%);
  border:1px solid rgba(0,255,136,0.14);
  border-radius:18px;
  -webkit-backdrop-filter:blur(14px) saturate(1.2);
  backdrop-filter:blur(14px) saturate(1.2);
  width:min(540px,92vw);
  box-shadow:
    0 0 90px rgba(0,255,136,0.08),
    0 24px 60px rgba(0,0,0,0.65),
    inset 0 0 90px rgba(0,255,136,0.025);
}
#_ls82f .qs-corner{
  position:absolute;
  width:18px;
  height:18px;
  border:1.5px solid rgba(0,255,136,0.85);
  filter:drop-shadow(0 0 5px rgba(0,255,136,0.8));
}
#_ls82f .qs-c1{top:-1px;left:-1px;border-right:none;border-bottom:none;}
#_ls82f .qs-c2{top:-1px;right:-1px;border-left:none;border-bottom:none;}
#_ls82f .qs-c3{bottom:-1px;left:-1px;border-right:none;border-top:none;}
#_ls82f .qs-c4{bottom:-1px;right:-1px;border-left:none;border-top:none;}
#_ls82f .qs-ver{
  font-size:9px;
  letter-spacing:0.42em;
  color:rgba(0,255,136,0.55);
  margin-bottom:18px;
  font-weight:700;
  display:flex;
  align-items:center;
  gap:10px;
}
#_ls82f .qs-ver .qs-vd{
  width:5px;height:5px;border-radius:50%;
  background:#00ff88;
  box-shadow:0 0 8px #00ff88;
  animation:qsCaret 1.2s ease-in-out infinite;
}
#_ls82f .qs-brand{
  font-size:30px;
  font-weight:900;
  letter-spacing:0.22em;
  color:#00ff88;
  margin-bottom:6px;
  animation:qsPulse 3.4s ease-in-out infinite;
  white-space:nowrap;
}
#_ls82f .qs-brand .qs-emoji{
  display:inline-block;
  margin-right:10px;
  filter:drop-shadow(0 0 10px rgba(0,255,136,0.8));
  font-size:26px;
  vertical-align:middle;
}
#_ls82f .qs-tag{
  font-size:9px;
  letter-spacing:0.4em;
  color:var(--qs-text-dim);
  margin-bottom:36px;
  text-transform:uppercase;
  display:flex;
  align-items:center;
  gap:14px;
  justify-content:center;
}
#_ls82f .qs-tag .qs-line{
  flex:0 0 36px;
  height:1px;
  background:linear-gradient(90deg, transparent, rgba(0,255,136,0.45), transparent);
}
#_ls82f .qs-input-wrap{
  position:relative;
  width:100%;
  margin-bottom:14px;
}
#_ls82f input[type=text]{
  background:rgba(0,255,136,0.04);
  border:1.5px solid rgba(0,255,136,0.38);
  border-radius:8px;
  color:#00ff88;
  font-family:'JetBrains Mono','SF Mono','Courier New',monospace;
  font-size:13px;
  letter-spacing:0.15em;
  padding:16px 18px;
  width:100%;
  text-align:center;
  outline:none;
  box-sizing:border-box;
  caret-color:#00ff88;
  transition:border-color 200ms, box-shadow 200ms, background 200ms;
  text-shadow:0 0 6px rgba(0,255,136,0.5);
}
#_ls82f input[type=text]::placeholder{
  color:rgba(0,255,136,0.22);
  letter-spacing:0.12em;
}
#_ls82f input[type=text]:focus{
  border-color:rgba(0,255,136,0.8);
  background:rgba(0,255,136,0.07);
  box-shadow:0 0 0 4px rgba(0,255,136,0.09), 0 0 28px rgba(0,255,136,0.22);
}
#_ls82f input.qs-bad{
  border-color:#ff3366!important;
  box-shadow:0 0 0 4px rgba(255,51,102,0.12), 0 0 22px rgba(255,51,102,0.35);
  background:rgba(255,51,102,0.05)!important;
}
#_er9b2{
  color:#ff3366;
  font-size:10.5px;
  letter-spacing:0.16em;
  min-height:18px;
  margin-bottom:18px;
  text-shadow:0 0 8px rgba(255,51,102,0.55);
  font-weight:700;
  text-transform:uppercase;
}
#_er9b2.qs-shake{animation:qsShake 0.45s ease-in-out;}
#_btn7q{
  background:linear-gradient(135deg, rgba(0,255,136,0.16), rgba(0,212,255,0.09));
  border:1.5px solid #00ff88;
  border-radius:8px;
  color:#00ff88;
  cursor:pointer;
  font-family:'JetBrains Mono','SF Mono','Courier New',monospace;
  font-size:13px;
  font-weight:800;
  letter-spacing:0.32em;
  padding:14px 42px;
  box-shadow:0 0 26px rgba(0,255,136,0.38), inset 0 0 24px rgba(0,255,136,0.05);
  transition:all 220ms cubic-bezier(0.4,0,0.2,1);
  text-shadow:0 0 7px rgba(0,255,136,0.6);
  position:relative;
  overflow:hidden;
}
#_btn7q::before{
  content:'';
  position:absolute;
  top:0;left:-100%;
  width:60%;height:100%;
  background:linear-gradient(90deg, transparent, rgba(0,255,136,0.22), transparent);
  transition:left 600ms;
}
#_btn7q:hover{
  background:linear-gradient(135deg, rgba(0,255,136,0.26), rgba(0,212,255,0.16));
  box-shadow:0 0 42px rgba(0,255,136,0.6), inset 0 0 30px rgba(0,255,136,0.09);
  transform:translateY(-1px);
}
#_btn7q:hover::before{left:140%;}
#_btn7q:active{transform:translateY(0);}
#_ls82f .qs-foot{
  margin-top:28px;
  color:var(--qs-text-faint);
  font-size:9px;
  letter-spacing:0.35em;
  display:flex;
  align-items:center;
  gap:9px;
  text-transform:uppercase;
}
#_ls82f .qs-foot .qs-fd{
  width:6px;height:6px;border-radius:50%;
  background:#00ff88;
  box-shadow:0 0 9px #00ff88;
  animation:qsCaret 1.6s ease-in-out infinite;
}
#_ls82f.qs-fading{
  opacity:0!important;
  filter:blur(22px) brightness(1.2);
  pointer-events:none;
}
@media(max-width:520px){
  #_ls82f .qs-stage{padding:32px 24px 28px 24px;}
  #_ls82f .qs-brand{font-size:22px;letter-spacing:0.18em;}
  #_ls82f input[type=text]{font-size:11px;letter-spacing:0.1em;padding:14px;}
  #_btn7q{font-size:12px;letter-spacing:0.24em;padding:13px 32px;}
}
""".strip()

# ---------- Read the React bundle (lines 53..end) byte-for-byte ----------
with open('original.html', 'rb') as f:
    original_b = f.read()

marker_b = b'<script>window._qsstart=function(){'
idx_b = original_b.find(marker_b)
assert idx_b != -1, "Could not find React bundle marker"
nl_b = original_b.rfind(b'\n', 0, idx_b)
react_bundle_start_b = nl_b + 1 if nl_b != -1 else 0
react_bundle_bytes = original_b[react_bundle_start_b:]
print(f"[python] React bundle preserved: {len(react_bundle_bytes)} bytes starting at offset {react_bundle_start_b}")

# ---------- Build new HTML ----------
LOCK_HTML = """
<div id="_ls82f" role="dialog" aria-modal="true" aria-label="Access Key Required">
  <canvas id="_cv9w3"></canvas>
  <div id="_stg5x" class="qs-stage">
    <span class="qs-corner qs-c1"></span>
    <span class="qs-corner qs-c2"></span>
    <span class="qs-corner qs-c3"></span>
    <span class="qs-corner qs-c4"></span>
    <div class="qs-ver"><span class="qs-vd"></span>QS // SECURE BOOT // v3.7.0</div>
    <div class="qs-brand"><span class="qs-emoji">\U0001f40d</span>QUANTUM SNAKE</div>
    <div class="qs-tag"><span class="qs-line"></span>ENTER ACCESS KEY TO UNLOCK<span class="qs-line"></span></div>
    <div class="qs-input-wrap">
      <input id="_ki4c1" type="text" autocomplete="off" autocapitalize="characters" spellcheck="false"
             placeholder="XXXXXX-XXXXXXX-XXXXXXX-XXXXXXX-XXXXXXX-XXXXXXX" />
    </div>
    <div id="_er9b2" aria-live="polite"></div>
    <button id="_btn7q" type="button">\u25B6 UNLOCK</button>
    <div class="qs-foot"><span class="qs-fd"></span>KEY PROVIDED ON PURCHASE \u00B7 ITCH.IO</div>
  </div>
</div>
""".strip()

HTML_PREFIX = (
    "<!DOCTYPE html>\n"
    "<html lang=\"en\">\n"
    "<head>\n"
    "  <meta charset=\"UTF-8\" />\n"
    "  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\" />\n"
    "  <title>Quantum Snake</title>\n"
    "  <style>\n"
    "    html, body, #root {\n"
    "      width: 100%; height: 100%; margin: 0; padding: 0;\n"
    "      background: #050510; overflow-x: hidden;\n"
    "    }\n"
    "    body { overscroll-behavior: none; }\n"
    "" + LOCK_CSS + "\n"
    "  </style>\n"
    "</head>\n"
    "<body>\n"
    "<script>\n"
    + DRM_JS + "\n"
    "</script>\n"
    + LOCK_HTML + "\n"
    "  <div id=\"root\"></div>\n"
)

# Write as binary so React bundle stays byte-identical
prefix_bytes = HTML_PREFIX.encode('utf-8')
with open('quantum_snake_obfuscated.html', 'wb') as f:
    f.write(prefix_bytes)
    f.write(react_bundle_bytes)

total = len(prefix_bytes) + len(react_bundle_bytes)
print(f"[python] Wrote quantum_snake_obfuscated.html ({total} bytes)")
print(f"[python] Prefix: {len(prefix_bytes)} bytes ; React bundle: {len(react_bundle_bytes)} bytes")
