import asyncio
import contextvars
import itertools
TASK_CONTEXT=contextvars.ContextVar('task_context',default={})
async def maybe_await(v): return await v if hasattr(v,'__await__') else v
class Handle:
 def __init__(self,i,n,a,k): self.id=i; self.task_name=n; self.args=a; self.kwargs=dict(k); self.status='queued'; self.value=None; self.error=None
 def result(self):
  if self.status=='failed': raise self.error
  if self.status!='succeeded': raise RuntimeError('task incomplete')
  return self.value
 def exception(self): return self.error

class Broker:
    def __init__(self,capacity=None):
     if capacity is not None and (type(capacity)is not int or capacity<1): raise ValueError("invalid capacity")
     self.capacity=capacity; self.tasks={}; self.pending=[]; self.all=[]; self.ids=itertools.count(1); self.hooks={"before":[],"after":[]}; self.closed=False; self.context={}; self.runs=0; self.metadata={}; self.enabled={}; self.per_task={}; self.fail_limit={}; self.fail_counts={}
    def register(self,n,f):
     if self.closed: raise RuntimeError("closed")
     if not isinstance(n,str) or not n: raise ValueError("name required")
     if n in self.tasks: raise ValueError("duplicate")
     if not callable(f): raise TypeError("callable required")
     self.tasks[n]=f; self.enabled[n]=True; return n
    def enqueue(self,n,*a,**k):
     if self.closed: raise RuntimeError("closed")
     if n not in self.tasks: raise KeyError(n)
     if not self.enabled[n]: raise RuntimeError("disabled")
     if n in self.fail_limit and self.fail_counts.get(n,0)>=self.fail_limit[n]: raise RuntimeError("failure limit")
     if self.capacity is not None and len(self.pending)>=self.capacity: raise OverflowError("full")
     if n in self.per_task and sum(h.task_name==n for h in self.pending)>=self.per_task[n]: raise OverflowError("task full")
     h=Handle(next(self.ids),n,a,k); self.pending.append(h); self.all.append(h); return h
    async def run_one(self):
     if not self.pending: return None
     h=self.pending.pop(0); h.status="running"; self.runs+=1; token=TASK_CONTEXT.set({"task_id":h.id,"task_name":h.task_name,**self.context})
     try:
      for f in tuple(self.hooks["before"]): await maybe_await(f(h))
      h.value=await maybe_await(self.tasks[h.task_name](*h.args,**h.kwargs)); h.status="succeeded"
     except Exception as e: h.error=e; h.status="failed"; self.fail_counts[h.task_name]=self.fail_counts.get(h.task_name,0)+1
     finally:
      try:
       for f in tuple(self.hooks["after"]): await maybe_await(f(h))
      finally: TASK_CONTEXT.reset(token)
     return h
    def pending_count(self): return len(self.pending)
    async def drain(self):
     out=[]
     while self.pending: out.append(await self.run_one())
     return out
    def task_names(self): return tuple(sorted(self.tasks))
    def result(self,h): return h.result()
    def unregister(self,n):
     if n not in self.tasks: raise KeyError(n)
     if any(h.task_name==n for h in self.pending): raise RuntimeError("pending")
     del self.tasks[n]; self.fail_limit.pop(n,None); self.fail_counts.pop(n,None)
    def set_failure_limit(self,n,limit):
     if n not in self.tasks: raise KeyError(n)
     if limit is not None and (type(limit)is not int or limit<1): raise ValueError("limit")
     if limit is None: self.fail_limit.pop(n,None)
     else: self.fail_limit[n]=limit
    def failure_count(self,n):
     if n not in self.tasks: raise KeyError(n)
     return self.fail_counts.get(n,0)
    def reset_failures(self,n):
     if n not in self.tasks: raise KeyError(n)
     return self.fail_counts.pop(n,0)
    def add_hook(self,p,f):
     if p not in self.hooks: raise ValueError("phase")
     if not callable(f): raise TypeError("callable")
     self.hooks[p].append(f)
    def failures(self): return tuple(h for h in self.all if h.status=="failed")
    def queued(self): return tuple(self.pending)
    def shutdown(self): self.closed=True
    def is_closed(self): return self.closed
    def cancel(self,h):
     if h.status!="queued": return False
     self.pending.remove(h); h.status="cancelled"; return True
    def register_alias(self,a,n):
     if n not in self.tasks: raise KeyError(n)
     return self.register(a,self.tasks[n])
    def clear(self):
     out=tuple(self.pending); self.pending.clear()
     for h in out: h.status="cancelled"
     return out
    def completed(self): return tuple(h for h in self.all if h.status in ("succeeded","failed"))
    def call_count(self,n=None): return sum(n is None or h.task_name==n for h in self.all)
    def available_capacity(self): return None if self.capacity is None else self.capacity-len(self.pending)
    def configure_capacity(self,c):
     if c is not None and (type(c)is not int or c<1): raise ValueError("capacity")
     if c is not None and len(self.pending)>c: raise ValueError("below pending")
     self.capacity=c
    def get_task(self,n): return self.tasks[n]
    def set_context(self,**k): self.context.update(k)
    def current_context(self): return TASK_CONTEXT.get()
    def run_count(self): return self.runs
    def task_status(self,h): return h.status
    def queued_for(self,n): return tuple(h for h in self.pending if h.task_name==n)
    def set_task_capacity(self,n,c):
     if n not in self.tasks: raise KeyError(n)
     if type(c)is not int or c<1: raise ValueError("capacity")
     self.per_task[n]=c
    def set_task_metadata(self,n,**k):
     if n not in self.tasks: raise KeyError(n)
     self.metadata.setdefault(n,{}).update(k)
    def task_metadata(self,n): return dict(self.metadata.get(n,{}))
    def remove_hook(self,p,f): self.hooks[p].remove(f)
    def handle(self,i): return next(h for h in self.all if h.id==i)
    async def run_until(self,h):
     while h.status=="queued": await self.run_one()
     return h
    def __enter__(self):
     if self.closed: raise RuntimeError("closed")
     return self
    def __exit__(self,*a): self.shutdown()
    async def __aenter__(self):
     if self.closed: raise RuntimeError("closed")
     return self
    async def __aexit__(self,*a): await self.aclose()
    async def aclose(self): self.clear(); self.shutdown()
    async def close_and_drain(self):
     self.shutdown()
     return await self.drain()
    def task_count(self): return len(self.tasks)
    def has_task(self,n): return n in self.tasks
    def clear_hooks(self,p): self.hooks[p].clear()
    def task_ids(self): return tuple(h.id for h in self.all)
    def task_arguments(self,h): return h.args,dict(h.kwargs)
    def disable(self,n):
     if n not in self.tasks: raise KeyError(n)
     self.enabled[n]=False
    def enable(self,n):
     if n not in self.tasks: raise KeyError(n)
     self.enabled[n]=True
    def exception(self,h): return h.exception()
