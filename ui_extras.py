"""Look & feel for the website: opening animation, dark/light toggle, language switch (English/Telugu/Hindi).

Pure CSS + JavaScript (no internet needed). Nothing here changes any analysis or result:
the language switch only changes the words shown in the browser.
"""
import json

# ----------------------------------------------------------------------------- styles
CSS = """
.gradio-container {max-width: 1150px !important; margin: auto;}
footer {display:none !important}

/* header with a gentle wave */
html, body {overflow-x:hidden}
#aq-hero {position:relative; overflow:hidden; max-width:100%; border-radius:18px; padding:26px 20px 34px; text-align:center;
  color:#fff; background:linear-gradient(135deg,#0b6e6e 0%,#1597a3 55%,#36b9c9 100%); margin-bottom:6px;}
#aq-hero h1 {margin:0; font-size:34px; color:#fff; letter-spacing:.5px}
#aq-hero p {margin:6px 0 0; opacity:.92; font-size:16px; color:#fff}
#aq-hero .aq-wave {position:absolute; left:0; bottom:-2px; width:200%; height:38px; opacity:.35;
  background:radial-gradient(circle at 25px -8px, transparent 26px, #fff 27px) repeat-x; background-size:50px 38px;
  animation:aqWave 9s linear infinite;}
#aq-hero .aq-wave.w2 {opacity:.18; bottom:4px; animation-duration:14s; animation-direction:reverse}
#aq-hero .aq-swim {display:inline-block; animation:aqBob 3s ease-in-out infinite}
@keyframes aqWave {to {transform:translateX(-50%)}}
@keyframes aqBob {0%,100% {transform:translateY(0) rotate(-4deg)} 50% {transform:translateY(-6px) rotate(4deg)}}

/* home cards */
.aq-cards {flex-wrap:wrap !important; gap:14px !important}
.aq-cards > .aq-card {flex:1 1 210px !important; min-width:0 !important}
.aq-card {border-radius:16px !important; padding:18px !important; transition:transform .2s, box-shadow .2s;
  border:1px solid var(--border-color-primary) !important; background:var(--block-background-fill) !important;
  animation:aqUp .5s ease both;}
.aq-card:hover {transform:translateY(-4px); box-shadow:0 10px 24px rgba(0,0,0,.15);}
.aq-card .aq-ico {font-size:42px; line-height:1}
.aq-card h3 {margin:8px 0 4px !important}
.aq-card p {margin:0 0 10px !important; opacity:.8; min-height:42px}
.aq-steps {display:flex; gap:10px; flex-wrap:wrap; justify-content:center; margin:6px 0}
.aq-steps div {flex:1 1 200px; border-radius:12px; padding:12px; text-align:center; font-weight:600;
  background:var(--background-fill-secondary); animation:aqUp .6s ease both}
.aq-legend {text-align:center; font-size:14px; opacity:.85}
.aq-legend b.g {color:#0f8a5f} .aq-legend b.a {color:#d68910} .aq-legend b.r {color:#c0392b}

/* motion */
.tabitem {animation:aqFade .45s ease both}
div[style*="border-radius:14px"] {animation:aqPop .45s cubic-bezier(.2,1.4,.4,1) both}
@keyframes aqFade {from {opacity:0; transform:translateY(8px)} to {opacity:1; transform:none}}
@keyframes aqUp {from {opacity:0; transform:translateY(16px)} to {opacity:1; transform:none}}
@keyframes aqPop {from {opacity:0; transform:scale(.92)} to {opacity:1; transform:scale(1)}}
.aq-live {display:inline-block; animation:aqPulse 1.6s ease-in-out infinite}
@keyframes aqPulse {0%,100% {transform:scale(1); opacity:1} 50% {transform:scale(1.35); opacity:.6}}

/* friendly buttons + empty states */
button.lg, button.primary {min-height:52px; font-size:17px !important; border-radius:12px !important;
  transition:transform .15s, box-shadow .15s}
button.primary:hover {transform:translateY(-2px); box-shadow:0 6px 16px rgba(0,128,128,.35)}
button[role="tab"] {font-size:16px !important; padding:10px 14px !important}
.aq-empty {border:2px dashed var(--border-color-primary); border-radius:14px; padding:28px; text-align:center;
  opacity:.75; font-size:16px}
.aq-empty .big {font-size:36px; display:block; margin-bottom:6px}
table {font-size:15px}
/* result cards always white text, in light and dark */
div[style*="color:white"], div[style*="color:white"] * {color:#fff !important}

/* toolbar: language + theme */
#aq-bar {position:fixed; top:10px; right:12px; z-index:9998; display:flex; gap:8px; align-items:center;
  background:rgba(255,255,255,.95); color:#123; border-radius:24px; padding:6px 10px; box-shadow:0 4px 14px rgba(0,0,0,.18)}
.dark #aq-bar {background:rgba(30,35,40,.92)}
#aq-bar select, #aq-bar button {font-size:15px; font-weight:600; border-radius:16px; border:1px solid #9aa; padding:5px 10px;
  background:transparent; color:inherit; cursor:pointer}
.dark #aq-bar {color:#eee}

/* opening animation */
#aq-splash {position:fixed; inset:0; z-index:9999; display:flex; flex-direction:column; align-items:center;
  justify-content:center; background:radial-gradient(circle at 50% 40%,#1597a3,#08474f); color:#fff;
  transition:opacity .6s ease, visibility .6s;}
#aq-splash.hide {opacity:0; visibility:hidden}
#aq-splash .sh {font-size:84px; animation:aqSwim 1.8s ease-in-out infinite}
#aq-splash h2 {margin:14px 0 4px; font:700 30px system-ui,sans-serif; letter-spacing:1px; color:#fff}
#aq-splash p {margin:0; opacity:.85; font:16px system-ui,sans-serif}
#aq-splash .ring {position:absolute; width:120px; height:120px; border:3px solid rgba(255,255,255,.5);
  border-radius:50%; animation:aqRing 2s ease-out infinite}
#aq-splash .ring.r2 {animation-delay:.7s}
#aq-splash .bub {position:absolute; bottom:-20px; width:12px; height:12px; border-radius:50%;
  background:rgba(255,255,255,.55); animation:aqBub 3s linear infinite}
@keyframes aqSwim {0%,100% {transform:translateX(-26px) rotate(-8deg)} 50% {transform:translateX(26px) rotate(8deg)}}
@keyframes aqRing {from {transform:scale(.4); opacity:1} to {transform:scale(3.2); opacity:0}}
@keyframes aqBub {to {transform:translateY(-110vh)}}

/* phones */
@media (max-width: 700px) {
  .tab-wrapper, .tab-container {min-width:0 !important; max-width:100% !important; flex-wrap:wrap !important; height:auto !important}
  button[role="tab"] {font-size:14px !important; padding:8px 8px !important}
  .gradio-container, .main, .wrap, main.contain {min-width:0 !important; max-width:100vw !important}
  #aq-hero h1 {font-size:25px} #aq-hero {padding:20px 10px 30px}
  #aq-bar {position:static; justify-content:center; margin:6px auto; width:max-content}
  .gradio-container {padding:6px !important}
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {animation:none !important; transition:none !important}
  #aq-splash {display:none !important}
}
"""

HERO = """<div id="aq-hero"><h1><span class="aq-swim">🦐</span> <span>Shrimp Health Check</span></h1>
<p>Pond monitor: shrimp health, camera, aerator and predators</p>
<div class="aq-wave"></div><div class="aq-wave w2"></div></div>"""


def empty(icon, text):
    return f"<div class='aq-empty'><span class='big'>{icon}</span>{text}</div>"


# ----------------------------------------------------------------------------- translations
# Exact English text shown on the page -> Telugu / Hindi.
T = {
 "te": {
  "Shrimp Health Check": "రొయ్యల ఆరోగ్య తనిఖీ",
  "Pond monitor: shrimp health, camera, aerator and predators": "చెరువు పర్యవేక్షణ: రొయ్యల ఆరోగ్యం, కెమెరా, ఏరేటర్, వేటాడే జీవులు",
  "🏠 Home": "🏠 హోమ్", "⬆️ Upload photo": "⬆️ ఫోటో అప్‌లోడ్", "📷 Raspberry Pi camera": "📷 రాస్ప్‌బెర్రీ పై కెమెరా",
  "🌀 Aerator check": "🌀 ఏరేటర్ తనిఖీ", "🦅 Predator alert": "🦅 వేటాడే జీవుల హెచ్చరిక",
  "Shrimp health": "రొయ్యల ఆరోగ్యం", "Raspberry Pi camera": "రాస్ప్‌బెర్రీ పై కెమెరా", "Aerator check": "ఏరేటర్ తనిఖీ",
  "Predator alert": "వేటాడే జీవుల హెచ్చరిక",
  "Upload a tray photo and find sick shrimp.": "ట్రే ఫోటో అప్‌లోడ్ చేసి అనారోగ్య రొయ్యలను కనుగొనండి.",
  "Automatic photos from the pond camera.": "చెరువు కెమెరా నుండి ఆటోమేటిక్ ఫోటోలు.",
  "Is the aerator running? Check with a short video.": "ఏరేటర్ పనిచేస్తోందా? చిన్న వీడియోతో తనిఖీ చేయండి.",
  "Birds, snakes, crabs or animals near the pond?": "చెరువు దగ్గర పక్షులు, పాములు, పీతలు లేదా జంతువులు ఉన్నాయా?",
  "Open →": "తెరవండి →", "How to use": "ఎలా ఉపయోగించాలి",
  "1. Choose a section": "1. ఒక విభాగాన్ని ఎంచుకోండి", "2. Upload a photo or video": "2. ఫోటో లేదా వీడియో అప్‌లోడ్ చేయండి",
  "3. Read the coloured result card": "3. రంగు ఫలిత కార్డును చదవండి",
  "Green = good": "ఆకుపచ్చ = బాగుంది", "Amber = watch": "పసుపు = గమనించండి", "Red = act now": "ఎరుపు = వెంటనే చర్య తీసుకోండి",
  "Live status": "ప్రస్తుత స్థితి", "Last Pi result:": "చివరి Pi ఫలితం:", "No Pi photo yet.": "ఇంకా Pi ఫోటో లేదు.",
  "Check health": "ఆరోగ్యం తనిఖీ చేయండి", "📸 Take photo now": "📸 ఇప్పుడే ఫోటో తీయండి", "Check aerator": "ఏరేటర్ తనిఖీ చేయండి",
  "Check for predators": "వేటాడే జీవుల కోసం తనిఖీ", "Shrimp photo": "రొయ్యల ఫోటో",
  "Check every shrimp in the photo separately": "ఫోటోలోని ప్రతి రొయ్యను విడిగా తనిఖీ చేయండి",
  "Shrimp-finding sensitivity": "రొయ్యలను గుర్తించే సున్నితత్వం", "Probability of each class": "ప్రతి రకం సంభావ్యత",
  "Share of shrimp in each class": "ప్రతి రకంలో రొయ్యల వాటా",
  "Checked shrimp (green = healthy, red = sick)": "తనిఖీ చేసిన రొయ్యలు (ఆకుపచ్చ = ఆరోగ్యం, ఎరుపు = అనారోగ్యం)",
  "Latest tray photo (green = healthy, red = sick)": "తాజా ట్రే ఫోటో (ఆకుపచ్చ = ఆరోగ్యం, ఎరుపు = అనారోగ్యం)",
  "Last 12 photos": "చివరి 12 ఫోటోలు", "Aerator video (best)": "ఏరేటర్ వీడియో (ఉత్తమం)", "…or a photo": "…లేదా ఒక ఫోటో",
  "Settings (calibration)": "సెట్టింగ్‌లు (కాలిబ్రేషన్)", "Water-movement threshold": "నీటి కదలిక పరిమితి",
  "Foam threshold (share of picture)": "నురుగు పరిమితి (చిత్రంలో వాటా)",
  "Checked picture (light blue = foam)": "తనిఖీ చేసిన చిత్రం (లేత నీలం = నురుగు)", "Pond photo": "చెరువు ఫోటో",
  "Sensitivity (lower = finds more)": "సున్నితత్వం (తక్కువ = ఎక్కువ కనుగొంటుంది)",
  "Found (red = predator, orange = small predator, blue = person)": "కనుగొన్నవి (ఎరుపు = వేటాడే జీవి, నారింజ = చిన్న వేటాడే జీవి, నీలం = వ్యక్తి)",
  "Also show a second shrimp count (YOLOE-26s online model, blue boxes)": "రెండవ రొయ్యల లెక్కను కూడా చూపించు (YOLOE-26s ఆన్‌లైన్ మోడల్, నీలం పెట్టెలు)",
  "Also show a second shrimp count on Pi photos (YOLOE-26s online model)": "Pi ఫోటోలపై రెండవ రొయ్యల లెక్కను కూడా చూపించు (YOLOE-26s ఆన్‌లైన్ మోడల్)",
  "Lower finds more shrimp, higher finds only clear ones.": "తక్కువ అయితే ఎక్కువ రొయ్యలు, ఎక్కువ అయితే స్పష్టమైనవి మాత్రమే.",
  "Lower finds more, but may give false alarms.": "తక్కువ అయితే ఎక్కువ కనుగొంటుంది, కానీ తప్పుడు హెచ్చరికలు రావచ్చు.",
  "Drop Image Here": "చిత్రాన్ని ఇక్కడ వదలండి", "Drop Video Here": "వీడియోను ఇక్కడ వదలండి", "- or -": "- లేదా -",
  "Click to Upload": "అప్‌లోడ్ చేయడానికి క్లిక్ చేయండి",
  "Upload a photo to start.": "ప్రారంభించడానికి ఫోటో అప్‌లోడ్ చేయండి.",
  "Upload a video or photo to start.": "ప్రారంభించడానికి వీడియో లేదా ఫోటో అప్‌లోడ్ చేయండి.",
  "Upload a pond photo to start.": "ప్రారంభించడానికి చెరువు ఫోటో అప్‌లోడ్ చేయండి.",
  "🦐 Real shrimp": "🦐 నిజమైన రొయ్యలు",
  "Real shrimp": "నిజమైన రొయ్యలు",
  "Count and health check for photos of real shrimp.": "నిజమైన రొయ్యల ఫోటోలకు లెక్క మరియు ఆరోగ్య తనిఖీ.",
  "For photos of real shrimp. Uses models trained on real-shrimp photos: it finds and counts each shrimp, then checks it for white spot, black gill and yellow head.": "నిజమైన రొయ్యల ఫోటోల కోసం. నిజమైన రొయ్యల ఫోటోలపై శిక్షణ పొందిన మోడళ్లను ఉపయోగిస్తుంది: ప్రతి రొయ్యను కనుగొని లెక్కిస్తుంది, ఆపై వైట్ స్పాట్, బ్లాక్ గిల్, యెల్లో హెడ్ కోసం తనిఖీ చేస్తుంది.",
  "Real shrimp photo": "నిజమైన రొయ్యల ఫోటో",
  "One shrimp, close-up (check the whole photo)": "ఒక రొయ్య, దగ్గరగా (మొత్తం ఫోటోను తనిఖీ చేయండి)",
  "Check real shrimp": "నిజమైన రొయ్యలను తనిఖీ చేయండి",
  "📷 Check the last Raspberry Pi photo": "📷 చివరి రాస్ప్‌బెర్రీ పై ఫోటోను తనిఖీ చేయండి",
  "Upload a photo of real shrimp to start.": "ప్రారంభించడానికి నిజమైన రొయ్యల ఫోటో అప్‌లోడ్ చేయండి.",
  "white spot (WSSV)": "వైట్ స్పాట్ (WSSV)",
  "black gill": "బ్లాక్ గిల్",
  "white spot + black gill": "వైట్ స్పాట్ + బ్లాక్ గిల్",
  "yellow head": "యెల్లో హెడ్",
  "unsure": "ఖచ్చితంగా తెలియదు",
  "🤖 Also ask Gemini AI (sends the photo to Google, needs internet)": "🤖 Gemini AI ను కూడా అడగండి (ఫోటో Google కు పంపబడుతుంది, ఇంటర్నెట్ అవసరం)",
  "Gemini is ready.": "Gemini సిద్ధంగా ఉంది.",
  "Not set up yet: tick it and press Check to see how (free key).": "ఇంకా సెటప్ కాలేదు: టిక్ చేసి Check నొక్కండి, ఎలాగో చూపిస్తుంది (ఉచిత కీ).",
  "CHECK BY EYE": "కంటితో చూడండి",
  "Shrimp finder (counting model)": "రొయ్యలను కనుగొనే మోడల్ (లెక్కింపు)",
  "The first one is the most accurate on our real tray photos.": "మొదటిది మా నిజమైన ట్రే ఫోటోలపై అత్యంత ఖచ్చితమైనది.",
  "Leftover feed check": "మిగిలిన మేత తనిఖీ",
  "Our model (offline)": "మా మోడల్ (ఆఫ్‌లైన్)",
  "Off": "ఆఫ్",
  "🔍 Check shrimp": "🔍 రొయ్యలను తనిఖీ చేయండి",
  "📷 Use the last Raspberry Pi photo": "📷 చివరి Raspberry Pi ఫోటో వాడండి",
  "⚙️ Advanced settings": "⚙️ అధునాతన సెట్టింగ్‌లు",
  "Add a photo and press Check shrimp.": "ఫోటో జోడించి రొయ్యలను తనిఖీ చేయండి నొక్కండి.",
  "📊 Share of shrimp in each class": "📊 ప్రతి తరగతిలో రొయ్యల వాటా",
  "Checked shrimp (green = healthy, red = sick, orange = unsure)": "తనిఖీ చేసిన రొయ్యలు (ఆకుపచ్చ = ఆరోగ్యం, ఎరుపు = జబ్బు, నారింజ = అనిశ్చితం)",
  "🤖 Double-check with Gemini AI": "🤖 Gemini AI తో మళ్ళీ తనిఖీ చేయండి",
  "Needs internet; the photo is sent to Google.": "ఇంటర్నెట్ అవసరం; ఫోటో Google కు పంపబడుతుంది.",
  "HEALTHY": "ఆరోగ్యంగా ఉంది", "NOT HEALTHY": "ఆరోగ్యంగా లేదు", "NO SHRIMP FOUND": "రొయ్యలు కనబడలేదు",
  "NO PREDATORS SEEN": "వేటాడే జీవులు కనబడలేదు", "PREDATOR ALERT": "వేటాడే జీవి హెచ్చరిక",
  "SMALL PREDATORS SEEN": "చిన్న వేటాడే జీవులు కనబడ్డాయి", "PERSON NEAR THE POND": "చెరువు దగ్గర వ్యక్తి",
  "AERATOR RUNNING": "ఏరేటర్ పనిచేస్తోంది", "AERATOR NOT RUNNING / WEAK": "ఏరేటర్ పనిచేయడం లేదు / బలహీనంగా ఉంది",
  "Water movement or foam was found.": "నీటి కదలిక లేదా నురుగు కనబడింది.",
  "Little water movement and foam.": "నీటి కదలిక, నురుగు తక్కువగా ఉన్నాయి.",
  "Nothing from the predator list was found in this photo.": "ఈ ఫోటోలో వేటాడే జీవుల జాబితాలోనిది ఏదీ కనబడలేదు.",
  "Most likely:": "ఎక్కువ అవకాశం:", "Shrimp": "రొయ్య", "Result": "ఫలితం", "Sure": "నమ్మకం", "Found": "కనుగొన్నది",
  "Last photo:": "చివరి ఫోటో:", "from": "నుండి", "shrimp": "రొయ్యలు",
  "🔵 Second count (YOLOE-26s online model):": "🔵 రెండవ లెక్క (YOLOE-26s ఆన్‌లైన్ మోడల్):",
  "Measure": "కొలత", "Value": "విలువ", "✅ Healthy": "✅ ఆరోగ్యం", "healthy": "ఆరోగ్యం",
  "white spot": "వైట్ స్పాట్", "white_spot": "వైట్ స్పాట్", "red head": "రెడ్ హెడ్", "red_head": "రెడ్ హెడ్",
  "black head": "బ్లాక్ హెడ్", "black_head": "బ్లాక్ హెడ్", "Camera": "కెమెరా",
  "⚪ No camera has connected since the website started.": "⚪ వెబ్‌సైట్ ప్రారంభమైనప్పటి నుండి ఏ కెమెరా కనెక్ట్ కాలేదు.",
  "Waiting for the first photo from the Raspberry Pi camera…": "రాస్ప్‌బెర్రీ పై కెమెరా నుండి మొదటి ఫోటో కోసం ఎదురుచూస్తోంది…",
  "Upload a short video (3–5 s) of the aerator, filmed from one spot. A photo also works, but then only the white foam is checked.":
   "ఒకే చోట నుండి తీసిన ఏరేటర్ చిన్న వీడియో (3–5 సె) అప్‌లోడ్ చేయండి. ఫోటో కూడా పనిచేస్తుంది, కానీ అప్పుడు తెల్లని నురుగు మాత్రమే తనిఖీ అవుతుంది.",
  "Upload a photo of the pond or bunds to check for birds, dogs, cats, snakes, crabs, frogs, lizards and people.":
   "పక్షులు, కుక్కలు, పిల్లులు, పాములు, పీతలు, కప్పలు, బల్లులు, మనుషుల కోసం చెరువు లేదా గట్ల ఫోటో అప్‌లోడ్ చేయండి.",
  "Screening aid only, trained on public images. Confirm any disease with a PCR test or your aquaculture technician before treating the pond.":
   "ఇది ప్రాథమిక తనిఖీ సహాయం మాత్రమే, పబ్లిక్ చిత్రాలపై శిక్షణ పొందింది. చెరువుకు చికిత్స చేసే ముందు PCR పరీక్ష లేదా మీ ఆక్వా టెక్నీషియన్‌తో వ్యాధిని నిర్ధారించుకోండి.",
 },
 "hi": {
  "Shrimp Health Check": "झींगा स्वास्थ्य जाँच",
  "Pond monitor: shrimp health, camera, aerator and predators": "तालाब निगरानी: झींगा स्वास्थ्य, कैमरा, एरेटर और शिकारी",
  "🏠 Home": "🏠 होम", "⬆️ Upload photo": "⬆️ फ़ोटो अपलोड", "📷 Raspberry Pi camera": "📷 रास्पबेरी पाई कैमरा",
  "🌀 Aerator check": "🌀 एरेटर जाँच", "🦅 Predator alert": "🦅 शिकारी चेतावनी",
  "Shrimp health": "झींगा स्वास्थ्य", "Raspberry Pi camera": "रास्पबेरी पाई कैमरा", "Aerator check": "एरेटर जाँच",
  "Predator alert": "शिकारी चेतावनी",
  "Upload a tray photo and find sick shrimp.": "ट्रे की फ़ोटो अपलोड करें और बीमार झींगे खोजें।",
  "Automatic photos from the pond camera.": "तालाब कैमरे से अपने-आप फ़ोटो।",
  "Is the aerator running? Check with a short video.": "क्या एरेटर चल रहा है? छोटे वीडियो से जाँचें।",
  "Birds, snakes, crabs or animals near the pond?": "तालाब के पास पक्षी, साँप, केकड़े या जानवर?",
  "Open →": "खोलें →", "How to use": "कैसे इस्तेमाल करें",
  "1. Choose a section": "1. एक भाग चुनें", "2. Upload a photo or video": "2. फ़ोटो या वीडियो अपलोड करें",
  "3. Read the coloured result card": "3. रंगीन नतीजा कार्ड पढ़ें",
  "Green = good": "हरा = ठीक", "Amber = watch": "पीला = ध्यान दें", "Red = act now": "लाल = तुरंत कदम उठाएँ",
  "Live status": "अभी की स्थिति", "Last Pi result:": "आख़िरी Pi नतीजा:", "No Pi photo yet.": "अभी कोई Pi फ़ोटो नहीं।",
  "Check health": "स्वास्थ्य जाँचें", "📸 Take photo now": "📸 अभी फ़ोटो लें", "Check aerator": "एरेटर जाँचें",
  "Check for predators": "शिकारियों की जाँच करें", "Shrimp photo": "झींगे की फ़ोटो",
  "Check every shrimp in the photo separately": "फ़ोटो में हर झींगे को अलग से जाँचें",
  "Shrimp-finding sensitivity": "झींगे खोजने की संवेदनशीलता", "Probability of each class": "हर वर्ग की संभावना",
  "Share of shrimp in each class": "हर वर्ग में झींगों का हिस्सा",
  "Checked shrimp (green = healthy, red = sick)": "जाँचे गए झींगे (हरा = स्वस्थ, लाल = बीमार)",
  "Latest tray photo (green = healthy, red = sick)": "नई ट्रे फ़ोटो (हरा = स्वस्थ, लाल = बीमार)",
  "Last 12 photos": "पिछली 12 फ़ोटो", "Aerator video (best)": "एरेटर वीडियो (सबसे अच्छा)", "…or a photo": "…या एक फ़ोटो",
  "Settings (calibration)": "सेटिंग्स (कैलिब्रेशन)", "Water-movement threshold": "पानी की हलचल की सीमा",
  "Foam threshold (share of picture)": "झाग की सीमा (तस्वीर का हिस्सा)",
  "Checked picture (light blue = foam)": "जाँची गई तस्वीर (हल्का नीला = झाग)", "Pond photo": "तालाब की फ़ोटो",
  "Sensitivity (lower = finds more)": "संवेदनशीलता (कम = ज़्यादा खोजे)",
  "Found (red = predator, orange = small predator, blue = person)": "मिले (लाल = शिकारी, नारंगी = छोटा शिकारी, नीला = व्यक्ति)",
  "Also show a second shrimp count (YOLOE-26s online model, blue boxes)": "दूसरी झींगा गिनती भी दिखाएँ (YOLOE-26s ऑनलाइन मॉडल, नीले बॉक्स)",
  "Also show a second shrimp count on Pi photos (YOLOE-26s online model)": "Pi फ़ोटो पर दूसरी झींगा गिनती भी दिखाएँ (YOLOE-26s ऑनलाइन मॉडल)",
  "Lower finds more shrimp, higher finds only clear ones.": "कम पर ज़्यादा झींगे मिलेंगे, ज़्यादा पर सिर्फ़ साफ़ दिखने वाले।",
  "Lower finds more, but may give false alarms.": "कम पर ज़्यादा मिलेंगे, पर ग़लत चेतावनी भी हो सकती है।",
  "Drop Image Here": "तस्वीर यहाँ छोड़ें", "Drop Video Here": "वीडियो यहाँ छोड़ें", "- or -": "- या -",
  "Click to Upload": "अपलोड करने के लिए क्लिक करें",
  "Upload a photo to start.": "शुरू करने के लिए फ़ोटो अपलोड करें।",
  "Upload a video or photo to start.": "शुरू करने के लिए वीडियो या फ़ोटो अपलोड करें।",
  "Upload a pond photo to start.": "शुरू करने के लिए तालाब की फ़ोटो अपलोड करें।",
  "🦐 Real shrimp": "🦐 असली झींगे",
  "Real shrimp": "असली झींगे",
  "Count and health check for photos of real shrimp.": "असली झींगों की फ़ोटो के लिए गिनती और स्वास्थ्य जाँच।",
  "For photos of real shrimp. Uses models trained on real-shrimp photos: it finds and counts each shrimp, then checks it for white spot, black gill and yellow head.": "असली झींगों की फ़ोटो के लिए। असली झींगों की फ़ोटो पर प्रशिक्षित मॉडल: हर झींगे को खोजकर गिनता है, फिर व्हाइट स्पॉट, ब्लैक गिल और येलो हेड की जाँच करता है।",
  "Real shrimp photo": "असली झींगों की फ़ोटो",
  "One shrimp, close-up (check the whole photo)": "एक झींगा, पास से (पूरी फ़ोटो जाँचें)",
  "Check real shrimp": "असली झींगे जाँचें",
  "📷 Check the last Raspberry Pi photo": "📷 आख़िरी रास्पबेरी पाई फ़ोटो जाँचें",
  "Upload a photo of real shrimp to start.": "शुरू करने के लिए असली झींगों की फ़ोटो अपलोड करें।",
  "white spot (WSSV)": "व्हाइट स्पॉट (WSSV)",
  "black gill": "ब्लैक गिल",
  "white spot + black gill": "व्हाइट स्पॉट + ब्लैक गिल",
  "yellow head": "येलो हेड",
  "unsure": "पक्का नहीं",
  "🤖 Also ask Gemini AI (sends the photo to Google, needs internet)": "🤖 Gemini AI से भी पूछें (फ़ोटो Google को भेजी जाती है, इंटरनेट चाहिए)",
  "Gemini is ready.": "Gemini तैयार है।",
  "Not set up yet: tick it and press Check to see how (free key).": "अभी सेट नहीं है: टिक करें और Check दबाएँ, तरीका दिखेगा (मुफ़्त कुंजी)।",
  "CHECK BY EYE": "आँख से जाँचें",
  "Shrimp finder (counting model)": "झींगा खोजने वाला मॉडल (गिनती)",
  "The first one is the most accurate on our real tray photos.": "पहला मॉडल हमारी असली ट्रे फ़ोटो पर सबसे सटीक है।",
  "Leftover feed check": "बचा हुआ चारा जाँच",
  "Our model (offline)": "हमारा मॉडल (ऑफ़लाइन)",
  "Off": "बंद",
  "🔍 Check shrimp": "🔍 झींगे जाँचें",
  "📷 Use the last Raspberry Pi photo": "📷 आख़िरी Raspberry Pi फ़ोटो लें",
  "⚙️ Advanced settings": "⚙️ उन्नत सेटिंग्स",
  "Add a photo and press Check shrimp.": "फ़ोटो जोड़ें और झींगे जाँचें दबाएँ।",
  "📊 Share of shrimp in each class": "📊 हर वर्ग में झींगों का हिस्सा",
  "Checked shrimp (green = healthy, red = sick, orange = unsure)": "जाँचे गए झींगे (हरा = स्वस्थ, लाल = बीमार, नारंगी = पक्का नहीं)",
  "🤖 Double-check with Gemini AI": "🤖 Gemini AI से दोबारा जाँचें",
  "Needs internet; the photo is sent to Google.": "इंटरनेट चाहिए; फ़ोटो Google को भेजी जाती है।",
  "HEALTHY": "स्वस्थ", "NOT HEALTHY": "स्वस्थ नहीं", "NO SHRIMP FOUND": "कोई झींगा नहीं मिला",
  "NO PREDATORS SEEN": "कोई शिकारी नहीं दिखा", "PREDATOR ALERT": "शिकारी चेतावनी",
  "SMALL PREDATORS SEEN": "छोटे शिकारी दिखे", "PERSON NEAR THE POND": "तालाब के पास व्यक्ति",
  "AERATOR RUNNING": "एरेटर चल रहा है", "AERATOR NOT RUNNING / WEAK": "एरेटर नहीं चल रहा / कमज़ोर",
  "Water movement or foam was found.": "पानी की हलचल या झाग मिला।",
  "Little water movement and foam.": "पानी की हलचल और झाग कम है।",
  "Nothing from the predator list was found in this photo.": "इस फ़ोटो में शिकारियों की सूची से कुछ नहीं मिला।",
  "Most likely:": "सबसे संभावित:", "Shrimp": "झींगा", "Result": "नतीजा", "Sure": "भरोसा", "Found": "मिला",
  "Last photo:": "आख़िरी फ़ोटो:", "from": "से", "shrimp": "झींगे",
  "🔵 Second count (YOLOE-26s online model):": "🔵 दूसरी गिनती (YOLOE-26s ऑनलाइन मॉडल):",
  "Measure": "माप", "Value": "मान", "✅ Healthy": "✅ स्वस्थ", "healthy": "स्वस्थ",
  "white spot": "व्हाइट स्पॉट", "white_spot": "व्हाइट स्पॉट", "red head": "रेड हेड", "red_head": "रेड हेड",
  "black head": "ब्लैक हेड", "black_head": "ब्लैक हेड", "Camera": "कैमरा",
  "⚪ No camera has connected since the website started.": "⚪ वेबसाइट शुरू होने के बाद कोई कैमरा नहीं जुड़ा।",
  "Waiting for the first photo from the Raspberry Pi camera…": "रास्पबेरी पाई कैमरे से पहली फ़ोटो का इंतज़ार…",
  "Upload a short video (3–5 s) of the aerator, filmed from one spot. A photo also works, but then only the white foam is checked.":
   "एक ही जगह से लिया गया एरेटर का छोटा वीडियो (3–5 सेकंड) अपलोड करें। फ़ोटो भी चलेगी, पर तब सिर्फ़ सफ़ेद झाग जाँचा जाएगा।",
  "Upload a photo of the pond or bunds to check for birds, dogs, cats, snakes, crabs, frogs, lizards and people.":
   "पक्षी, कुत्ते, बिल्लियाँ, साँप, केकड़े, मेंढक, छिपकली और लोगों की जाँच के लिए तालाब या मेड़ की फ़ोटो अपलोड करें।",
  "Screening aid only, trained on public images. Confirm any disease with a PCR test or your aquaculture technician before treating the pond.":
   "यह केवल शुरुआती जाँच में मदद है, सार्वजनिक तस्वीरों पर प्रशिक्षित। तालाब का इलाज करने से पहले PCR टेस्ट या अपने एक्वा तकनीशियन से बीमारी की पुष्टि करें।",
 },
}
# patterns with numbers in them: [regex, telugu, hindi]
P = [
 [r"^\((\d+)% sure\)\.$", "($1% నమ్మకం).", "($1% भरोसा)।"],
 [r"^No signs of the trained diseases \((\d+)% sure\)\.$", "శిక్షణ పొందిన వ్యాధుల సంకేతాలు లేవు ($1% నమ్మకం).",
  "प्रशिक्षित बीमारियों के कोई लक्षण नहीं ($1% भरोसा)।"],
 [r"^(\d+) shrimp checked, (\d+) look sick\.$", "$1 రొయ్యలు తనిఖీ చేశాం, $2 అనారోగ్యంగా ఉన్నాయి.",
  "$1 झींगे जाँचे, $2 बीमार लगते हैं।"],
 [r"^is online \(checked in (\d+) s ago\)$", "ఆన్‌లైన్‌లో ఉంది ($1 సె క్రితం తనిఖీ)", "ऑनलाइन है ($1 सेकंड पहले जाँचा)"],
 [r"^is offline \(last seen (.+)\)$", "ఆఫ్‌లైన్‌లో ఉంది (చివరిగా $1కి కనబడింది)", "ऑफ़लाइन है (आख़िरी बार $1 पर दिखा)"],
 [r"^🟡 Leftover feed: (none|a little|a lot) \((\d+) found\)\.$", "🟡 మిగిలిన మేత: $1 ($2 కనుగొనబడ్డాయి).", "🟡 बचा हुआ चारा: $1 ($2 मिले)।"],
 [r"^🦐 (\d+) shrimp counted$", "🦐 $1 రొయ్యలు లెక్కించబడ్డాయి", "🦐 $1 झींगे गिने गए"],
 [r"^🟠 unsure \((.+)\?\)$", "🟠 ఖచ్చితంగా తెలియదు ($1?)", "🟠 पक्का नहीं ($1?)"],
 [r"^🟠 The model is unsure about (\d+) shrimp \(orange boxes\)\. Take a closer, sharper photo of those, or tick 'One shrimp, close-up' for a single shrimp\.$",
  "🟠 $1 రొయ్యల గురించి మోడల్‌కు ఖచ్చితంగా తెలియదు (నారింజ పెట్టెలు). వాటిని దగ్గరగా, స్పష్టంగా ఫోటో తీయండి.",
  "🟠 $1 झींगों के बारे में मॉडल पक्का नहीं है (नारंगी बॉक्स)। उनकी पास से, साफ़ फ़ोटो लें।"],
 [r"^⚠️ (white spot|red head|black head|white spot \(WSSV\)|black gill|white spot \+ black gill|yellow head)$", "⚠️ $1", "⚠️ $1"],
]

HEAD = """
<script>
(function(){
const T = __T__, P = __P__;
const LANGS = [["en","English"],["te","తెలుగు"],["hi","हिन्दी"]];
let lang = new URLSearchParams(location.search).get("lang") || localStorage.getItem("aqLang") || "en";
const SKIP = {SCRIPT:1, STYLE:1, TEXTAREA:1, INPUT:1, SELECT:1, OPTION:1};

function tr(s){
  if (lang === "en") return null;
  const d = T[lang] || {}, k = s.trim();
  if (!k) return null;
  if (d[k]) return s.replace(k, d[k]);
  for (const [re, te, hi] of P){
    const m = k.match(new RegExp(re));
    if (m){
      let out = (lang === "te" ? te : hi).replace(/\\$(\\d)/g, (_, i) => {
        const v = m[+i]; return d[v] || v; });
      return s.replace(k, out);
    }
  }
  return null;
}
let busy = false;
function apply(root){
  if (busy) return; busy = true;
  const w = document.createTreeWalker(root || document.body, NodeFilter.SHOW_TEXT, {acceptNode(n){
    let p = n.parentNode; while (p && p !== document.body){ if (SKIP[p.nodeName] || p.id === "aq-bar") return 2; p = p.parentNode; }
    return 1; }});
  let n; while ((n = w.nextNode())){
    if (n.__aqOrig === undefined || (n.nodeValue !== n.__aqShown)) n.__aqOrig = n.nodeValue;
    const t = tr(n.__aqOrig), want = t === null ? n.__aqOrig : t;
    if (n.nodeValue !== want) n.nodeValue = want;
    n.__aqShown = want;
  }
  busy = false;
}
function setTheme(t){
  const dark = t === "dark";
  document.body.classList.toggle("dark", dark);
  document.documentElement.classList.toggle("dark", dark);
  const b = document.getElementById("aq-theme"); if (b) b.textContent = dark ? "☀️ Light" : "🌙 Dark";
  localStorage.setItem("aqTheme", t);
}
function bar(){
  if (document.getElementById("aq-bar")) return;
  const d = document.createElement("div"); d.id = "aq-bar";
  const s = document.createElement("select"); s.title = "Language / భాష / भाषा";
  for (const [v, l] of LANGS){ const o = document.createElement("option"); o.value = v; o.textContent = "🌐 " + l; s.appendChild(o); }
  s.value = lang;
  s.onchange = () => { lang = s.value; localStorage.setItem("aqLang", lang); document.documentElement.lang = lang; apply(); };
  const b = document.createElement("button"); b.id = "aq-theme"; b.title = "Dark / light";
  b.onclick = () => setTheme(document.body.classList.contains("dark") ? "light" : "dark");
  d.appendChild(s); d.appendChild(b);
  const top = document.querySelector(".gradio-container");
  if (window.innerWidth <= 700 && top) top.prepend(d); else document.body.appendChild(d);
}
function splash(){
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const s = document.createElement("div"); s.id = "aq-splash";
  let bubbles = ""; for (let i = 0; i < 14; i++)
    bubbles += `<span class="bub" style="left:${(i*7.3+3)%100}%;animation-delay:${(i%5)*.35}s;width:${6+i%4*4}px;height:${6+i%4*4}px"></span>`;
  s.innerHTML = `<span class="ring"></span><span class="ring r2"></span><div class="sh">🦐</div>
    <h2>Shrimp Health Check</h2><p>🌊 Pond monitor · loading…</p>` + bubbles;
  const h = s.querySelector("h2"), p = s.querySelector("p");
  const t = tr("Shrimp Health Check"); if (t) h.textContent = t;
  document.body.appendChild(s);
  const start = Date.now();
  const done = () => setTimeout(() => { s.classList.add("hide"); setTimeout(() => s.remove(), 700); },
                                 Math.max(0, 1700 - (Date.now() - start)));
  const wait = setInterval(() => { if (document.querySelector("#aq-hero") || Date.now() - start > 8000){ clearInterval(wait); done(); } }, 100);
}
function init(){
  splash();
  const want = localStorage.getItem("aqTheme");
  // keep the chosen theme even if Gradio sets its own a moment later
  let k = 0; const iv = setInterval(() => { if (want) setTheme(want); bar(); apply(); if (++k > 15) clearInterval(iv); }, 200);
  if (!want) setTimeout(() => setTheme(document.body.classList.contains("dark") ? "dark" : "light"), 400);
  new MutationObserver(() => { if (!busy) requestAnimationFrame(() => apply()); })
    .observe(document.body, {childList:true, subtree:true, characterData:true});
  document.documentElement.lang = lang;
  // Gradio may set its own theme after loading: put the saved choice back
  new MutationObserver(() => { const t = localStorage.getItem("aqTheme");
    if (t && document.body.classList.contains("dark") !== (t === "dark")) setTheme(t); })
    .observe(document.body, {attributes:true, attributeFilter:["class"]});
}
if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
</script>
""".replace("__T__", json.dumps(T, ensure_ascii=False)).replace("__P__", json.dumps(P, ensure_ascii=False))
