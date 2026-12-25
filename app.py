import streamlit as st
import streamlit.components.v1 as components
import json, html, random, datetime
from engine import chunks, gaps, similarity, coverage
st.set_page_config(page_title="ECHO · Recall Studio",page_icon="◉",layout="wide")
st.markdown("""<style>h1,h2,h3{font-family:Georgia,serif;letter-spacing:-.025em}.stButton button{border-radius:12px}.hero{padding:24px;border:1px solid #d8d7cc;border-radius:20px;background:#fffdf8;margin-bottom:20px}.eyebrow{letter-spacing:.18em;font-size:11px;color:#69657c}</style>""",unsafe_allow_html=True)
S=st.session_state
for k,v in dict(library={},active=None,stage=0,level=0,idx=0,feedback=None,run=0,page="Library").items():
    if k not in S:S[k]=v
def start(key):
    S.active=key;S.stage=0;S.level=0;S.idx=0;S.feedback=None;S.run+=1
def open_studio(key):
    start(key);S.page="Studio"
def advance():
    S.stage+=1;S.idx=0;S.feedback=None;st.rerun()
st.sidebar.title("ECHO.")
st.sidebar.caption("THE RECALL STUDIO")
page=st.sidebar.radio("Workspace",["Studio","Library","Review"],key="page")
if S.library:
    st.sidebar.download_button("Export library",json.dumps(S.library,ensure_ascii=False,indent=2),"echo-library.json","application/json")
with st.sidebar.expander("Restore saved library"):
    upload=st.file_uploader("JSON backup",type=["json"])
    if st.button("Restore") and upload:
        try:
            data=json.load(upload)
            if not isinstance(data,dict) or not all(isinstance(v,dict) and isinstance(v.get("answer"),str) and v["answer"].strip() for v in data.values()):raise ValueError("Invalid library")
            S.library.update(data);st.success("Restored")
        except Exception as e:st.error(str(e))
if page=="Library" or S.active is None:
    st.title("Your answer library")
    with st.form("new"):
        title=st.text_input("Answer title");subject=st.selectbox("Subject",["Law","Psychology","Sociology","Other"]);question=st.text_input("Exam question (optional)");marks=st.number_input("Maximum marks",1,100,30);answer=st.text_area("Paste your model answer",height=260);submitted=st.form_submit_button("Save answer")
    if submitted:
        if not title.strip() or not answer.strip():st.error("Enter a title and answer.")
        else:
            S.library[title]={"answer":answer,"subject":subject,"question":question,"marks":marks};st.success("Saved. Select Study below.")
    for key in list(S.library):
        a,b=st.columns([4,1]);a.write(key)
        b.button("Study",key="study"+key,on_click=open_studio,args=(key,))
    st.stop()
if page=="Review":
    st.title("Review queue");today=datetime.date.today().isoformat()
    for key,item in sorted(S.library.items(),key=lambda p:p[1].get("due","")):
        st.write(key+" — "+("Due now" if item.get("due","")<=today else item["due"]))
        st.button("Review",key="review"+key,on_click=open_studio,args=(key,))
    st.stop()
item=S.library[S.active];answer=item["answer"];parts=chunks(answer);run=S.run
st.markdown(f'<div class="hero"><div class="eyebrow">FOCUSED STUDY SESSION</div><h1>{html.escape(S.active)}</h1>Recognition → independent recall</div>',unsafe_allow_html=True)
stages=["Absorb","Reconstruct","Retrieve","Connect","Compress","Echo","Evaluate","Retain"];stage=S.stage
st.progress(min(1,(stage+1)/8),text=f"{min(stage+1,8)} / 8 · {stages[min(stage,7)]}")
st.sidebar.button("Restart session",on_click=start,args=(S.active,))
if stage==0:
    st.subheader("Listen three times");st.write(answer)
    payload=json.dumps(answer).replace("<","\\u003c")
    components.html("""<button id="play">▶ Listen ×3</button> <button onclick="speechSynthesis.cancel()">Stop</button> <label>Speed <input id="speed" type="range" min="0.7" max="1.3" step="0.1" value="1"></label><p id="status"></p><script>let text="""+payload+""";document.getElementById('play').onclick=()=>{if(!('speechSynthesis' in window)){document.getElementById('status').textContent='Audio unavailable';return}speechSynthesis.cancel();let i=0;function next(){if(i===3){document.getElementById('status').textContent='Three passes complete';return}i++;let u=new SpeechSynthesisUtterance(text);u.lang='en-GB';u.rate=Number(document.getElementById('speed').value);document.getElementById('status').textContent='Pass '+i+' / 3';u.onend=next;speechSynthesis.speak(u)}next()}</script>""",height=110)
    if st.checkbox("I completed three listening or reading passes",key=f"listen{run}"):
        if st.button("Begin reconstruction"):advance()
elif stage==1:
    fraction=[.2,.4,.6,.8][S.level];part=parts[S.idx];tokens,chosen=gaps(part,fraction)
    st.subheader(f"{int(fraction*100)}% gap challenge · {S.idx+1}/{len(parts)}");st.write("".join(f" [{chosen.index(i)+1}] " if i in chosen else t for i,t in enumerate(tokens)))
    with st.form(f"g{run}-{S.level}-{S.idx}"):
        values=[st.text_input(f"Gap {j+1}",key=f"g{run}-{S.level}-{S.idx}-{j}") for j in range(len(chosen))];check=st.form_submit_button("Check gaps")
    if check:S.feedback=[(v,tokens[i],v.strip().casefold()==tokens[i].casefold()) for v,i in zip(values,chosen)]
    if S.feedback is not None:
        for v,t,ok in S.feedback:(st.success if ok else st.error)(f'{v or "Blank"} → {t}')
        if all(x[2] for x in S.feedback):
            if st.button("Next challenge"):
                S.feedback=None;S.idx+=1
                if S.idx==len(parts):S.idx=0;S.level+=1
                if S.level==4:advance()
                st.rerun()
        else:st.caption("Correct the gaps and check again.")
elif stage in (2,3):
    i=S.idx;target=parts[i];st.subheader(f"Card {i+1} / {len(parts)}")
    if stage==2:
        cue=" ".join(target.split()[:min(3,max(1,len(target.split())//3))]);st.write(f"Complete the idea: **{cue} …**")
        with st.expander("Optional recognition practice"):
            options=list(dict.fromkeys([target]+[p for p in parts if p!=target]))[:4];random.Random(i).shuffle(options)
            if len(options)>1:
                choice=st.radio("Choose the matching sentence",options,index=None,key=f"mc{run}-{i}")
                if choice is not None:(st.success if choice==target else st.warning)("Correct" if choice==target else "Try again")
    else:st.write("What comes next?");st.info(parts[i-1] if i else "Beginning of the answer")
    response=st.text_area("Recall in your own words",key=f"r{run}-{stage}-{i}")
    if st.button("Check recall"):S.feedback=coverage(target,response)
    if S.feedback is not None:
        st.metric("Key-term coverage",f"{S.feedback:.0%}");st.write("Reference: "+target)
        if S.feedback>=.7:st.success("Strong keyword coverage (not semantic verification).")
        else:st.warning("Review the missing terms and retry.")
        if st.button("Next card"):
            S.feedback=None;S.idx+=1
            if S.idx==len(parts):advance()
            st.rerun()
elif stage==4:
    st.subheader("Compress your answer");st.write("\n\n".join(f"{i+1}. "+" ".join(p.split()[:5])+" …" for i,p in enumerate(parts)));mn=st.text_area("Create an acronym or short outline",key=f"mn{run}")
    if st.button("Save mnemonic & hide answer",disabled=not mn.strip()):item["mnemonic"]=mn;advance()
elif stage==5:
    st.subheader("Echo examination");st.caption("Type from memory, or use your device’s keyboard dictation. No reference answer is shown.");recall=st.text_area("Your independent answer",height=320,key=f"echo{run}")
    if st.button("Submit recall",disabled=not recall.strip()):S.recall=recall;advance()
elif stage==6:
    st.subheader("Recall report");score=coverage(answer,S.recall);order=similarity(answer,S.recall);a,b=st.columns(2);a.metric("Key-term coverage",f"{score:.0%}");b.metric("Word sequence similarity",f"{order:.0%}");st.caption("These are lexical recall indicators, not AQA marks. They cannot reliably assess paraphrases, reasoning or application.")
    for p in parts:
        c=coverage(p,S.recall)
        (st.success if c>=.8 else st.warning)(f"{c:.0%} term coverage · {p}")
    with st.expander("Compare answers"):st.write("Original");st.write(answer);st.write("Your recall");st.write(S.recall)
    if st.button("Schedule review"):
        days=1 if score<.7 else 3 if score<.9 else 7;item["due"]=(datetime.date.today()+datetime.timedelta(days=days)).isoformat();item["coverage"]=score;advance()
else:
    st.subheader("Session complete");st.success("Next review: "+item.get("due","Not scheduled"));st.caption("Export your library to preserve progress across browser sessions.");st.download_button("Save backup",json.dumps(S.library,ensure_ascii=False),"echo-library.json")
    st.button("Study again",on_click=start,args=(S.active,))
