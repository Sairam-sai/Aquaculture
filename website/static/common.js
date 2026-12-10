// Shared helpers for the photo/video sections: upload box, server call, drawing boxes.
const $ = (id) => document.getElementById(id);

function setStatus(html, isError) {
  const s = $("status");
  s.innerHTML = html;
  s.className = "status" + (isError ? " error" : "");
}

// Wire the drop zone plus any file inputs to onFile(file).
function setupUpload(onFile) {
  document.querySelectorAll("input[type=file]").forEach((inp) => {
    inp.onchange = (e) => { if (e.target.files[0]) onFile(e.target.files[0]); e.target.value = ""; };
  });
  const drop = $("upload");
  ["dragenter", "dragover"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add("drag"); }));
  ["dragleave", "drop"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove("drag"); }));
  drop.addEventListener("drop", (e) => { if (e.dataTransfer.files[0]) onFile(e.dataTransfer.files[0]); });
}

// POST a file (plus extra form fields) and return the JSON answer, showing progress meanwhile.
async function send(url, field, file, waitText, extra = {}) {
  $("result").classList.add("hidden");
  setStatus(`<span class="spinner"></span>${waitText}`);
  const form = new FormData();
  form.append(field, file);
  Object.entries(extra).forEach(([k, v]) => form.append(k, v));
  try {
    const res = await fetch(url, { method: "POST", body: form });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || "Server error " + res.status);
    $("status").classList.add("hidden");
    $("result").classList.remove("hidden");
    return data;
  } catch (e) {
    setStatus("Could not check this file: " + e.message, true);
    return null;
  }
}

// Box viewer: items = [{box:[x1,y1,x2,y2], color, label}]. Returns a function to redraw with a highlight.
function boxViewer(canvas, imageUrl, width, height, items) {
  const ctx = canvas.getContext("2d"), img = new Image();
  canvas.width = width; canvas.height = height;
  function draw(highlight = -1) {
    if (!img.complete) return;
    ctx.drawImage(img, 0, 0);
    const lw = Math.max(3, width / 300), fs = Math.max(18, width / 45);
    items.forEach((it, i) => {
      const [x1, y1, x2, y2] = it.box;
      ctx.globalAlpha = highlight >= 0 && highlight !== i ? 0.25 : 1;
      ctx.lineWidth = highlight === i ? lw * 2 : lw;
      ctx.strokeStyle = it.color;
      ctx.strokeRect(x1, y1, x2 - x1, y2 - y1);
      ctx.font = `600 ${fs}px system-ui, sans-serif`;
      const w = ctx.measureText(it.label).width + fs * 0.6, h = fs * 1.35, ty = y1 - h < 0 ? y1 : y1 - h;
      ctx.fillStyle = it.color;
      ctx.fillRect(x1 - lw / 2, ty, w, h);
      ctx.fillStyle = "#fff";
      ctx.fillText(it.label, x1 + fs * 0.3 - lw / 2, ty + fs * 1.02);
    });
    ctx.globalAlpha = 1;
  }
  img.onload = () => draw();
  img.src = imageUrl;
  return draw;
}

// Table rows that highlight their box on hover.
function linkRows(tbody, draw) {
  tbody.querySelectorAll("tr.row").forEach((tr) => {
    tr.onmouseenter = () => { tr.classList.add("hl"); draw(+tr.dataset.i); };
    tr.onmouseleave = () => { tr.classList.remove("hl"); draw(-1); };
  });
}
