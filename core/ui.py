from pathlib import Path
import base64
import streamlit as st
import streamlit.components.v1 as components

ROOT = Path(__file__).resolve().parents[1]


def local_image(image_path):
    """Resolve an agent image stored inside the repository, safely."""
    if not image_path:
        return None
    candidate = (ROOT / str(image_path).lstrip("/\\")).resolve()
    try:
        candidate.relative_to(ROOT.resolve())
    except ValueError:
        return None
    return candidate if candidate.is_file() else None


def apply_theme():
    st.markdown("""
    <style>
    :root { --en-forest:#315844; --en-sage:#e9eee5; --en-paper:#f7f6ef; }
    .stApp { background:var(--en-paper); color:#26382f; }
    [data-testid="stSidebar"] { background:var(--en-sage); }
    h1,h2,h3 { color:#294638; font-family:Georgia,serif; }
    .stButton>button { background:#315844; color:white; border:0; border-radius:12px; min-height:2.7rem; }
    .stButton>button:hover { background:#244534; color:white; }
    [data-testid="stMetric"] { background:#e9eee7; padding:14px; border-radius:14px; }
    [data-testid="stSidebarNav"] { padding-bottom: .5rem; }
    .en-muted { color:#718075; font-size:.92rem; }
    </style>
    """, unsafe_allow_html=True)


def play_music():
    path = ROOT / "assets" / "audio" / "musica_entre_nos.mp3"
    if not path.exists():
        st.caption("♪ A música ambiente será apresentada aqui quando adicionar o ficheiro musica_entre_nos.mp3 à pasta assets/audio.")
        return
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    html = f"""
    <div style="font-family:Arial,sans-serif;color:#52675a;font-size:12px">
      <audio id="en-audio" controls loop preload="metadata" style="width:100%">
        <source src="data:audio/mpeg;base64,{encoded}" type="audio/mpeg">
      </audio>
      <div style="margin-top:5px">A música pode continuar entre páginas. Se o navegador a pausar, carregue novamente em reproduzir.</div>
    </div>
    <script>
    (() => {{
      const a = document.getElementById('en-audio');
      const key = 'entre_nos_audio_state_v1';
      try {{
        const saved = JSON.parse(localStorage.getItem(key) || '{{}}');
        a.addEventListener('loadedmetadata', async () => {{
          if (saved.time && Number.isFinite(saved.time)) a.currentTime = saved.time;
          if (saved.playing) {{ try {{ await a.play(); }} catch(e) {{}} }}
        }});
        const persist = () => {{
          localStorage.setItem(key, JSON.stringify({{time:a.currentTime, playing:!a.paused}}));
        }};
        a.addEventListener('timeupdate', persist);
        a.addEventListener('play', persist);
        a.addEventListener('pause', persist);
        window.addEventListener('pagehide', persist);
      }} catch(e) {{}}
    }})();
    </script>
    """
    components.html(html, height=92, scrolling=False)
