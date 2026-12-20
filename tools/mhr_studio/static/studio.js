// BeautyOpt MHR studio front end (Issue #58 step 3). Talks only to the local server that served it.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

const token = document.querySelector('meta[name="studio-token"]').content;
const $ = (id) => document.getElementById(id);
const statusEl = $("status");

async function api(path, body) {
  const init = { headers: { "X-Studio-Token": token } };
  if (body !== undefined) {
    init.method = "POST";
    init.headers["Content-Type"] = "application/json";
    init.body = JSON.stringify(body);
  }
  const res = await fetch(path, init);
  if (!res.ok) {
    let message = `${res.status}`;
    try { message = (await res.json()).error || message; } catch { /* binary or empty */ }
    throw new Error(message);
  }
  return res;
}

// three.js scene
const stage = $("stage");
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
stage.appendChild(renderer.domElement);
const scene = new THREE.Scene();
scene.background = new THREE.Color(0xdfe3e8);
const camera = new THREE.PerspectiveCamera(30, 1, 0.01, 50);
const controls = new OrbitControls(camera, renderer.domElement);
scene.add(new THREE.HemisphereLight(0xffffff, 0x8899aa, 1.6));
const key = new THREE.DirectionalLight(0xffffff, 1.6);
key.position.set(1.5, 2.5, 3);
scene.add(key);
const geometry = new THREE.BufferGeometry();
const mesh = new THREE.Mesh(geometry, new THREE.MeshStandardMaterial({ color: 0xc9b4a4, roughness: 0.7 }));
scene.add(mesh);
scene.add(new THREE.GridHelper(4, 20, 0x99a3ad, 0xc2c9d0));

function view(side) {
  const h = 0.9;
  camera.position.set(side ? 3.6 : 0, h + 0.1, side ? 0 : 3.6);
  controls.target.set(0, h, 0);
  controls.update();
}
function resize() {
  const { clientWidth: w, clientHeight: h } = stage;
  renderer.setSize(w, h, false);
  camera.aspect = w / Math.max(h, 1);
  camera.updateProjectionMatrix();
}
new ResizeObserver(resize).observe(stage);
renderer.setAnimationLoop(() => { controls.update(); renderer.render(scene, camera); });

async function loadVertices() {
  const buf = await (await api("/api/vertices")).arrayBuffer();
  geometry.setAttribute("position", new THREE.BufferAttribute(new Float32Array(buf), 3));
  geometry.computeVertexNormals();
  geometry.computeBoundingSphere();
}

// controls
const body = {};
const faceCtl = {};
const mm = (m) => (m * 1000).toFixed(1);
const head = [];
let neck = null;
const cm = (m) => (m * 100).toFixed(1);

function row(parent, label, min, max, step) {
  const wrap = document.createElement("div");
  wrap.className = "row";
  const id = `c${parent.children.length}-${parent.id}`;
  wrap.innerHTML = `<label for="${id}"></label><input id="${id}" type="range"><input type="number" aria-label="">`;
  wrap.querySelector("label").textContent = label;
  const [range, number] = wrap.querySelectorAll("input");
  number.setAttribute("aria-label", label);
  for (const el of [range, number]) Object.assign(el, { min, max, step });
  range.addEventListener("input", () => { number.value = range.value; });
  parent.appendChild(wrap);
  return { range, number, set(v) { range.value = v; number.value = v; } };
}

function render(state) {
  for (const [name, c] of Object.entries(body)) c.set(cm(state.measurements[name]));
  for (const [name, c] of Object.entries(faceCtl)) c.set(mm(state.measurements[name]));
  state.state.head.forEach((v, i) => head[i].set(v.toFixed(2)));
  neck.set(state.state.neck.toFixed(2));
  const d = state.distance;
  const headAtLimit = d.maxAbsHead >= 2.999;
  const warn = d.maxAbsIdentity > 3 || headAtLimit || d.scalesAtLimit.length > 0 || !state.valid;
  $("distance").className = warn ? "hint warn" : "hint";
  $("distance").textContent =
    `平均からの距離（体型成分のノルム）: ${d.identityNorm.toFixed(2)}、最大成分 ${d.maxAbsIdentity.toFixed(2)}` +
    `、頭部成分の最大 ${d.maxAbsHead.toFixed(2)}` +
    (d.scalesAtLimit.length ? `、上下限に達したスケール: ${d.scalesAtLimit.join(", ")}` : "") +
    (headAtLimit ? "、頭部成分が ±3 に達した（目標どおりにならないことがある）" : "") +
    (state.valid ? "" : "、計測の目印の順序が崩れている（値は参考外）") +
    (warn ? "。学習に使った範囲の外に出ていて、形の信頼性は低い。" : "");
}

let queue = Promise.resolve();
function update(promise, message) {
  // edits run one after another; none is dropped while another is computing
  queue = queue.then(() => run(promise, message));
  return queue;
}

async function run(promise, message) {
  document.body.setAttribute("aria-busy", "true");
  statusEl.textContent = "計算中…";
  try {
    const state = await (await promise()).json();
    await loadVertices();
    render(state);
    const s = state.solve;
    statusEl.textContent = s ? `${message}（${s.steps} 回で解いた、目標との差 最大 ${s.maxErrMm.toFixed(1)} mm）` : message;
  } catch (e) {
    statusEl.textContent = `できなかった: ${e.message}`;
    try { render(await (await api("/api/status")).json()); } catch { /* keep UI */ }
  } finally {
    document.body.removeAttribute("aria-busy");
  }
}

function download(blob, name) {
  const url = URL.createObjectURL(blob);
  const a = Object.assign(document.createElement("a"), { href: url, download: name });
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

async function main() {
  const meta = await (await api("/api/meta")).json();
  geometry.setIndex(new THREE.BufferAttribute(new Uint32Array(await (await api("/api/topology")).arrayBuffer()), 1));
  for (const c of meta.controls) {
    const r = row($("body-controls"), `${c.label} [cm]`, cm(c.range[0] - 0.05), cm(c.range[1] + 0.05), 0.1);
    body[c.name] = r;
    const commit = (el) => update(() => api("/api/solve", { targets: { [c.name]: Number(el.value) / 100 } }), `${c.label}を変更`);
    r.range.addEventListener("change", () => commit(r.range));
    r.number.addEventListener("change", () => commit(r.number));
  }
  for (const c of meta.faceControls) {
    const r = row($("face-controls"), `${c.label} [mm]`, mm(c.range[0] - 0.003), mm(c.range[1] + 0.003), 0.1);
    faceCtl[c.name] = r;
    const commit = (el) => update(() => api("/api/solve-face", { targets: { [c.name]: Number(el.value) / 1000 }, hold: $("face-hold").checked }), `${c.label}を変更`);
    r.range.addEventListener("change", () => commit(r.range));
    r.number.addEventListener("change", () => commit(r.number));
  }
  neck = row($("neck-control"), "首の長さ（上流スケール、上下限内）", -meta.neckLimit, meta.neckLimit, 0.01);
  for (const el of [neck.range, neck.number]) {
    el.addEventListener("change", () => update(() => api("/api/state", { neck: Number(el.value) }), "首の長さを変更"));
  }
  for (let i = 0; i < meta.headDims; i++) {
    const r = row($("head-controls"), `頭部成分 ${i + 1}`, -meta.headLimit, meta.headLimit, 0.05);
    head.push(r);
    for (const el of [r.range, r.number]) {
      el.addEventListener("change", () => update(() => api("/api/state", { head: head.map((h, j) => (j === i ? Number(el.value) : Number(h.number.value))) }), `頭部成分 ${i + 1} を変更`));
    }
  }
  $("head-reset").addEventListener("click", () => update(() => api("/api/state", { head: head.map(() => 0) }), "顔・頭部を平均に戻した"));
  $("reset").addEventListener("click", () => update(() => api("/api/reset", {}), "平均形状に戻した"));
  $("front").addEventListener("click", () => view(false));
  $("side").addEventListener("click", () => view(true));
  $("profile-save").addEventListener("click", async () => {
    download(await (await api("/api/profile")).blob(), "mhr-profile.json");
    statusEl.textContent = "プロファイルをこの端末に保存した（外部送信なし）";
  });
  $("profile-file").addEventListener("change", async (event) => {
    const file = event.target.files[0];
    event.target.value = "";
    if (!file) return;
    if (file.size > 1 << 20) { statusEl.textContent = "プロファイルが大きすぎる"; return; }
    let data;
    try { data = JSON.parse(await file.text()); } catch { statusEl.textContent = "JSON として読めない"; return; }
    update(() => api("/api/profile", data), "プロファイルを読み込んだ");
  });
  for (const lod of [1, 0]) {
    const button = $(`export-lod${lod}`);
    if (lod === 0) button.hidden = !meta.lod0;
    button.addEventListener("click", async () => {
      statusEl.textContent = lod === 0 ? "LOD0 を書き出し中（初回は読み込みに時間がかかる）…" : "書き出し中…";
      try {
        download(await (await api(`/api/export.glb?lod=${lod}`)).blob(), `mhr-lod${lod}.glb`);
        statusEl.textContent = `GLB（LOD${lod}）をこの端末に保存した`;
      } catch (e) { statusEl.textContent = `書き出せなかった: ${e.message}`; }
    });
  }
  resize();
  view(false);
  await update(() => api("/api/status"), `準備完了（MHR v1.2.2 LOD1、${meta.vertices} 頂点）`);
}

main().catch((e) => { statusEl.textContent = `初期化できなかった: ${e.message}`; });
