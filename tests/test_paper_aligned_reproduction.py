from verified_tool_calls_reproduction.reproduction import run_reproduction_paper_aligned as r

def test_delayed_polling():
 w=r.World(max_delayed_reads=3)
 assert r.run_action(w,"a",("x",),"delayed_visibility","verify_before_retry","k")==("success",1,4,7)

def test_poll_limit(monkeypatch):
 monkeypatch.setattr(r,"MAX_VERIFICATION_POLLS",2)
 w=r.World(max_delayed_reads=5)
 assert r.run_action(w,"a",("x",),"delayed_visibility","verify_before_retry","k")==("unresolved",1,2,1)

def test_verification_only_does_not_retry():
 class W:
  def __init__(self): self.calls=0
  def apply(self,*args,**kwargs): self.calls+=1; return "ambiguous"
  def verify(self,*args): return "false"
 w=W()
 assert r.run_action(w,"a",("x",),"timeout","verification_only","k")==("failure",1,1,0)
 assert w.calls==1

def test_verify_before_retry_retries_after_false():
 class W:
  def __init__(self): self.calls=0
  def apply(self,*args,**kwargs): self.calls+=1; return "ambiguous" if self.calls==1 else "success"
  def verify(self,*args): return "false"
 w=W()
 assert r.run_action(w,"a",("x",),"timeout","verify_before_retry","k")==("success",2,1,0)
 assert w.calls==2
