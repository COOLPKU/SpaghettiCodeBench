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

def format_content_type(media_type, parameters=None):
    name,existing=_parse(media_type)
    if existing: raise ValueError("media type has parameters")
    pieces=[name]
    for k,v in (parameters or {}).items():
        if not isinstance(k,str) or not isinstance(v,str): raise TypeError("strings required")
        if not _TOKEN.fullmatch(k) or any(ord(c)<32 or ord(c)==127 for c in v): raise ValueError("invalid parameter")
        if not _TOKEN.fullmatch(v): v="\""+v.replace("\\","\\\\").replace("\"","\\\"")+"\""
        pieces.append(k.lower()+"="+v)
    return "; ".join(pieces)

def parse_accept(value):
    if value is None or isinstance(value,str) and not value.strip(): return [("*/*",1.0)]
    if not isinstance(value,str): raise TypeError("Accept must be string")
    result=[]
    for entry in _split(value,","):
        media,p=_parse(entry,True); q=p.get("q","1")
        if not re.fullmatch(r"(?:0(?:\.[0-9]{0,3})?|1(?:\.0{0,3})?)",q): raise ValueError("invalid q")
        result.append((media,float(q)))
    return result

def is_media_type_compatible(actual,expected):
    actual,_=_parse(actual); expected,_=_parse(expected,True)
    a,b=actual.split("/"); x,y=expected.split("/")
    if x!="*" and x!=a: return False
    if y=="*": return True
    if y.startswith("*+"): return b.endswith(y[1:]) and len(b)>len(y)-1
    return b==y

def media_type_quality(media_type, accept):
    candidate,_=_parse(media_type); a,b=candidate.split("/"); best=(-1,0.)
    for rng,q in parse_accept(accept):
        x,y=rng.split("/")
        if not is_media_type_compatible(candidate,rng): continue
        rank=3 if rng==candidate else 2 if y.startswith("*+") else 1 if y=="*" else 0
        if rank>best[0]: best=(rank,q)
    return best[1]

def negotiate_content_type(available, accept):
    chosen=None; best=(0.,-1)
    for offered in available:
        q=media_type_quality(offered,accept); ranges=parse_accept(accept); rank=max((3 if r==_parse(offered)[0] else 2 if "/*+" in r else 1 if r.endswith("/*") else 0 for r,v in ranges if is_media_type_compatible(offered,r) and v==q),default=-1)
        if q>0 and (q,rank)>best: chosen=offered; best=(q,rank)
    return chosen

class SchemaRegistry:
    def __init__(self): self._schemas={}; self._media_types={}
    def register(self,name,schema,media_type=None):
        import copy
        if not isinstance(name,str) or not name: raise ValueError("invalid name")
        if name in self._schemas: raise ValueError("duplicate schema")
        if not isinstance(schema,dict): raise TypeError("schema must be object")
        if media_type is not None: _offers([media_type])
        self._schemas[name]=copy.deepcopy(schema); self._media_types[name]=media_type
        return self
    def media_type(self,name):
        if name not in self._schemas: raise KeyError(name)
        return self._media_types[name]
    def get(self,name):
        import copy
        return copy.deepcopy(self._schemas[name])
    def validate(self,name,value): return validate(value,self.get(name))

def accepts_json(media_type):
    return is_media_type_compatible(media_type,"application/json") or is_media_type_compatible(media_type,"application/*+json")

def require_request_media_type(headers,supported):
    value=next((v for k,v in headers.items() if k.lower()=="content-type"),None)
    if value is None: raise ValueError("missing Content-Type")
    if not any(is_media_type_compatible(value,x) for x in supported): raise ValueError("unsupported Content-Type")
    return value

def require_response_type(available,accept):
    result=negotiate_content_type(available,accept)
    if result is None: raise ValueError("no acceptable representation")
    return result

def validate(value,schema):
 errors=[]
 if schema.get('type')!='object': return errors
 if not isinstance(value,dict): return ['expected object']
 props=schema.get('properties',{}); errors.extend('missing required field: '+k for k in schema.get('required',[]) if k not in value)
 if schema.get('additionalProperties') is False: errors.extend('unknown field: '+k for k in value if k not in props)
 types={'string':lambda x:isinstance(x,str),'integer':lambda x:isinstance(x,int) and not isinstance(x,bool),'number':lambda x:isinstance(x,(int,float)) and not isinstance(x,bool),'boolean':lambda x:isinstance(x,bool),'null':lambda x:x is None}
 for k,v in value.items():
  spec=props.get(k,{}); t=spec.get('type')
  if t in types and not types[t](v): errors.append('field '+k+' must be '+t)
  if 'enum' in spec and v not in spec['enum']: errors.append('field '+k+' is not an allowed value')
  if isinstance(v,str):
   if len(v)<spec.get('minLength',0): errors.append('field '+k+' is too short')
   if 'maxLength' in spec and len(v)>spec['maxLength']: errors.append('field '+k+' is too long')
  if isinstance(v,(int,float)) and not isinstance(v,bool):
   if 'minimum' in spec and v<spec['minimum']: errors.append('field '+k+' is below minimum')
   if 'maximum' in spec and v>spec['maximum']: errors.append('field '+k+' is above maximum')
  if isinstance(v,list) and "minItems" in spec and len(v)<spec["minItems"]: errors.append("field "+k+" has too few items")
  if isinstance(v,list) and "maxItems" in spec and len(v)>spec["maxItems"]: errors.append("field "+k+" has too many items")
  if isinstance(v,str) and "pattern" in spec and re.search(spec["pattern"],v) is None: errors.append("field "+k+" does not match pattern")
 return errors

def parse_json_request(body,content_type,registry,schema_name):
    import json
    if not accepts_json(content_type): raise ValueError("unsupported request media type")
    value=json.loads(body.decode("utf-8") if isinstance(body,bytes) else body)
    errors=registry.validate(schema_name,value)
    if errors: raise ValueError("; ".join(errors))
    return value

def _offers(offers):
    if isinstance(offers,str) or not isinstance(offers,(list,tuple)): raise TypeError("offers must be a list or tuple")
    if not offers: raise ValueError("no offers")
    for offer in offers:
        if parse_content_type(offer)[1]: raise ValueError("offer has parameters")
    return list(offers)

def make_json_response(value,accept,offers=("application/json",)):
    import json
    media=require_response_type(_offers(offers),accept)
    return media,json.dumps(value,separators=(",",":"),ensure_ascii=False).encode("utf-8")

def error_response(message):
    import json
    return 400,{"Content-Type":"application/json"},json.dumps({"error":str(message)},separators=(",",":" )).encode()

def success_response(value,accept,offers=("application/json",)):
    media,body=make_json_response(value,accept,offers)
    return 200,{"Content-Type":media,"Content-Length":str(len(body))},body

def content_type_charset(value,default="utf-8"):
    import codecs
    return codecs.lookup(parse_content_type(value)[1].get("charset",default)).name

def negotiate_headers(available,headers):
    accept=next((v for k,v in headers.items() if k.lower()=="accept"),None)
    return negotiate_content_type(available,accept)

def media_type_suffix(value):
    subtype=parse_content_type(value)[0].split("/",1)[1]
    head,sep,tail=subtype.rpartition("+")
    return tail if sep and head and tail else None

def replace_content_type_parameters(value,updates):
    media,params=parse_content_type(value)
    for name,item in updates.items():
        if not isinstance(name,str): raise TypeError("parameter name")
        if not _TOKEN.fullmatch(name): raise ValueError("parameter name")
        if item is None: params.pop(name.lower(),None)
        else: params[name.lower()]=item
    return format_content_type(media,params)

def example_from_schema(schema):
    import copy
    if "example" in schema: return copy.deepcopy(schema["example"])
    if schema.get("enum"): return copy.deepcopy(schema["enum"][0])
    if schema.get("type")=="object": return {k:example_from_schema(v) for k,v in schema.get("properties",{}).items()}
    return {"string":"","integer":0,"number":0.0,"boolean":False,"array":[],"null":None}.get(schema.get("type"))

def make_validated_response(value,registry,schema_name,accept):
    errors=registry.validate(schema_name,value)
    if errors: return error_response("; ".join(errors))
    registered=registry.media_type(schema_name)
    return success_response(value,accept,("application/json",) if registered is None else (registered,"application/json"))

def parse_json_value(text):
    import json
    return json.loads(text)
