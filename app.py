import streamlit as st
import requests
import base64
import asyncio
import socket
from urllib.parse import urlparse, parse_qs
from concurrent.futures import ThreadPoolExecutor
import time
from typing import List, Dict, Optional

# Configuration - J'ai ajouté de nouvelles sources fiables
SOURCES = [
    "https://raw.githubusercontent.com/morpheusadam/v2ray-config/main/subs/bundles/vless.txt",
    "https://raw.githubusercontent.com/morpheusadam/v2ray-config/main/subs/bundles/trojan.txt",
    "https://raw.githubusercontent.com/MatinGhanbari/v2ray-configs/main/subscriptions/filtered/subs/vless.txt",
    "https://raw.githubusercontent.com/MatinGhanbari/v2ray-configs/main/subscriptions/filtered/subs/trojan.txt",
    "https://raw.githubusercontent.com/barry-far/V2ray-config/main/Splitted-By-Protocol/vless.txt",
    "https://raw.githubusercontent.com/barry-far/V2ray-config/main/Splitted-By-Protocol/trojan.txt",
    "https://raw.githubusercontent.com/10Dream/sub-mod/main/sub/split/ws.txt",
    # Nouvelles sources ajoutées
    "https://raw.githubusercontent.com/0xRadikal/Free-v2ray-Configs/main/protocols/vless.txt",
    "https://raw.githubusercontent.com/0xRadikal/Free-v2ray-Configs/main/protocols/trojan.txt",
    "https://github.com/Au1rxx/free-vpn-subscriptions/raw/main/output/v2ray-base64.txt",
]

HEADERS = {"User-Agent": "Mozilla/5.0"}

st.set_page_config(page_title="VLESS & Trojan WS Harvester", page_icon="🚀", layout="wide")

# Custom CSS
st.markdown("""
<style>
    .main {background-color: #0e1117;}
    .stApp {background: linear-gradient(135deg, #0f0c29, #302b63, #24243e);}
    .server-card {
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 16px;
        padding: 16px;
        margin: 10px 0;
        backdrop-filter: blur(10px);
        transition: transform 0.2s;
    }
    .server-card:hover {transform: translateY(-4px); border-color: #7c4dff;}
    .online {border-left: 5px solid #00e676;}
    .protocol-vless {color: #bb86fc;}
    .protocol-trojan {color: #03dac6;}
    h1, h2, h3 {color: #ffffff !important;}
    .stButton>button {border-radius: 12px; background: linear-gradient(90deg, #7c4dff, #536dfe);}
</style>
""", unsafe_allow_html=True)

st.title("🚀 VLESS & Trojan WebSocket Harvester")
st.caption("Récupère uniquement les serveurs avec host ***.app** (style Google / Vercel / Netlify), décode, teste et affiche ceux en ligne + pays")

@st.cache_data(ttl=3600)
def fetch_all_configs() -> List[str]:
    all_lines = []
    with ThreadPoolExecutor(max_workers=6) as executor:
        futures = [executor.submit(requests.get, url, headers=HEADERS, timeout=12) for url in SOURCES]
        for fut in futures:
            try:
                r = fut.result()
                if r.status_code == 200:
                    text = r.text.strip()
                    try:
                        if not text.startswith(("vless://", "trojan://")) and len(text) > 100:
                            decoded = base64.b64decode(text).decode("utf-8", errors="ignore")
                            text = decoded
                    except Exception:
                        pass
                    all_lines.extend(text.splitlines())
            except Exception:
                continue
    configs = []
    seen = set()
    for line in all_lines:
        line = line.strip()
        if not line or line in seen:
            continue
        if line.startswith(("vless://", "trojan://")) and is_websocket(line):
            seen.add(line)
            configs.append(line)
    return configs

def is_app_host(host: str) -> bool:
    if not host:
        return False
    host = host.lower()
    return host.endswith(".app") or host.endswith(".appspot.com")

def is_websocket(uri: str) -> bool:
    low = uri.lower()
    return "type=ws" in low or "network=ws" in low or "type%3dws" in low or "websocket" in low

def parse_uri(uri: str) -> Dict:
    try:
        parsed = urlparse(uri)
        protocol = parsed.scheme
        host = parsed.hostname or ""
        if not is_app_host(host):
            return {}
        port = parsed.port or (443 if protocol == "trojan" else 443)
        query = parse_qs(parsed.query)
        name = parsed.fragment or "Sans nom"
        return {
            "uri": uri,
            "protocol": protocol.upper(),
            "host": host,
            "port": int(port),
            "name": name[:60],
            "security": query.get("security", [""])[0],
            "path": query.get("path", [""])[0],
        }
    except Exception:
        return {}

async def check_port(host: str, port: int, timeout: float = 2.5) -> bool:
    try:
        _, writer = await asyncio.wait_for(asyncio.open_connection(host, port), timeout=timeout)
        writer.close()
        await writer.wait_closed()
        return True
    except Exception:
        return False

def resolve_and_geo(host: str) -> Optional[Dict]:
    try:
        ip = socket.gethostbyname(host)
        r = requests.get(f"http://ip-api.com/json/{ip}?fields=status,country,countryCode,city", timeout=5)
        if r.status_code == 200:
            data = r.json()
            if data.get("status") == "success":
                return {
                    "ip": ip,
                    "country": data.get("country", "Inconnu"),
                    "code": data.get("countryCode", "??"),
                    "city": data.get("city", "")
                }
    except Exception:
        pass
    return {"ip": host, "country": "Inconnu", "code": "??", "city": ""}

# UI
col1, col2 = st.columns([3, 1])
with col1:
    st.subheader("Paramètres")
max_servers = st.slider("Nombre max de serveurs à tester", 20, 150, 60, step=10)

if st.button("🔄 Lancer la recherche et le test", type="primary", use_container_width=True):
    with st.spinner("Récupération des configs depuis GitHub..."):
        raw_configs = fetch_all_configs()
    
    st.success(f"{len(raw_configs)} configs WebSocket trouvées. Filtrage .app + test en cours...")
    
    # Création d'un espace vide pour l'affichage progressif
    progress_placeholder = st.empty()
    results_container = st.container()
    
    online_servers = []
    total_to_test = min(len(raw_configs), max_servers)
    
    # Barre de progression
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    for i, uri in enumerate(raw_configs[:max_servers]):
        # Mise à jour de la barre de progression
        progress_bar.progress((i + 1) / total_to_test)
        status_text.text(f"Test du serveur {i+1}/{total_to_test}...")
        
        p = parse_uri(uri)
        if p and p.get("host"):
            # Test de connexion asynchrone
            try:
                is_online = asyncio.run(check_port(p["host"], p["port"]))
            except:
                is_online = False
            
            if is_online:
                geo = resolve_and_geo(p["host"])
                p.update(geo)
                online_servers.append(p)
                
                # Affichage immédiat du serveur trouvé
                with results_container:
                    st.markdown(f"""
                    <div class="server-card online">
                        <strong class="protocol-{p['protocol'].lower()}">{p['protocol']}</strong> 
                        • 🌍 <b>{p['country']}</b> ({p['code']}) {p.get('city','')}
                        <br><small>IP: {p.get('ip','')} | Port: {p['port']} | {p['name']}</small>
                    </div>
                    """, unsafe_allow_html=True)
                    st.code(p["uri"], language=None)
    
    progress_bar.empty()
    status_text.empty()
    st.success(f"✅ Test terminé ! {len(online_servers)} serveurs en ligne trouvés.")
    
    # Stockage dans la session pour persistance
    st.session_state["online"] = online_servers
    st.session_state["last_update"] = time.strftime("%H:%M:%S")

if "online" in st.session_state:
    online = st.session_state["online"]
    vless = [s for s in online if s["protocol"] == "VLESS"]
    trojan = [s for s in online if s["protocol"] == "TROJAN"]
    
    st.metric("Serveurs en ligne", len(online), delta=f"VLESS: {len(vless)} | Trojan: {len(trojan)}")
    st.caption(f"Dernière mise à jour : {st.session_state.get('last_update', '')}")
    
    tab1, tab2 = st.tabs(["🟣 VLESS WebSocket", "🟢 Trojan WebSocket"])
    
    def render_servers(servers: List[Dict]):
        if not servers:
            st.info("Aucun serveur en ligne trouvé pour ce protocole.")
            return
        for s in servers:
            with st.container():
                st.markdown(f"""
                <div class="server-card online">
                    <strong class="protocol-{s['protocol'].lower()}">{s['protocol']}</strong> 
                    • 🌍 <b>{s['country']}</b> ({s['code']}) {s.get('city','')}
                    <br><small>IP: {s.get('ip','')} | Port: {s['port']} | {s['name']}</small>
                </div>
                """, unsafe_allow_html=True)
                st.code(s["uri"], language=None)
                if st.button("📋 Copier", key=s["uri"][:30]+str(hash(s["uri"]))):
                    st.toast("Copié dans le presse-papier !")
    
    with tab1:
        render_servers(vless)
    with tab2:
        render_servers(trojan)
else:
    st.info("Clique sur le bouton pour lancer la recherche des serveurs en ligne.")

st.markdown("---")
st.warning("⚠️ Avertissement : Serveurs publics non vérifiés. Utilisation à vos risques. Ne pas utiliser pour des données sensibles.")
