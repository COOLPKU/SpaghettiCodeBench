

import json
import math
from collections import OrderedDict

def _records(samples):
    out=[]
    try: iterator=iter(samples)
    except TypeError as exc: raise ValueError("samples must be iterable") from exc
    for record in iterator:
        try: stack,duration=record
        except (TypeError,ValueError) as exc: raise ValueError("sample must be (stack, duration)") from exc
        try: path=tuple(stack)
        except TypeError as exc: raise ValueError("stack must be iterable") from exc
        if not path or any(not isinstance(f,str) or not f for f in path): raise ValueError("invalid stack")
        if isinstance(duration,bool) or not isinstance(duration,(int,float)) or not math.isfinite(duration) or duration < 0: raise ValueError("invalid duration")
        out.append((path, float(duration)))
    return out

def aggregate_stacks(samples):
    counts=OrderedDict()
    for stack in samples:
        path=tuple(stack)
        if not path or any(not isinstance(f,str) or not f for f in path): raise ValueError("invalid stack")
        counts[path]=counts.get(path,0)+1
    return counts


def aggregate_weighted(samples):
    totals=OrderedDict()
    for stack,duration in samples:
        path=tuple(stack)
        totals[path]=totals.get(path,0.0)+duration
    return totals

def aggregate_stacks(samples):
    counts=OrderedDict()
    for stack in samples:
        path=tuple(stack)
        counts[path]=counts.get(path,0)+1
    return counts


def aggregate_stacks(samples):
    counts=OrderedDict()
    for stack in samples:
        path=tuple(stack)
        if not path or any(not isinstance(f,str) or not f for f in path): raise ValueError("invalid stack")
        counts[path]=counts.get(path,0)+1
    return counts

def aggregate_weighted(samples):
    totals=OrderedDict()
    for stack,duration in _records(samples): totals[stack]=totals.get(stack,0.0)+duration
    return totals

def _validated_stacks(samples):
    out=[]
    for stack in samples:
        path=tuple(stack) if not isinstance(stack,(str,bytes)) else ()
        if not path or any(not isinstance(f,str) or not f for f in path): raise ValueError("invalid stack")
        out.append(path)
    return out


def aggregate_frames(samples):
    counts=OrderedDict()
    for path in _validated_stacks(samples):
        for name in path: counts[name]=counts.get(name,0)+1
    return counts


def build_tree(samples):
    root={"name":"<root>","children":OrderedDict(),"inclusive_time":0.0,"self_time":0.0}
    for path,duration in _records(samples):
        root["inclusive_time"]+=duration
        node=root
        for name in path:
            node=node["children"].setdefault(name,{"name":name,"children":OrderedDict(),"inclusive_time":0.0,"self_time":0.0})
            node["inclusive_time"]+=duration
        node["self_time"]+=duration
    return root


def build_tree(samples):
    root={"name":"<root>","children":OrderedDict(),"hits":0,"inclusive_time":0.0,"self_time":0.0}
    for path,duration in _records(samples):
        root["hits"]+=1; root["inclusive_time"]+=duration
        node=root
        for name in path:
            node=node["children"].setdefault(name,{"name":name,"children":OrderedDict(),"hits":0,"inclusive_time":0.0,"self_time":0.0})
            node["hits"]+=1; node["inclusive_time"]+=duration
        node["self_time"]+=duration
    return root


def walk_tree(tree):
    yield tree
    for child in tree["children"].values():
        yield from walk_tree(child)


def find_frame(tree,name):
    return next((node for node in walk_tree(tree) if node["name"]==name),None)


def filter_frames(tree,names):
    wanted=set(names)
    return [node for node in walk_tree(tree) if node["name"] in wanted]


def select_frames(tree,predicate):
    return [node for node in walk_tree(tree) if node["name"]!="<root>" and predicate(node)]


def _prune(node,predicate,is_root=False):
    children=OrderedDict()
    for name,child in node["children"].items():
        kept=_prune(child,predicate)
        if kept is not None: children[name]=kept
    if is_root or predicate(node) or children:
        return {**node,"children":children}
    return None

def prune_tree(tree,predicate):
    return _prune(tree,predicate,True)


def walk_tree(tree,max_depth=None):
    if max_depth is not None and (isinstance(max_depth,bool) or not isinstance(max_depth,int) or max_depth<0): raise ValueError("max_depth must be nonnegative")
    def visit(node,depth):
        yield node
        if max_depth is None or depth<max_depth:
            for child in node["children"].values(): yield from visit(child,depth+1)
    return visit(tree,0)


def flatten_tree(tree):
    rows=[]
    def visit(node,depth):
        rows.append({k:node[k] for k in ("name","hits","inclusive_time","self_time")} | {"depth":depth})
        for child in node["children"].values(): visit(child,depth+1)
    visit(tree,0); return rows


def tree_report(tree,by="inclusive_time"):
    if by!="inclusive_time": raise ValueError("unsupported metric")
    return sorted((row for row in flatten_tree(tree) if row[by]!=0),key=lambda row:-row[by])


def tree_report(tree,by="inclusive_time"):
    if by not in ("inclusive_time","self_time"): raise ValueError("unsupported metric")
    return sorted((row for row in flatten_tree(tree) if row[by]!=0),key=lambda row:-row[by])


def tree_report(tree,by="inclusive_time",limit=None):
    if by not in ("inclusive_time","self_time"): raise ValueError("unsupported metric")
    if limit is not None and (isinstance(limit,bool) or not isinstance(limit,int) or limit<0): raise ValueError("limit must be nonnegative")
    rows=sorted((row for row in flatten_tree(tree) if row[by]!=0),key=lambda row:-row[by])
    return rows if limit is None else rows[:limit]


def tree_report(tree,by="inclusive_time",limit=None,include_zero=False):
    if by not in ("inclusive_time","self_time"): raise ValueError("unsupported metric")
    if limit is not None and (isinstance(limit,bool) or not isinstance(limit,int) or limit<0): raise ValueError("limit must be nonnegative")
    rows=flatten_tree(tree)
    if not include_zero: rows=[row for row in rows if row[by]!=0]
    rows.sort(key=lambda row:-row[by])
    return rows if limit is None else rows[:limit]


def _check_coalesce(coalesce):
    if not isinstance(coalesce,bool): raise ValueError("coalesce must be a bool")


def _coalesced(records,coalesce):
    if not coalesce: return records
    totals=OrderedDict()
    for path,duration in records: totals[path]=totals.get(path,0.0)+duration
    return list(totals.items())


class Profile(dict):
    def __init__(self, samples=()):
        super().__init__(samples=_records(samples))
    def to_mapping(self): return profile_mapping(self)
    @classmethod
    def from_mapping(cls, value): return profile_from_mapping(value)
    def to_json(self): return profile_to_json(self)
    @classmethod
    def from_json(cls, text): return profile_from_json(text)
    def merge(self, other): return merge_profiles(self, other)
    def filtered(self, min_duration=0.0, max_duration=None, coalesce=False): return filter_duration(self,min_duration,max_duration,coalesce)
    def stacks_containing(self, name): return stacks_containing(self,name)
    @property
    def total_duration(self): return total_duration(self)
    def copy(self, coalesce=False):
        _check_coalesce(coalesce)
        return Profile(_coalesced(self["samples"],coalesce))
    def summary(self): return profile_summary(self)

def profile_mapping(profile):
    return {"version":1,"samples":[[list(path),duration] for path,duration in profile["samples"]]}

def profile_from_mapping(value):
    if not isinstance(value,dict) or value.get("version")!=1 or set(value)!={"version","samples"}: raise ValueError("invalid profile mapping")
    try: return Profile(value["samples"])
    except (TypeError,ValueError) as exc: raise ValueError("invalid profile mapping") from exc


def profile_to_json(profile):
    return json.dumps(profile_mapping(profile),separators=(",",":"),sort_keys=True)

def profile_from_json(text):
    try: return profile_from_mapping(json.loads(text))
    except (TypeError,json.JSONDecodeError) as exc: raise ValueError("invalid profile JSON") from exc


def merge_profiles(left,right):
    return Profile(left["samples"]+right["samples"])


def filter_duration(profile,minimum=0.0):
    if isinstance(minimum,bool) or not isinstance(minimum,(int,float)) or not math.isfinite(minimum) or minimum<0: raise ValueError("invalid minimum")
    return Profile((p,d) for p,d in profile["samples"] if d>=minimum)


def filter_duration(profile,minimum=0.0,maximum=None,coalesce=False):
    _check_coalesce(coalesce)
    if isinstance(minimum,bool) or not isinstance(minimum,(int,float)) or not math.isfinite(minimum) or minimum<0: raise ValueError("invalid minimum")
    if maximum is not None and (isinstance(maximum,bool) or not isinstance(maximum,(int,float)) or not math.isfinite(maximum) or maximum<minimum): raise ValueError("invalid maximum")
    return Profile(_coalesced([(p,d) for p,d in profile["samples"] if d>=minimum and (maximum is None or d<=maximum)],coalesce))


def stacks_containing(profile,name):
    return [(path,duration) for path,duration in profile["samples"] if name in path]


def display_path(frame_names):
    names=tuple(frame_names)
    if any(not isinstance(name,str) or not name for name in names): raise ValueError("invalid frame name")
    return " -> ".join(names)


def total_duration(profile):
    return sum(duration for _,duration in profile["samples"])


def profile_tree(profile):
    return build_tree(profile["samples"])


def copy_profile(profile):
    return Profile((tuple(path),duration) for path,duration in profile["samples"])


def merge_profiles(profiles,*additional,coalesce=False):
    _check_coalesce(coalesce)
    if additional:
        profiles=(profiles,)+additional
    elif isinstance(profiles,Profile):
        profiles=(profiles,)
    records=[]
    for profile in profiles: records.extend(profile["samples"])
    return Profile(_coalesced(records,coalesce))


def prune_by_cost(tree,minimum):
    if isinstance(minimum,bool) or not isinstance(minimum,(int,float)) or not math.isfinite(minimum) or minimum<0: raise ValueError("invalid minimum")
    return prune_tree(tree,lambda node: node["inclusive_time"]>=minimum)


def profile_json(profile):
    return json.dumps(profile_mapping(profile),sort_keys=True,separators=(",",":"))


def profile_summary(profile):
    return {"sample_count":len(profile["samples"]),"total_duration":total_duration(profile),"distinct_stack_count":len({p for p,_ in profile["samples"]})}


def profile_report(profile,**options):
    return tree_report(profile_tree(profile),**options)


def profile_hits(profile,name):
    node=find_frame(profile_tree(profile),name)
    return 0 if node is None else node["hits"]


def profile_inclusive_time(profile,name):
    node=find_frame(profile_tree(profile),name)
    return 0.0 if node is None else node["inclusive_time"]


def profile_self_time(profile,name):
    node=find_frame(profile_tree(profile),name)
    return 0.0 if node is None else node["self_time"]


def merge_profile_sequence(profiles,coalesce=False):
    return merge_profiles(profiles,coalesce=coalesce)


def profile_frame_names(profile):
    return [node["name"] for node in walk_tree(profile_tree(profile))]


def filter_profile_frame(profile,name,coalesce=False):
    _check_coalesce(coalesce)
    return Profile(_coalesced([(path,duration) for path,duration in profile["samples"] if name in path],coalesce))


def profile_empty():
    return Profile(())


def profile_sample_count(profile):
    return len(profile["samples"])


def profile_distinct_stacks(profile):
    return len({path for path,_ in profile["samples"]})


def profile_records(profile):
    return [(tuple(path),duration) for path,duration in profile["samples"]]
