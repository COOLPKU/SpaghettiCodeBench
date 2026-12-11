import re

_TOKEN = re.compile(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+\Z")

def _split(value, sep):
    if not isinstance(value, str): raise TypeError("header must be a string")
    if "\r" in value or "\n" in value: raise ValueError("line break")
    out=[]; start=0; quote=False; escape=False
    for i,c in enumerate(value):
        if escape: escape=False
        elif quote and c == "\\": escape=True
        elif c == '"': quote=not quote
        elif c == sep and not quote: out.append(value[start:i].strip()); start=i+1
    if quote or escape: raise ValueError("unterminated quoted value")
    out.append(value[start:].strip()); return out

def _parse(value, ranges=False):
    parts=_split(value, ";"); media=parts[0].lower(); a,slash,b=media.partition("/")
    if not slash or not _TOKEN.fullmatch(a) or not _TOKEN.fullmatch(b): raise ValueError("invalid media type")
    if "*" in media and not (ranges and ((a,b)==("*","*") or (a!="*" and (b=="*" or b.startswith("*+") and len(b)>2)))): raise ValueError("invalid media range")
    params={}
    for part in parts[1:]:
        name,eq,raw=part.partition("="); name=name.strip().lower(); raw=raw.strip()
        if not eq or not _TOKEN.fullmatch(name) or not raw: raise ValueError("invalid parameter")
        if raw.startswith('"'):
            if len(raw)<2 or not raw.endswith('"'): raise ValueError("invalid quoted parameter")
            inner=raw[1:-1]; decoded=[]; i=0
            while i<len(inner):
                if inner[i]=='\\':
                    i+=1
                    if i==len(inner): raise ValueError("invalid escape")
                elif inner[i]=='"': raise ValueError("invalid quote")
                decoded.append(inner[i]); i+=1
            val=''.join(decoded)
        else:
            if not _TOKEN.fullmatch(raw): raise ValueError("invalid parameter value")
            val=raw
        params[name]=val
    return media,params

def parse_content_type(value):
    return _parse(value)
