#!/usr/bin/env python3
"""
generate_index.py

Aggiunta gestione Preferiti spostati nella tendina principale e Visti recentemente.
- Preferiti e Visti recentemente in typeSelect (insieme a Film/Serie TV)
- Gestione recenti tramite localStorage (max 20)
- Stellina sulle locandine: solo visuale (non cliccabile)
- Stellina cliccabile dentro la card info
- Possibilità di selezionare più generi
- Correzione back button: chiude il player prima di tornare alla card o griglia
- Titolo nel player comparibile al tocco dello schermo
"""


import os
import sys
import requests
import json

# --- Config ---
SRC_URLS = {
    "movie": "https://vixsrc.to/api/list/movie?lang=it",
    "tv": "https://vixsrc.to/api/list/tv?lang=it"
}
TMDB_BASE = "https://api.themoviedb.org/3/{type}/{id}"
TMDB_IMAGE_BASE = "https://image.tmdb.org/t/p/w780"
TMDB_BACKDROP_BASE = "https://image.tmdb.org/t/p/w1280"
VIX_LINK_MOVIE = "https://vixsrc.to/movie/{}/?"
OUTPUT_HTML = "index.html"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; script/1.0)"}

ARCHIVE_FILE = "entries.json"

def load_archive():
    if os.path.exists(ARCHIVE_FILE):
        with open(ARCHIVE_FILE, "r", encoding="utf-8") as f:
            try:
                return json.load(f)
            except:
                return []
    return []

def save_archive(entries):
    with open(ARCHIVE_FILE, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)


def get_api_key():
    key = os.getenv("TMDB_API_KEY")
    if not key:
        print("Errore: manca TMDB_API_KEY", file=sys.stderr)
        sys.exit(1)
    return key


def fetch_list(url):
    r = requests.get(url, headers=HEADERS, timeout=20)
    r.raise_for_status()
    return r.json()


def extract_ids(data):
    ids = []
    items = data if isinstance(data, list) else data.get("results", [])
    for item in items:
        if not isinstance(item, dict):
            continue
        for key in ("tmdb_id", "tmdbId", "id"):
            if key in item and item[key]:
                ids.append(str(item[key]))
                break
    return ids


def tmdb_get(api_key, type_, tmdb_id, language="it-IT"):
    url = TMDB_BASE.format(type=type_, id=tmdb_id)
    r = requests.get(
        url,
        params={"api_key": api_key, "language": language, "append_to_response": "credits,release_dates,content_ratings"},
        timeout=15
    )
    if r.status_code == 404:
        return None
    r.raise_for_status()
    return r.json()


def build_html(latest_entries):
    html = f"""<!doctype html>
<html lang='it'>
<head>
<meta charset='utf-8'>
<meta name='viewport' content='width=device-width,initial-scale=1'>
<title>Movies & Series</title>
<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-4Z7RJ384ZY"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());
  gtag('config', 'G-4Z7RJ384ZY');
</script>

<style>
#recommended img:focus {{
  outline: 3px solid gold;
  outline-offset: 2px;
}}
body{{
    font-family:Arial,sans-serif;
    background:
        radial-gradient(circle at top, #2b0f14 0%, #141414 35%, #0b0b0b 100%);
    color:#fff;
    margin:0;
    padding:20px;
    min-height:100vh;
}}
h1{{
    color:#fff;
    text-align:left;
    margin-bottom:18px;
    font-size:28px;
    font-weight:700;
    padding-left:8px;
}}
.controls{{
    display:flex;
    gap:12px;
    justify-content:flex-start;
    margin-bottom:25px;
    flex-wrap:wrap;
    padding-left:8px;
}}

.top-controls{{
    display:flex;
    gap:12px;
    align-items:center;
    flex-wrap:wrap;
    width:100%;
}}

.genre-buttons{{
    display:flex;
    flex-wrap:wrap;
    gap:8px;
    margin-top:10px;
    width:100%;
}}

.genre-btn{{
    padding:8px 14px;
    border:none;
    border-radius:20px;
    background:#2a2a2a;
    color:#ccc;
    cursor:pointer;
    font-size:13px;
    transition:all 0.25s ease;
    box-shadow:0 2px 6px rgba(0,0,0,0.3);
}}

.genre-btn:hover{{
    background:#3a3a3a;
    color:#fff;
}}

.genre-btn.active{{
    background:#e50914;
    color:#fff;
    box-shadow:0 0 10px rgba(229,9,20,0.6);
}}


input,select{{
    padding:10px 14px;
    font-size:14px;
    border-radius:6px;
    border:none;
    background:#222;
    color:#fff;
}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(120px,1fr));gap:12px;}}
.card{{
    position:relative;
    cursor:pointer;
    transition:all 0.25s ease;
    border-radius:10px;
    overflow:hidden;
    border:none;
    background:#181818;
    box-shadow:0 4px 10px rgba(0,0,0,0.35);
}}
.card:hover{{
    transform:scale(1.08);
    z-index:10;
    box-shadow:0 12px 30px rgba(0,0,0,0.6);
    background:#222;
}}
.poster{{width:100%;border-radius:0;display:block;}}
.badge{{position:absolute;top:8px;right:8px;background:#e50914;color:#fff;padding:4px 6px;font-size:14px;font-weight:bold;border-radius:8px;text-align:center;}}
.playing-badge{{
  position:absolute;
  top:8px;
  left:8px;
  background:#e50914;
  color:#fff;
  padding:4px 6px;
  font-size:11px;
  font-weight:bold;
  border-radius:6px;
  z-index:6;
}}

.pegi-badge{{
  position:absolute;
  top:8px;
  left:8px;
  background:rgba(0,0,0,0.8);
  border:2px solid #fff;
  color:#fff;
  font-size:11px;
  font-weight:bold;
  padding:2px 6px;
  border-radius:6px;
  pointer-events:none;
  z-index:5;
}}
.favorite-btn{{font-size:20px;color:#fff;text-shadow:0 0 4px #000;}}
.favorite-btn.active{{color:gold;}}
.card .favorite-btn{{
  position:absolute;
  bottom:6px;
  right:6px;
  pointer-events:none;
}}
.circular-chart {{
  max-width: 50px;
  max-height: 50px;
}}
.circle-bg {{
  fill: none;
  stroke: #eee;
  stroke-width: 3.8;
}}
.circle {{
  fill: none;
  stroke-width: 3.8;
  stroke-linecap: round;
  transition: stroke-dasharray 0.6s ease;
}}
.percentage {{
  fill: #fff;
  font-size: 0.6em;
  text-anchor: middle;
  dominant-baseline: middle;
}}
#searchBox {{
  padding: 10px 15px;
  border-radius: 25px;
  border: 2px solid #e50914;
  background: #1f1f1f;
  color: #fff;
  font-size: 16px;
  outline: none;
  transition: all 0.3s ease;
}}

#searchBox:focus {{
  border-color: #ff3333;
  box-shadow: 0 0 8px #e50914;
}}
#favoriteInCard.favorite-btn{{position:static;cursor:pointer;font-size:15px;}}
#loadMore{{display:block;margin:20px auto;padding:10px 20px;font-size:16px;background:#e50914;color:#fff;border:none;border-radius:8px;cursor:pointer;}}
#playerOverlay{{position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,0.9);display:none;align-items:center;justify-content:center;z-index:1000;flex-direction:column;}}
#playerOverlay iframe{{width:100%;height:100%;border:none;position:relative;z-index:1;}}
#playerTitle{{position:absolute;top:20px;left:50%;transform:translateX(-50%);background:rgba(0,0,0,0.7);color:#fff;padding:8px 12px;border-radius:8px;font-size:18px;display:none;z-index:10;}}
#infoCard {{
    position: fixed;
    top: 0; left: 0;
    width: 100%; height: 100%;
    display: none;
    z-index: 1001;
    background-size: contain;   /* mostra SEMPRE l'intero poster */
    background-position: center;
    background-repeat: no-repeat;
    background-color: #141414;  /* riempie i bordi vuoti */
    display: flex;
    align-items: center;
    justify-content: center;
}}

#infoCard > div {{
    position: absolute;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    background: rgba(0,0,0,0.5);
    border-radius: 10px;
    padding: 20px;
    max-width: 800px;
    width: 90%;
    text-align: center;
}}
#infoCard h2 {{
    font-size: 3em;
    font-weight: 800;
    color: #fff;
    margin-bottom: 20px;
}}

#infoCard button#playBtn,
#infoCard button#closeCardBtn,
#infoCard button#favoriteInCard {{
    width: 140px;
    height: 42px;
    margin: 6px;
    padding: 8px 0;
    background: linear-gradient(135deg, #e50914, #b20710);
    border: none;
    color: #fff;
    font-weight: bold;
    font-size: 15px;
    border-radius: 8px;
    cursor: pointer;
    transition: all 0.3s ease;
    box-shadow: 0 4px 10px rgba(0,0,0,0.5);
}}

#infoCard button#playBtn:hover,
#infoCard button#closeCardBtn:hover,
#infoCard button#favoriteInCard:hover {{
    transform: scale(1.05);
    box-shadow: 0 6px 14px rgba(0,0,0,0.6);
}}

#playerOverlay iframe:focus {{
  outline: none !important;
}}


#bottomControls button {{
  display:block;
  margin:10px auto;
  padding:10px 20px;
  font-size:16px;
  background:#e50914;
  color:#fff;
  border:none;
  border-radius:8px;
  cursor:pointer;
  transition:all 0.3s ease;
}}

#bottomControls button:hover {{
  transform:scale(1.05);
  background:#b20710;
}}

#infoCard button#favoriteInCard.active {{
    background: linear-gradient(135deg, gold, orange);
    color: #141414;
}}
#infoCard p{{margin:5px 0;}}
#infoCard select{{margin:5px 5px 5px 0;padding:6px;}}
#latest{{display:flex;overflow-x:auto;gap:10px;margin-bottom:20px;padding-bottom:10px;scroll-behavior: smooth;}}
#latest::-webkit-scrollbar {{display: none;}}
#latest {{-ms-overflow-style: none;scrollbar-width: none;}}
#latest .poster{{width:100px;flex-shrink:0;}}
</style>
</head>
<body>
<h1>Aggiunti di recente</h1>
<div id='latest'>
{latest_entries}
</div>

<h1>Movies & Series</h1>
<div class='controls'>
  <div class="top-controls">
    <select id='typeSelect'>
      <option value='movie'>Film</option>
      <option value='tv'>Serie TV</option>
      <option value='favorites'>★ Preferiti</option>
      <option value='recent'>👁 Visti di recente</option>
    </select>

    <input type='text' id='searchBox' placeholder='Cerca...'>
  </div>

  <div id='genreButtons' class='genre-buttons'></div>
</div>
<div id='moviesGrid' class='grid'></div>
<div id="bottomControls">
 <button id='loadMore'>Carica altri</button>
 <button id='randomPick'>🎲 Cosa guardiamo stasera?</button>
 </div>


<div id='playerOverlay'>
  <iframe
    tabindex="0"
    referrerpolicy="strict-origin-when-cross-origin"
    allow="autoplay; fullscreen; encrypted-media"
    allowfullscreen>
  </iframe>
</div>

<div id='infoCard' style="position:fixed; top:0; left:0; width:100%; height:100%; background:rgba(20,20,20,0.85); display:none; z-index:1001; backdrop-filter:blur(8px); align-items:center; justify-content:center;">
  <div style="position:relative; background:transparent; border-radius:10px; padding:20px; max-width:800px; width:90%; text-align:center;">
    <h2 id="infoTitle" style="font-family:'Roboto','Helvetica Neue',Helvetica,Arial,sans-serif; font-weight:bold; font-size:2em; letter-spacing:-0px; color:#ffffff; margin-top:0;"></h2>
    
    <div style="display:flex; justify-content:center; align-items:center; gap:10px; margin:10px 0; flex-wrap:wrap;">
      <button id="playBtn" class="btn-play">▶ Guarda</button>
      <button id="closeCardBtn" class="btn-close">Chiudi</button>
      <button id="favoriteInCard" class="favorite-btn">Preferiti</button>
    </div>
    
    <p id="infoGenres"></p>
    <p id="infoVote"></p>
    <p id="infoOverview"></p>
    <p id="infoYear"></p>
    <p id="infoDuration"></p>
    <p id="infoCast"></p>
    <p id="infoPegi"></p>
    
    <select id="seasonSelect"></select>
    <select id="episodeSelect"></select>
    <div id="recommended" tabindex="0" style="
      display:flex;
      gap:10px;
      margin-top:20px;
      overflow-x:auto;
      padding-bottom:10px;
      flex-wrap:nowrap;
    ">
    </div>

  </div>
</div>

<script>
let allData = [];
let favorites = JSON.parse(localStorage.getItem("favorites") || "[]");
let recentList = JSON.parse(localStorage.getItem("recent") || "[]");
let lastEpisodes = JSON.parse(localStorage.getItem("lastEpisodes") || "{{}}");
let currentItem = null;

const grid=document.getElementById('moviesGrid');
const overlay=document.getElementById('playerOverlay');
const iframe=overlay.querySelector('iframe');
const infoCard=document.getElementById('infoCard');
const infoTitle=document.getElementById('infoTitle');
const infoGenres=document.getElementById('infoGenres');
const infoVote=document.getElementById('infoVote');
const infoOverview=document.getElementById('infoOverview');
const playBtn=document.getElementById('playBtn');
const closeCardBtn=document.getElementById('closeCardBtn');
const latestDiv=document.getElementById('latest');
const favoriteInCard=document.getElementById('favoriteInCard');
const seasonSelect=document.getElementById('seasonSelect');
const episodeSelect=document.getElementById('episodeSelect');
const infoYear=document.getElementById('infoYear');
const infoDuration=document.getElementById('infoDuration');
const infoCast=document.getElementById('infoCast');
const infoPegi=document.getElementById('infoPegi');
const genreButtons=document.getElementById('genreButtons');
let selectedGenres = [];

closeCardBtn.onclick = () => {{
  infoCard.style.display='none';
  history.replaceState({{page:"grid"}}, "", "#grid");
}};

function showLatest(){{
    // Autoscroll disabilitato
    // Le locandine restano scrollabili manualmente
}}

function openInfo(item, push=true) {{
    currentItem = item;
    infoCard.style.display='block';
    const sfondo = item.backdrop || item.poster;
    infoCard.style.backgroundImage = `linear-gradient(to right, rgba(20,20,20,0.55) 30%, rgba(20,20,20,0.15) 70%), url('${{sfondo}}')`;
    infoCard.style.backgroundColor = "rgba(20,20,20,0.85)";
    infoTitle.textContent = item.title;
    // autofocus sul tasto "Guarda"
    setTimeout(() => {{
        playBtn.focus();
    }}, 0);

    // Intercetta freccia giù per andare subito ai consigliati
    playBtn.onkeydown = (e) => {{
        if (e.key === "ArrowDown") {{
            const firstRec = recommendedDiv.querySelector("img");
            if (firstRec) {{
                firstRec.focus();
                e.preventDefault();
            }}
        }}
    }};

    infoGenres.textContent = "Generi: " + (item.genres && item.genres.length ? item.genres.join(", ") : "");
    let vote = Math.round(item.vote * 10) / 10; // es: 7.8
    let dash = Math.round((vote / 10) * 100);   // percentuale su 100

// Colore dinamico
let color = "#4caf50"; // verde di default
if (vote < 5) {{
  color = "#f44336"; // rosso
}} else if (vote < 7) {{
  color = "#ff9800"; // arancione/giallo
  }}

  // --- CONSIGLIATI ---
const recommendedDiv = document.getElementById("recommended");
recommendedDiv.innerHTML = ""; // reset

const recItems = allData
  .map(x => {{
    if (x.id === item.id) return null;

    let score = 0;

    // 1️⃣ generi in comune (peso alto)
    if (Array.isArray(x.genres) && Array.isArray(item.genres)) {{
      const commonGenres = x.genres.filter(g => item.genres.includes(g));
      score += commonGenres.length * 3;
    }}

    // 2️⃣ attori in comune
    if (Array.isArray(x.cast) && Array.isArray(item.cast)) {{
      const commonCast = x.cast.filter(a => item.cast.includes(a));
      score += commonCast.length * 1;
    }}

    // 3️⃣ regista in comune (peso forte)
    if (Array.isArray(x.directors) && Array.isArray(item.directors)) {{
      const commonDirs = x.directors.filter(d => item.directors.includes(d));
      score += commonDirs.length * 4;
    }}

    return score > 0 ? {{ item: x, score }} : null;
  }})
  .filter(Boolean)
  .sort((a, b) => b.score - a.score)
  .slice(0, 10)
  .map(x => x.item);





recItems.forEach(r => {{
    const rCard = document.createElement("img");
    rCard.src = r.poster;
    rCard.title = r.title;
    rCard.style.width = "100px";
    rCard.style.flexShrink = "0";
    rCard.style.cursor = "pointer";
    rCard.style.borderRadius = "8px";
    rCard.onclick = () => openInfo(r);  // clicca per aprire
    recommendedDiv.appendChild(rCard);
    rCard.setAttribute("tabindex", "0");
    rCard.setAttribute("role", "button");
        rCard.onkeydown = (e) => {{
          if (e.key === "Enter" || e.key === "OK") {{
            openInfo(r);
          }}
        }};

    }});

infoVote.innerHTML = `
  <svg viewBox="0 0 36 36" class="circular-chart">
    <path class="circle-bg"
      d="M18 2.0845
         a 15.9155 15.9155 0 0 1 0 31.831
         a 15.9155 15.9155 0 0 1 0 -31.831"/>
    <path class="circle"
      stroke="${{color}}"
      stroke-dasharray="${{dash}}, 100"
      d="M18 2.0845
         a 15.9155 15.9155 0 0 1 0 31.831
         a 15.9155 15.9155 0 0 1 0 -31.831"/>
    <text x="18" y="20.35" class="percentage">${{vote}}</text>
  </svg>
`;
    infoOverview.textContent = item.overview || "";
    infoYear.textContent = item.year ? "Anno: " + item.year : "";
    infoDuration.textContent = item.duration ? "Durata: " + item.duration + " min" : "";
    infoCast.textContent = item.cast && item.cast.length ? "Cast: " + item.cast.slice(0,5).join(", ") : "";
    infoPegi.textContent = item.pegi ? "Classificazione: " + item.pegi : "";

    favoriteInCard.classList.toggle("active", favorites.includes(item.id));
    favoriteInCard.onclick = () => {{
        toggleFavorite(item.id);
        favoriteInCard.classList.toggle("active", favorites.includes(item.id));
    }};

    seasonSelect.style.display = 'none';
    episodeSelect.style.display = 'none';

    if(item.type==='tv') {{
        seasonSelect.style.display = 'inline';
        episodeSelect.style.display = 'inline';
        seasonSelect.innerHTML = "";
        for(let s=1;s<=item.seasons;s++) {{
            let o = document.createElement('option');
            o.value = s;
            o.textContent = "Stagione " + s;
            seasonSelect.appendChild(o);
        }}
        seasonSelect.onchange = updateEpisodes;
        updateEpisodes();
        const last = lastEpisodes[item.id];
        if (last) {{
            seasonSelect.value = last.season;
            updateEpisodes();
            episodeSelect.value = last.episode;
        }}

    }}

    playBtn.onclick = () => openPlayer(item);


    
    if(push) {{
        history.pushState({{page:"info", itemId:item.id}}, "", "#info-"+item.id);
    }}

    function updateEpisodes() {{
        let season = parseInt(seasonSelect.value);
        let epCount = item.episodes[String(season)] || 1;
        episodeSelect.innerHTML = "";
        for(let e=1;e<=epCount;e++) {{
            let o = document.createElement('option');
            o.value = e;
            o.textContent = "Episodio " + e;
            episodeSelect.appendChild(o);
        }}
    }}
}}



function openPlayer(item, push=true) {{
    infoCard.style.display = 'none';
    overlay.style.display = 'flex';

    let link = item.link;

    if(item.type === 'tv') {{
        let season = parseInt(seasonSelect.value) || 1;
        let episode = parseInt(episodeSelect.value) || 1;

        link = `https://vixsrc.to/tv/${{item.id}}/${{season}}/${{episode}}?lang=it`;

        lastEpisodes[item.id] = {{ season, episode }};
        localStorage.setItem("lastEpisodes", JSON.stringify(lastEpisodes));
    }} else {{
        link = `https://vixsrc.to/movie/${{item.id}}/?lang=it`;
    }}

    iframe.onload = () => {{
        setTimeout(() => {{
            iframe.contentWindow.focus();
            iframe.focus();
        }}, 500);
    }};

    iframe.src = link;

    if(push) {{
        history.pushState(
            {{page:"player", itemId:item.id}},
            "",
            "#player-" + item.id
        );
    }}
}}

function closePlayer(push=true) {{
    overlay.style.display='none';
    iframe.src='';
    if (document.fullscreenElement) document.exitFullscreen();
    else if (document.webkitFullscreenElement) document.webkitExitFullscreen();
    else if (document.msFullscreenElement) document.msExitFullscreen();

    if(currentItem) {{
        infoCard.style.display = 'block';
        if(push) {{
            history.pushState({{page:"info", itemId:currentItem.id}}, "", "#info-"+currentItem.id);
        }}
    }}
}}

function toggleFavorite(id) {{
  if(favorites.includes(id)) {{
    favorites = favorites.filter(f=>f!==id);
  }} else {{
    favorites.push(id);
  }}
  localStorage.setItem("favorites", JSON.stringify(favorites));
  render(true);
}}

function addToRecent(id) {{
  recentList = recentList.filter(x => x !== id);
  recentList.unshift(id);
  if(recentList.length > 20) recentList.pop();
  localStorage.setItem("recent", JSON.stringify(recentList));
}}

window.addEventListener("popstate", function(e) {{
    const state = e.state;

    if(state && state.page === "info" && overlay.style.display !== 'flex' && infoCard.style.display === 'none') {{
        history.back();
        return;
    }}

    if(!state || state.page==="grid" || state.page==="home") {{
        overlay.style.display='none';
        iframe.src='';
        infoCard.style.display='none';
        return;
    }}

    const itemId = state.itemId;
    const item = allData.find(x => String(x.id) === String(itemId));
    if(!item) {{
        overlay.style.display='none';
        iframe.src='';
        infoCard.style.display='none';
        return;
    }}

    if(state.page === "player") {{
        openPlayer(item, false);
    }} else if(state.page === "info") {{
        if(overlay.style.display==='flex') {{
            closePlayer(false);
        }}
        openInfo(item, false);
    }} else {{
        overlay.style.display='none';
        iframe.src='';
        infoCard.style.display='none';
    }}
}});

let currentType='movie', currentList=[], shown=0;

function render(reset=false) {{
    if(reset){{ grid.innerHTML=''; shown=0; }}
    let count=0;
    let s = document.getElementById('searchBox').value.toLowerCase();
    let gSel = selectedGenres;

    // Lista da mostrare: se c'è ricerca, cerca in tutto; altrimenti usa currentList
    let listToShow = s ? allData : currentList;

    while(shown<listToShow.length && count<20) {{
        let m = listToShow[shown++];
        let isFav = favorites.includes(m.id);
        let genreMatch = gSel.length===0 || gSel.includes('all') || gSel.every(g => m.genres.includes(g));

        if(genreMatch && (
            m.title.toLowerCase().includes(s) ||
            (m.cast && (
                Array.isArray(m.cast)
                    ? m.cast.some(actor => actor.toLowerCase().includes(s))
                    : m.cast.toLowerCase().includes(s)
            )) ||
            (m.directors && (
                Array.isArray(m.directors)
                    ? m.directors.some(dir => dir.toLowerCase().includes(s))
                    : m.directors.toLowerCase().includes(s)
            ))
        )) {{
            const card = document.createElement('div');
            card.className='card';
            const last = lastEpisodes[m.id];
            let playingBadge = '';
            if (m.type === 'tv' && last) {{
                playingBadge = '<div class="playing-badge">▶ S' + last.season + 'E' + last.episode + '</div>';
            }}


            card.innerHTML = `
                <img class='poster' src='${{m.poster}}' alt='${{m.title}}'>
                <div class='badge'>${{m.vote}}</div>
                ${{playingBadge}}
                <p style="margin:2px 30px 2px 4px;font-size:12px;color:#ccc;">
                    ${{m.duration ? m.duration + ' min • ' : ''}}${{m.year ? m.year : ''}}
                </p>
                <span class="favorite-btn ${{isFav ? 'active' : ''}}" style="pointer-events:none;">★</span>
                ${{m.pegi ? `<div class="pegi-badge">${{m.pegi}}</div>` : ``}}
            `;
            card.onclick = () => openInfo(m);
            grid.appendChild(card);
            count++;
        }}
    }}
}}

function populateGenres(){{
    const set = new Set();

    currentList.forEach(m=>{{
        if(Array.isArray(m.genres)){{
            m.genres.forEach(g=>set.add(g));
        }}
    }});

    genreButtons.innerHTML = "";

    [...set].sort().forEach(g=>{{
        const btn = document.createElement("button");
        btn.className = "genre-btn";
        btn.textContent = g;

        if(selectedGenres.includes(g)){{
            btn.classList.add("active");
        }}

        btn.onclick = () => {{
            if(selectedGenres.includes(g)){{
                selectedGenres = selectedGenres.filter(x=>x!==g);
                btn.classList.remove("active");
            }} else {{
                selectedGenres.push(g);
                btn.classList.add("active");
            }}

            render(true);
        }};

        genreButtons.appendChild(btn);
    }});
}}

function updateType(t){{
    currentType=t;
    if(t==="movie" || t==="tv"){{
        currentList=allData.filter(x=>x.type===t);
        genreButtons.style.display='flex';
        selectedGenres = [];
        populateGenres();
    }} else if(t==="favorites"){{
        currentList=allData.filter(x=>favorites.includes(x.id));
        genreButtons.style.display='none';
        selectedGenres = [];
    }} else if(t==="recent"){{
        currentList=allData.filter(x=>recentList.includes(x.id));
        genreButtons.style.display='none';
        selectedGenres = [];
    }}
    render(true);
}}

/* Eventi UI */
document.getElementById('typeSelect').onchange=e=>updateType(e.target.value);
document.getElementById('searchBox').oninput=()=>render(true);
document.getElementById('loadMore').onclick=()=>render(false);
document.getElementById('randomPick').onclick = () => {{
    if(allData.length === 0) return;
    const randomItem = allData[Math.floor(Math.random() * allData.length)];
    openInfo(randomItem);
}};

/* stato iniziale nella history */
history.replaceState({{page:"grid"}}, "", "#grid");

fetch("data.json")
  .then(res => res.json())
  .then(data => {{
      allData = data;
      updateType('movie');
      showLatest();
  }})
  .catch(err => {{
      console.error("Errore caricamento JSON:", err);
  }});
</script>
</body>
</html>
"""
    return html


def main():
    api_key = get_api_key()
    entries = []
    latest_entries = ""

    # Carica vecchi titoli dall'archivio, se esiste
    try:
        old_entries = load_archive()
    except FileNotFoundError:
        old_entries = []

    # Indice dei titoli già salvati: evita nuove richieste a TMDB
    old_by_key = {
        (str(e.get("id")), e.get("type")): e
        for e in old_entries
    }

    # Ciclo sulle sorgenti VIX
    for type_, url in SRC_URLS.items():
        data = fetch_list(url)
        ids = extract_ids(data)

        for idx, tmdb_id in enumerate(ids):

            # Controlla se il titolo è già nell'archivio
            existing = old_by_key.get((str(tmdb_id), type_))

            if existing:
                existing.setdefault("backdrop", "")
                entries.append(existing)

                # Mantiene le ultime novità nella sezione iniziale
                if idx < 10:
                    latest_entries += (
                        f"<img class='poster' src='{existing.get('poster', '')}' "
                        f"alt='{existing.get('title', '')}' "
                        f"title='{existing.get('title', '')}'>\n"
                    )

                continue

            # Solo i titoli nuovi vengono richiesti a TMDB
            try:
                info = tmdb_get(api_key, type_, tmdb_id)
            except:
                info = None
            if not info:
                continue

            title = info.get("title") or info.get("name") or f"ID {tmdb_id}"
            poster = TMDB_IMAGE_BASE + info["poster_path"] if info.get("poster_path") else ""
            backdrop = TMDB_BACKDROP_BASE + info["backdrop_path"] if info.get("backdrop_path") else ""
            genres = [g["name"] for g in info.get("genres", [])]
            vote = info.get("vote_average", 0)
            overview = info.get("overview", "")
            link = VIX_LINK_MOVIE.format(tmdb_id) if type_ == "movie" else ""
            seasons = info.get("number_of_seasons", 1) if type_ == "tv" else 0
            episodes = {str(s["season_number"]): s.get("episode_count", 1) 
                        for s in info.get("seasons", []) if s.get("season_number")} if type_ == "tv" else {}

            year = (info.get("release_date") or info.get("first_air_date") or "")[:4]

            runtime_list = info.get("episode_run_time") or []
            duration = info.get("runtime") or (runtime_list[0] if runtime_list else None)

            cast = [c["name"] for c in info.get("credits", {}).get("cast", [])] if info.get("credits") else []
            directors = [c["name"] for c in info.get("credits", {}).get("crew", []) if c.get("job") == "Director"] if info.get("credits") else []


            # --- PEGI (EU / ITA, NO USA) ---
            pegi = ""

            if type_ == "movie":
                for r in info.get("release_dates", {}).get("results", []):
                    if r.get("iso_3166_1") in ("IT", "FR", "DE", "ES", "GB"):
                        for rel in r.get("release_dates", []):
                            cert = rel.get("certification")
                            if cert and cert.isdigit() and cert != "0":
                                pegi = f"PEGI {cert}"
                                break

                    if pegi:
                        break

            elif type_ == "tv":
                for r in info.get("content_ratings", {}).get("results", []):
                    if r.get("iso_3166_1") in ("IT", "FR", "DE", "ES", "GB"):
                        cert = r.get("rating")
                        digits = "".join(filter(str.isdigit, cert or ""))
                        if digits in ("12", "14", "16", "18"):
                            pegi = f"PEGI {digits}"
                            break





            entries.append({
                "id": str(tmdb_id),
                "title": title,
                "poster": poster,
                "backdrop": backdrop,
                "genres": genres,
                "vote": vote,
                "overview": overview,
                "link": link,
                "type": type_,
                "pegi": pegi,
                "seasons": seasons,
                "episodes": episodes,
                "duration": duration or 0,
                "year": year or "",
                "cast": cast,
                "directors": directors
            })

            # Solo prime 10 per latest
            if idx < 10:
                latest_entries += f"<img class='poster' src='{poster}' alt='{title}' title='{title}'>\n"

    # --- Unione con l'archivio esistente e metti nuovi in testa ---
    old_dict = {e["id"]: e for e in old_entries}

    # Lista finale: prima i nuovi, poi i vecchi che non sono nuovi
    all_entries = entries.copy()  # nuovi in cima

    new_keys = {
        (str(e.get("id")), e.get("type"))
        for e in entries
    }

    for e in old_entries:
        key = (str(e.get("id")), e.get("type"))

        if key not in new_keys:
            e.setdefault("backdrop", "")
            all_entries.append(e)


    # Debug e salvataggio
    print(f"Totale entries da salvare: {len(all_entries)}")
    save_archive(all_entries)
    print(f"Archivio salvato su {ARCHIVE_FILE}")

        # Salva database JSON separato
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(all_entries, f, ensure_ascii=False)

    # Genera HTML finale
    html = build_html(latest_entries)
    with open(OUTPUT_HTML, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"Generato {OUTPUT_HTML} con {len(all_entries)} elementi e ultime novità scrollabili")

if __name__ == "__main__":
    main()
