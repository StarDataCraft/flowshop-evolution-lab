"""Human-designed baselines expressed in FlowDSL (IG_RS also exists natively in C)."""
def metro(T): return ["-",["neg",["LNR"]],["*",["DELTA"],["c",round(10/T,4)]]]
FF=["GAPIN"]  # least front idle time among tied positions
def ig(d=4,T=.4,partial=False,tie=None,ls=True):
    L=["LSINS",0,0,0,tie,None]
    loop=[["REMOVE",0,["c",d],None]]+([["EVAL"],L] if partial else [])+[["INSERT",0,0,tie]]+([L] if ls else [])+[["ACCEPT",metro(T)]]
    return {"init":[["SORT",["TOT"]],["INSERT",0,0,tie],L],"loop":loop}
BASE={
 "Palmer+insertion":{"init":[["SORT",["SLOPE"]],["INSERT",0,0,None]],"loop":[]},
 "NEH":{"init":[["SORT",["TOT"]],["INSERT",0,0,None]],"loop":[]},
 "NEH+idle-tie":{"init":[["SORT",["TOT"]],["INSERT",0,0,FF]],"loop":[]},
 "NEH+LS":{"init":[["SORT",["TOT"]],["INSERT",0,0,None],["LSINS",0,0,0,None,None]],"loop":[]},
 "ILS (swap kick)":{"init":[["SORT",["TOT"]],["INSERT",0,0,None],["LSINS",0,0,0,None,None]],"loop":[["SHAKE",3],["EVAL"],["LSINS",0,0,0,None,None],["ACCEPT",metro(.4)]]},
 "IG_RS (2007)":ig(4,.4),
 "IG_RS +tie":ig(4,.4,tie=FF),
 "IG_ALL (2017)":ig(2,.7,True),
 "IG_ALL +tie":ig(2,.7,True,FF)}
