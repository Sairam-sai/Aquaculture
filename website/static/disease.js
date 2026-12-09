const COND = {
  healthy:    { label: "Healthy",    color: "#15803d" },
  white_spot: { label: "White spot", color: "#2563eb" },
  red_head:   { label: "Red head",   color: "#dc2626" },
  black_head: { label: "Black head", color: "#1f2937" },
};
const $ = (id) => document.getElementById(id);
const canvas = $("canvas"), ctx = canvas.getContext("2d");
let current = null, photo = null, highlight = -1;

function setStatus(html, isError) {
  const s = $("status");
  s.innerHTML = html;
  s.className = "status" + (isError ? " error" : "");
}

async function analyze(file) {
  if (!file) return;
  $("result").classList.add("hidden");
  setStatus('<span class="spinner"></span>Checking the shrimps&hellip; (a few seconds)');
  const form = new FormData();
  form.append("image", file);
  try {
    const res = await fetch("/api/disease", { method: "POST", body: form });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Server error " + res.status);
    show(data);
  } catch (e) {
    setStatus("Could not check this photo: " + e.message, true);
  }
}

function show(data) {
  current = data;
  highlight = -1;
  photo = new Image();
  photo.onload = () => { canvas.width = data.width; canvas.height = data.height; draw(); };
  photo.src = data.image;

  const sick = data.total - data.counts.healthy;
  $("verdict").textContent = data.total === 0 ? "No shrimps found"
    : `${data.total} shrimp${data.total === 1 ? "" : "s"} on the tray`;
  $("summary").textContent = data.total ? "Summary: " + data.summary : "Try a clearer photo taken from above the tray.";
  const alert = $("alert");
  alert.className = "alert " + (sick ? "bad" : "ok") + (data.total === 0 ? " hidden" : "");
  alert.textContent = sick
    ? `${sick} of ${data.total} shrimp${data.total === 1 ? "" : "s"} show signs of disease`
    : "All shrimps look healthy";

  $("tiles").innerHTML = Object.entries(COND).map(([k, c]) =>
    `<div class="tile${data.counts[k] ? "" : " zero"}" style="--c:${c.color}">
       <div class="n">${data.counts[k]}</div><div class="l">${c.label}</div></div>`).join("");

  $("rows").innerHTML = data.shrimps.map((s, i) =>
    `<tr class="row" data-i="${i}"><td>${i + 1}</td>
       <td><span class="dot" style="--c:${COND[s.condition].color}"></span>${COND[s.condition].label}</td>
       <td class="conf">${Math.round(s.confidence * 100)}%</td></tr>`).join("");
  document.querySelectorAll("tr.row").forEach((tr) => {
    tr.onmouseenter = () => { highlight = +tr.dataset.i; draw(); };
    tr.onmouseleave = () => { highlight = -1; draw(); };
  });

  $("status").classList.add("hidden");
  $("result").classList.remove("hidden");
}

function draw() {
  if (!photo || !photo.complete) return;
  ctx.drawImage(photo, 0, 0);
  const lw = Math.max(3, canvas.width / 300), fs = Math.max(18, canvas.width / 45);
  current.shrimps.forEach((s, i) => {
    const [x1, y1, x2, y2] = s.box, c = COND[s.condition].color;
    const dim = highlight >= 0 && highlight !== i;
    ctx.globalAlpha = dim ? 0.25 : 1;
    ctx.lineWidth = highlight === i ? lw * 2 : lw;
    ctx.strokeStyle = c;
    ctx.strokeRect(x1, y1, x2 - x1, y2 - y1);
    const tag = `${i + 1} ${COND[s.condition].label}`;
    ctx.font = `600 ${fs}px system-ui, sans-serif`;
    const w = ctx.measureText(tag).width + fs * 0.6, h = fs * 1.35;
    const ty = y1 - h < 0 ? y1 : y1 - h;
    ctx.fillStyle = c;
    ctx.fillRect(x1 - lw / 2, ty, w, h);
    ctx.fillStyle = "#fff";
    ctx.fillText(tag, x1 + fs * 0.3 - lw / 2, ty + fs * 1.02);
  });
  ctx.globalAlpha = 1;
}

// reset the input so picking the same photo again still triggers a check
$("file").onchange = (e) => { analyze(e.target.files[0]); e.target.value = ""; };
$("camera").onchange = (e) => { analyze(e.target.files[0]); e.target.value = ""; };
const drop = $("upload");
["dragenter", "dragover"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add("drag"); }));
["dragleave", "drop"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove("drag"); }));
drop.addEventListener("drop", (e) => analyze(e.dataTransfer.files[0]));
