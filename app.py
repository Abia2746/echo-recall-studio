import streamlit as st
import streamlit.components.v1 as components
import json, html, random, datetime
from engine import chunks, gaps, similarity, coverage
st.set_page_config(page_title="ECHO · Recall Studio",page_icon="◉",layout="wide")
st.markdown("""<style>
:root{--ink:#202334;--accent:#7865c7;--cream:#faf6ef}
.stApp{background:#faf6ef;color:#202334}.block-container{max-width:1050px;padding:2rem 1.5rem 4rem}
h1,h2,h3{font-family:Georgia,'Times New Roman',serif!important;color:#101c45!important;letter-spacing:-.035em!important;font-weight:500!important}
h1{font-size:clamp(2.4rem,5vw,4rem)!important}h2{font-size:2rem!important}
.hero{padding:24px 0;border-bottom:1px solid #e5ddd2;margin-bottom:20px;color:#526078}.hero h1{margin:8px 0}.eyebrow{letter-spacing:.14em;font-size:12px;font-weight:700;color:#7865c7}
.stButton button,.stDownloadButton button,.stFormSubmitButton button{border-radius:12px;min-height:46px;font-weight:600;background:#5843c6;color:white;border:1px solid #5843c6}.stButton button:hover{background:#4432a8;color:white}
[data-testid="stForm"],[data-testid="stMetric"],[data-testid="stExpander"]{background:#fffdf8;border:1px solid #e5ddd2;border-radius:16px;padding:16px;box-shadow:0 3px 12px #30204008}
[data-testid="stSidebar"]{background:#f1ebfa}[data-testid="stProgress"] div[role="progressbar"]>div{background:#7865c7}
textarea,input{border-radius:10px!important}textarea{background:#f7f3fc!important;color:#202334!important}
.steps{display:flex;justify-content:space-between;gap:6px;margin:12px 0 24px;overflow-x:auto}.step{flex:1;text-align:center;font-size:11px;min-width:60px;color:#657085}.dot{display:block;border:1px solid #d9cfea;border-radius:50%;width:32px;height:32px;line-height:30px;margin:0 auto 6px}.current .dot,.done .dot{background:#6650ca;color:white}.current{color:#5140b7;font-weight:700}
@media(max-width:640px){.block-container{padding:1rem .8rem 3rem}.hero{padding:12px 0}.step{min-width:58px}.stButton button{width:100%}}
</style>""",unsafe_allow_html=True)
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
if page=="Library" or (page=="Studio" and S.active is None):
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
st.markdown('<div class="steps">'+''.join(f'<div class="step {"done" if i<stage else "current" if i==stage else ""}"><span class="dot">{"✓" if i<stage else str(i+1).zfill(2)}</span>{name}</div>' for i,name in enumerate(stages))+'</div>',unsafe_allow_html=True)
st.progress(min(1,(stage+1)/8),text=f"STAGE {min(stage+1,8):02} — {stages[min(stage,7)].upper()}")
st.sidebar.button("Restart session",on_click=start,args=(S.active,))
if stage==0:
    st.subheader("01 / Listen & absorb")
    st.caption("Word highlighting depends on browser voice support.")
    payload=json.dumps(answer).replace("<","\\u003c")
    components.html("<style>body{font:16px system-ui;color:#28243c;margin:0}.panel{background:#fffdf8;border:1px solid #e5ddd2;border-radius:20px;padding:22px}button,select{font:inherit;border:1px solid #ddd8ee;border-radius:10px;padding:10px;background:#f5f2ff;color:#44318c}#reader{white-space:pre-wrap;line-height:2;font-size:19px;max-height:330px;overflow:auto}.active{background:#dcd1ff;color:#392080;border-radius:5px;box-shadow:0 0 0 3px #dcd1ff}</style><div class=\"panel\"><button id=\"play\">▶ Play ×3</button> <button id=\"stop\">Stop</button> <select id=\"voice\"></select> <label>Speed <input id=\"speed\" type=\"range\" min=\".7\" max=\"1.2\" step=\".05\" value=\".9\"></label><p id=\"status\">Select a voice</p><div id=\"reader\"></div></div><script>const text=PAYLOAD,reader=document.getElementById('reader'),status=document.getElementById('status'),sel=document.getElementById('voice'),synth=window.speechSynthesis;let spans=[],voices=[],generation=0;for(const m of text.matchAll(/\\S+|\\s+/g)){if(/^\\s+$/.test(m[0]))reader.append(document.createTextNode(m[0]));else{let el=document.createElement('span');el.textContent=m[0];reader.append(el);spans.push({el,start:m.index,end:m.index+m[0].length})}}function load(){voices=synth.getVoices().sort((a,b)=>Number(/natural|neural|premium/i.test(b.name))-Number(/natural|neural|premium/i.test(a.name)));sel.replaceChildren();voices.forEach((v,i)=>sel.add(new Option(v.name+' · '+v.lang,i)));let i=voices.findIndex(v=>/^en-GB/i.test(v.lang));if(i>=0)sel.value=i}if(synth){load();synth.onvoiceschanged=load}function clear(){spans.forEach(x=>x.el.className='')}document.getElementById('stop').onclick=()=>{generation++;if(synth)synth.cancel();clear();status.textContent='Stopped'};document.getElementById('play').onclick=()=>{if(!synth){status.textContent='Audio unavailable';return}let id=++generation;synth.cancel();let pass=0;function next(){if(id!==generation)return;clear();if(pass===3){status.textContent='Three passes complete';return}pass++;let u=new SpeechSynthesisUtterance(text);u.lang='en-GB';if(voices[Number(sel.value)])u.voice=voices[Number(sel.value)];u.rate=Number(document.getElementById('speed').value);status.textContent='Pass '+pass+' of 3';u.onboundary=e=>{if(id!==generation)return;let i=spans.findIndex(x=>e.charIndex>=x.start&&e.charIndex<x.end);if(i>=0){clear();spans[i].el.className='active';spans[i].el.scrollIntoView({block:'nearest'})}};u.onend=next;u.onerror=e=>{if(id===generation)status.textContent='Playback interrupted: '+e.error};synth.speak(u)}next()}</script>".replace("PAYLOAD",payload),height=500,scrolling=True)
    if st.checkbox("I completed three listening or reading passes",key=f"listen{run}"):
        if st.button("Begin reconstruction"):advance()
elif stage==1:
    fraction=[.2,.4,.6,.8][S.level];part=parts[S.idx];tokens,chosen=gaps(part,fraction)
    st.subheader(f"Complete the reconstruction · {int(fraction*100)}% challenge")
    st.caption(f"Passage {S.idx+1} of {len(parts)} · Type directly into the text.")
    payload=json.dumps(dict(tokens=tokens,chosen=chosen)).replace("<","\\u003c")
    components.html("<style>body{margin:0;font:16px system-ui;color:#28243c}.card{background:#fffdf8;border:1px solid #e5ddd2;border-radius:20px;padding:24px}.line{font-family:Georgia,serif;font-size:22px;line-height:2.6;white-space:pre-wrap}input{font:inherit;border:0;border-bottom:2px solid #a99bdc;background:#f5f1ff;border-radius:6px;padding:3px 5px;max-width:100%}input.good{background:#e0f4e9;border-color:#27945e}input.bad{background:#ffeded;border-color:#d45b63}button{font:600 14px system-ui;padding:12px 18px;border:0;border-radius:10px;background:#6752bd;color:white}</style><div class=\"card\"><div class=\"line\" id=\"line\"></div><button id=\"check\">Check answers</button> <button id=\"hint\">Hint</button><p id=\"result\"></p></div><script>const data=PAYLOAD;let fields=[];const line=document.getElementById('line');data.tokens.forEach((t,i)=>{if(!data.chosen.includes(i)){line.append(document.createTextNode(t));return}let x=document.createElement('input');x.style.width=Math.min(22,Math.max(5,t.length)+1)+'ch';x.autocomplete='off';x.spellcheck=false;x.setAttribute('aria-label','Missing word '+(fields.length+1));line.append(x);fields.push({x,t});x.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();let j=fields.findIndex(f=>f.x===x);if(fields[j+1])fields[j+1].x.focus();else document.getElementById('check').click()}})});const ok=f=>f.x.value.trim().toLowerCase()===f.t.toLowerCase();document.getElementById('check').onclick=()=>{let n=0;fields.forEach(f=>{let good=ok(f);f.x.className=good?'good':'bad';if(good)n++});document.getElementById('result').textContent=n+' / '+fields.length+' correct.'};document.getElementById('hint').onclick=()=>{let f=fields.find(f=>!ok(f));if(f){f.x.placeholder=f.t.slice(0,Math.max(1,Math.floor(f.t.length/3)))+'…';f.x.focus()}}</script>".replace("PAYLOAD",payload),height=400,scrolling=True)
    if st.checkbox("I checked and corrected every gap",key=f"verified{run}-{S.level}-{S.idx}"):
        if st.button("Next challenge"):
            S.idx+=1
            if S.idx==len(parts):S.idx=0;S.level+=1
            if S.level==4:advance()
            st.rerun()
elif stage in (2,3):
    i=S.idx;target=parts[i];st.subheader("Written flashcards" if stage==2 else "Connect the ideas");st.caption(f"Card {i+1} of {len(parts)}")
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
    st.subheader("Oral examination");st.caption("Type from memory, or use your device’s keyboard dictation. No reference answer is shown.");recall=st.text_area("Your independent answer",height=320,key=f"echo{run}")
    if st.button("Submit recall",disabled=not recall.strip()):S.recall=recall;advance()
elif stage==6:
    st.subheader("Recall assessment");score=coverage(answer,S.recall);order=similarity(answer,S.recall);a,b=st.columns(2);a.metric("Key-term coverage",f"{score:.0%}");b.metric("Word sequence similarity",f"{order:.0%}");st.caption("These are lexical recall indicators, not AQA marks. They cannot reliably assess paraphrases, reasoning or application.")
    for p in parts:
        c=coverage(p,S.recall)
        (st.success if c>=.8 else st.warning)(f"{c:.0%} term coverage · {p}")
    with st.expander("Compare answers"):st.write("Original");st.write(answer);st.write("Your recall");st.write(S.recall)
    if st.button("Schedule review"):
        days=1 if score<.7 else 3 if score<.9 else 7;item["due"]=(datetime.date.today()+datetime.timedelta(days=days)).isoformat();item["coverage"]=score;advance()
else:
    st.subheader("Session complete");st.success("Next review: "+item.get("due","Not scheduled"));st.caption("Export your library to preserve progress across browser sessions.");st.download_button("Save backup",json.dumps(S.library,ensure_ascii=False),"echo-library.json")
    st.button("Study again",on_click=start,args=(S.active,))
