import re
from difflib import SequenceMatcher
from collections import Counter
STOP=set('the a an and or to of in is are was were be been that this it as by for on with from at which who can could would should may has have had not but their they its'.split())
def words(s): return re.findall(r"[\w]+(?:['’-][\w]+)*",s.lower())
def chunks(s): return [x.strip() for x in re.split(r'(?<=[.!?])\s+|\n+',s) if x.strip()]
def terms(s): return [w for w in words(s) if w not in STOP and len(w)>2]
def similarity(a,b):
    x,y=words(a),words(b)
    return SequenceMatcher(None,x,y,autojunk=False).ratio() if x and y else 0.0
def coverage(a,b):
    x,y=Counter(terms(a)),Counter(terms(b))
    return sum((x&y).values())/sum(x.values()) if x else similarity(a,b)
def gaps(s,fraction):
    tokens=re.findall(r"[\w]+(?:['’-][\w]+)*|[^\w]+",s)
    candidates=[i for i,t in enumerate(tokens) if t.lower() not in STOP and t.isalnum() and len(t)>2]
    if not candidates: return tokens,[]
    n=max(1,round(len(candidates)*fraction))
    return tokens,[candidates[min(len(candidates)-1,int(j*len(candidates)/n))] for j in range(n)]
