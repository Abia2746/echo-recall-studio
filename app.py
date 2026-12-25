from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
st.set_page_config(page_title='ECHO',layout='wide',initial_sidebar_state='collapsed')
st.markdown('<style>.block-container{padding:0;max-width:100%}header[data-testid="stHeader"]{display:none}iframe[title="streamlit.components.v1.html"]{height:100vh!important;height:100dvh!important;display:block}</style>',unsafe_allow_html=True)
base = Path(__file__).parent
html = (base / 'index.html').read_text(encoding='utf-8')
library = (base / 'teaching-library.json').read_text(encoding='utf-8').replace('<', '\\u003c')
assets = '<script>window.echoTeachingLibrary=' + library + ';</script>' + '<style>' + (base / 'lesson.css').read_text(encoding='utf-8') + '</style><script>' + (base / 'lesson.js').read_text(encoding='utf-8') + '</script>'
anchor = '</title>'
if anchor not in html:
    raise RuntimeError('ECHO asset injection failed: missing title anchor')
html = html.replace(anchor, anchor + assets, 1)
assert 'window.echoLesson=function' in html, 'Lesson script missing from iframe'
components.html(html,height=1400,scrolling=True)
