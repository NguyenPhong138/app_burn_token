/* Chess Dungeon — game.js (Expedition V3.2)
 * Ảnh quân cờ đọc từ thư mục pieces-png/ (hoặc window.ART_EMBED khi chạy all_in_one.html).
 * Luật tổng quan: xem README.md.
 */
'use strict';

/* ============================ Hằng số & dữ liệu ============================ */

const FILES = 'abcdefgh';
const LABEL = { p: 'Tốt', r: 'Xe', b: 'Tượng', n: 'Mã', q: 'Hậu', k: 'Vua' };
const STD_COUNT = { p: 8, n: 2, b: 2, r: 2, q: 1, k: 1 };      // số quân ban đầu mỗi bên
const KNIGHT_FLEX = [[1, 1], [1, 2], [2, 1], [1, 3], [3, 1], [2, 3], [3, 2]];

// id form -> [loại quân gốc, tên hiển thị, mô tả]
const FORMS = {
  warrior:    ['p', 'Chiến binh', 'Tốt đủ 5 bước: chuyển sang Mã, Tượng hoặc Xe'],
  secondking: ['p', 'Vua thứ hai', 'Tốt tới hàng cuối: thu phục một quân địch'],
  cannon:     ['r', 'Pháo', 'Bắt sau đúng một quân chắn, theo hàng/cột/chéo'],
  fortress:   ['r', 'Pháo Đài', 'Bất tử và không thể bắt quân'],
  priest:     ['b', 'Mục sư', 'Mỗi 3 lượt di chuyển hồi sinh 1 quân (tối đa 2)'],
  gargoyle:   ['b', 'Gargoyle', 'Đi chéo đúng hai ô, không nhảy qua; sau khi đi quét địch lân cận'],
  flex:       ['n', 'Kỵ sĩ biến ảo', 'Các kiểu nhảy: (1,1), (1,2), (1,3), (2,3) và đối xứng'],
  charger:    ['n', 'Kỵ sĩ xung kích', 'Đi thẳng tối đa 4 ô, xuyên đồng minh và bắt địch dọc đường'],
  emperor:    ['q', 'Hoàng đế', 'Hợp nhất vào Vua: đi ngang/dọc/chéo xa, nhảy chữ L như Mã (mỗi bên tối đa 1)'],
  summoner:   ['q', 'Nữ hoàng triệu hồi', 'Cứ bắt 2 quân sẽ triệu hồi một Tốt cơ bản'],
};
const FORM_MAX = { secondking: 1, emperor: 1 };   // mặc định mỗi form tối đa 2 lần
const maxOf = f => FORM_MAX[f] ?? 2;

// Ảnh: tên file trong pieces-png/ cho từng form (Gargoyle chưa có ảnh riêng)
const ART_DIR = 'pieces-png/';
const ART_BASE = { p: 'pawn', r: 'rook', b: 'bishop', n: 'knight', q: 'queen', k: 'king' };
const ART_FORM = {
  warrior: 'warrior-pawn', secondking: '2ndking', cannon: 'cannon', fortress: 'fortress',
  priest: 'priest', flex: 'flex', charger: 'charger', emperor: 'emperor', summoner: 'summoner',
};

/* ============================ Tiện ích ============================ */

const $ = id => document.getElementById(id);
const within = (x, y) => x >= 0 && x < 8 && y >= 0 && y < 8;
const other = c => (c === 'w' ? 'b' : 'w');
const sideName = c => (c === 'w' ? 'Trắng' : 'Đen');
const sqName = (x, y) => FILES[x] + (8 - y);
const isL = (a, b) => (a === 1 && b === 2) || (a === 2 && b === 1);
const emptyGrid = () => Array.from({ length: 8 }, () => Array(8).fill(null));
const shuffle = arr => {
  for (let i = arr.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [arr[i], arr[j]] = [arr[j], arr[i]];
  }
  return arr;
};
function parseSq(s) {
  if (typeof s !== 'string' || !/^[a-h][1-8]$/.test(s)) return null;
  return [FILES.indexOf(s[0]), 8 - Number(s[1])];
}

// Bố cục chuẩn của cờ vua
const STD_ROW = ['r', 'n', 'b', 'q', 'k', 'b', 'n', 'r'];
const STANDARD = {
  name: 'Bố cục chuẩn',
  builtin: true,
  pieces: STD_ROW.flatMap((t, x) => [
    { sq: sqName(x, 0), c: 'b', t },
    { sq: sqName(x, 1), c: 'b', t: 'p' },
    { sq: sqName(x, 6), c: 'w', t: 'p' },
    { sq: sqName(x, 7), c: 'w', t },
  ]),
};

let uid = 0;
function unit(c, t, form = null) {
  return {
    id: 'u' + (++uid) + Math.random().toString(36).slice(2, 7),
    c, t, form,
    moved: false, base: false,
    steps: 0, kills: 0, resurrect: 0,
    warriorReady: false, warriorType: null,
    secondkingReady: false, linkId: null,
  };
}

/* ============================ Trạng thái ============================ */

let phase = 'hub';            // hub | editor | battle | result | finished
let board = emptyGrid();      // bàn cờ trận hiện tại
let deck = [];                // form đang sở hữu (id)
let victories = 0, gameEnded = false;
let turn = 'w', sel = null, inspected = null, ply = 0, quietPlies = 0;   // quietPlies: nửa nước liên tiếp không ăn quân, không đi Tốt
let log = [], undo = [], dead = { w: [], b: [] };
let battleType = '', winner = null, convert = null, pendingWarrior = null;
let prizeCount = 0, picks = 0, pool = [];
let presets = [];             // bố cục do người chơi tạo: {name, pieces}
let activeName = STANDARD.name;
let editor = null;            // {grid, tool, name}

const PRESET_KEY = 'chess-dungeon.presets.v1';

function msg(t) { log.unshift(t); log = log.slice(0, 40); }

function openModal(title, html, buttons = []) {
  $('modalTitle').textContent = title;
  $('modalBody').innerHTML = html;
  $('modalButtons').innerHTML = '';
  for (const it of buttons) {
    const b = document.createElement('button');
    b.className = 'btn ' + (it.gold ? 'gold' : '');
    b.textContent = it.label;
    b.onclick = it.action;
    $('modalButtons').append(b);
  }
  $('modal').classList.add('show');
}
function closeModal() { $('modal').classList.remove('show'); }

function download(filename, obj) {
  const blob = new Blob([JSON.stringify(obj, null, 2)], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url; a.download = filename;
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/* ============================ Ảnh ============================ */

function artFile(p) {
  const side = p.c === 'w' ? 'white' : 'black';
  if (p.t === 'k' && p.form === 'emperor') return `${side}-nrking.png`;           // Vua đã hợp nhất Hoàng đế
  if (p.form === 'warrior') return p.warriorType ? `${side}-${ART_BASE[p.warriorType]}.png` : `warrior-pawn-${side}.png`;
  if (p.form === 'gargoyle') return `${side}-bishop.png`;                            // chưa có ảnh riêng
  if (p.form && ART_FORM[p.form]) return `${ART_FORM[p.form]}-${side}.png`;
  return `${side}-${ART_BASE[p.t]}.png`;
}
const artUrl = file => (window.ART_EMBED && window.ART_EMBED[file]) || ART_DIR + file;

/* ============================ Truy cập bàn cờ ============================ */

function get(x, y) { return within(x, y) ? board[y][x] : null; }

function find(grid, c, t) {
  for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) {
    const p = grid[y][x];
    if (p && p.c === c && p.t === t) return [x, y];
  }
  return null;
}
function piecesOf(c) {
  const out = [];
  for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) {
    const p = board[y][x];
    if (p && p.c === c) out.push({ p, x, y });
  }
  return out;
}
function posOf(id) {
  for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) if (board[y][x]?.id === id) return [x, y];
  return null;
}
// Chạy fn với một bàn cờ khác (dùng để mô phỏng nước đi)
function withBoard(grid, fn) {
  const saved = board;
  board = grid;
  try { return fn(); } finally { board = saved; }
}
function ray(x, y, tx, ty) {
  const dx = Math.sign(tx - x), dy = Math.sign(ty - y), n = Math.max(Math.abs(tx - x), Math.abs(ty - y));
  for (let z = 1; z < n; z++) if (get(x + z * dx, y + z * dy)) return false;
  return true;
}
function between(x, y, tx, ty) {
  const dx = Math.sign(tx - x), dy = Math.sign(ty - y), n = Math.max(Math.abs(tx - x), Math.abs(ty - y));
  let ct = 0;
  for (let z = 1; z < n; z++) if (get(x + z * dx, y + z * dy)) ct++;
  return ct;
}

/* ============================ Tấn công & nước đi ============================ */

// Quân p ở (a,b) có đang "tấn công" ô (x,y) không
function attacks(p, a, b, x, y) {
  const dx = x - a, dy = y - b, ax = Math.abs(dx), ay = Math.abs(dy);
  if (!ax && !ay) return false;
  if (p.form === 'fortress') return false;
  if (p.form === 'gargoyle') return ax <= 1 && ay <= 1;
  if (p.form === 'charger') return (dx === 0 || dy === 0) && ax + ay <= 4;
  if (p.form === 'cannon') return (dx === 0 || dy === 0 || ax === ay) && between(a, b, x, y) === 1;
  if (p.form === 'emperor') return ((dx === 0 || dy === 0 || ax === ay) && ray(a, b, x, y)) || isL(ax, ay);
  if (p.form === 'flex') return KNIGHT_FLEX.some(([u, v]) => u === ax && v === ay);
  if (p.form === 'secondking' || p.t === 'k') return ax <= 1 && ay <= 1;
  const type = p.form === 'warrior' ? p.warriorType : p.t;
  switch (type) {
    case 'p': return ax === 1 && dy === (p.c === 'w' ? -1 : 1);
    case 'n': return isL(ax, ay);
    case 'r': return (dx === 0 || dy === 0) && ray(a, b, x, y);
    case 'b': return ax === ay && ray(a, b, x, y);
    case 'q': return (dx === 0 || dy === 0 || ax === ay) && ray(a, b, x, y);
    case 'k': return ax <= 1 && ay <= 1;
    default: return false;
  }
}

function attacked(x, y, by) {
  for (let a = 0; a < 8; a++) for (let b = 0; b < 8; b++) {
    const p = get(a, b);
    if (p && p.c === by && attacks(p, a, b, x, y)) return true;
  }
  return false;
}

function castle(p, x, y, tx, ty) {
  if (p.t !== 'k' || p.form || p.moved || ty !== y || Math.abs(tx - x) !== 2 || x !== 4 || y !== (p.c === 'w' ? 7 : 0)) return false;
  const step = tx > x ? 1 : -1, edge = tx > x ? 7 : 0, rook = get(edge, y);
  if (!rook || rook.t !== 'r' || rook.c !== p.c || rook.moved) return false;
  for (let xx = x + step; xx !== edge; xx += step) if (get(xx, y)) return false;
  for (let xx = x; xx !== tx + step; xx += step) if (attacked(xx, y, other(p.c))) return false;
  return true;
}

// Luật đi cơ bản của quân (chưa xét việc Vua có bị chiếu sau nước đi hay không)
function canMove(p, x, y, tx, ty) {
  if (!p || !within(tx, ty) || (x === tx && y === ty)) return false;
  const d = tx - x, e = ty - y, a = Math.abs(d), b = Math.abs(e), t = get(tx, ty);
  if (t && t.c === p.c) return false;
  if (t?.form === 'fortress') return false;
  if (p.t === 'k' && !p.form && castle(p, x, y, tx, ty)) return true;
  if (p.form === 'fortress') return !t && (d === 0 || e === 0) && ray(x, y, tx, ty);
  if (p.form === 'cannon') {
    if (!(d === 0 || e === 0 || a === b)) return false;
    const ct = between(x, y, tx, ty);
    return t ? ct === 1 : ct === 0;
  }
  if (p.form === 'gargoyle') return a === 2 && b === 2 && !get(x + Math.sign(d), y + Math.sign(e));
  if (p.form === 'charger') return (d === 0 || e === 0) && a + b <= 4;
  if (p.form === 'flex') return KNIGHT_FLEX.some(([u, v]) => u === a && v === b);
  if (p.form === 'emperor') return ((d === 0 || e === 0 || a === b) && ray(x, y, tx, ty)) || isL(a, b);
  if (p.form === 'secondking' || p.t === 'k') return a <= 1 && b <= 1;
  const type = p.form === 'warrior' ? p.warriorType : p.t;
  switch (type) {
    case 'p': {
      const f = p.c === 'w' ? -1 : 1;
      if (d === 0 && !t) {
        if (e === f) return true;
        if (!p.base && !p.moved && y === (p.c === 'w' ? 6 : 1) && e === 2 * f && !get(x, y + f)) return true;
        return false;
      }
      return a === 1 && e === f && !!t;
    }
    case 'n': return isL(a, b);
    case 'r': return (d === 0 || e === 0) && ray(x, y, tx, ty);
    case 'b': return a === b && ray(x, y, tx, ty);
    case 'q': return (d === 0 || e === 0 || a === b) && ray(x, y, tx, ty);
    default: return false;
  }
}

// Nước đi hợp lệ: đi được và không để Vua của mình bị chiếu
function isMoveLegal(x, y, tx, ty) {
  const p = get(x, y);
  if (!p || !canMove(p, x, y, tx, ty)) return false;
  const grid = board.map(row => row.slice());
  grid[ty][tx] = p;
  grid[y][x] = null;
  if (p.t === 'k' && !p.form && Math.abs(tx - x) === 2) {   // nhập thành: đưa Xe đi theo
    const sx = tx > x ? 7 : 0, rx = tx > x ? tx - 1 : tx + 1;
    grid[y][rx] = grid[y][sx];
    grid[y][sx] = null;
  }
  return !kingInCheck(grid, p.c);
}

function kingInCheck(grid, c) {
  const k = find(grid, c, 'k');
  return !!k && withBoard(grid, () => attacked(k[0], k[1], other(c)));
}
const inCheck = c => kingInCheck(board, c);

function legalMoves(x, y) {
  const out = [];
  if (!get(x, y)) return out;
  for (let j = 0; j < 8; j++) for (let i = 0; i < 8; i++) if (isMoveLegal(x, y, i, j)) out.push([i, j]);
  return out;
}
const hasLegal = c => piecesOf(c).some(({ x, y }) => legalMoves(x, y).length > 0);

/* ============================ Form ============================ */

function applyForm(p, f) {
  if (f === 'warrior') { p.warriorReady = true; p.warriorType = null; }
  else if (f === 'secondking') p.secondkingReady = true;
  else p.form = f;
}

// Form đang gắn trên quân (kể cả dạng đang chờ kích hoạt của Tốt)
function placedFormOf(p) {
  return p.form || (p.warriorReady ? 'warrior' : p.secondkingReady ? 'secondking' : null);
}
function clearForm(p) {
  p.form = null; p.warriorReady = false; p.warriorType = null; p.secondkingReady = false;
}

// Đếm form đang có của một bên (để kiểm giới hạn)
function formsOf(c) {
  const out = [];
  for (const { p } of piecesOf(c)) {
    if (p.warriorReady || p.form === 'warrior') out.push('warrior');
    else if (p.secondkingReady || p.form === 'secondking') out.push('secondking');
    else if (p.form) out.push(p.form);
  }
  return out;
}

// Hợp nhất Hậu Hoàng đế vào Vua cùng bên (mỗi bên tối đa 1)
function mergeEmperors() {
  for (const c of ['w', 'b']) {
    const queen = piecesOf(c).find(({ p }) => p.t === 'q' && p.form === 'emperor');
    const king = piecesOf(c).find(({ p }) => p.t === 'k');
    if (!queen || !king) continue;
    board[queen.y][queen.x] = null;
    king.p.form = 'emperor';
    msg(`${sideName(c)}: Hậu và Vua hợp nhất thành Hoàng đế tại ${sqName(king.x, king.y)}.`);
  }
}

/* ============================ Bố cục & kiểm tra luật ============================ */

// Từ danh sách {sq,c,t} tạo bàn cờ; báo lỗi nếu dữ liệu sai
function buildGrid(list) {
  const grid = emptyGrid(), errors = [];
  if (!Array.isArray(list)) return { grid, errors: ['Danh sách quân không hợp lệ.'] };
  for (const it of list) {
    const pos = parseSq(it?.sq);
    if (!pos || !['w', 'b'].includes(it.c) || !Object.prototype.hasOwnProperty.call(STD_COUNT, it.t)) {
      errors.push('Dữ liệu quân không hợp lệ: ' + JSON.stringify(it));
      continue;
    }
    const [x, y] = pos;
    if (grid[y][x]) { errors.push('Hai quân cùng ô ' + it.sq + '.'); continue; }
    const form = it.form ?? null;
    if (form !== null && (!FORMS[form] || FORMS[form][0] !== it.t)) {
      errors.push(`Form ${form} không gắn được lên ${LABEL[it.t]} tại ${it.sq}.`);
      continue;
    }
    grid[y][x] = unit(it.c, it.t, form);
  }
  return { grid, errors };
}

function gridToPieces(grid) {
  const out = [];
  for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) {
    const p = grid[y][x];
    if (p) out.push(p.form ? { sq: sqName(x, y), c: p.c, t: p.t, form: p.form } : { sq: sqName(x, y), c: p.c, t: p.t });
  }
  return out;
}

// Luật cờ vua cho một thế cờ bắt đầu. Trả về danh sách lỗi (rỗng = hợp lệ).
function validateGrid(grid) {
  const errors = [];
  for (const c of ['w', 'b']) {
    const mine = grid.flat().filter(p => p && p.c === c);
    const count = t => mine.filter(p => p.t === t).length;
    const name = sideName(c);
    if (count('k') !== 1) errors.push(`${name} phải có đúng 1 Vua (hiện ${count('k')}).`);
    const pawns = count('p');
    if (pawns > 8) errors.push(`${name} có ${pawns} Tốt (tối đa 8).`);
    // Quân vượt số chuẩn chỉ có thể đến từ Tốt phong cấp: Tốt + quân vượt phải ≤ 8
    const extra = ['q', 'r', 'b', 'n'].reduce((s, t) => s + Math.max(0, count(t) - STD_COUNT[t]), 0);
    if (pawns + extra > 8) {
      errors.push(`${name}: có ${extra} quân vượt số chuẩn, nhưng chỉ có thể do Tốt phong cấp (Tốt + quân vượt tối đa 8).`);
    }
    const formCount = {};
    for (const p of mine) if (p.form) formCount[p.form] = (formCount[p.form] || 0) + 1;
    for (const [f, n] of Object.entries(formCount)) {
      if (n > maxOf(f)) errors.push(`${name}: ${FORMS[f][1]} xuất hiện ${n} lần (tối đa ${maxOf(f)}).`);
    }
  }
  grid.forEach((row, y) => row.forEach((p, x) => {
    if (p && p.t === 'p' && (y === 0 || y === 7)) errors.push(`Tốt ${sideName(p.c)} ở ${sqName(x, y)} nằm trên hàng cuối.`);
  }));
  const wk = find(grid, 'w', 'k'), bk = find(grid, 'b', 'k');
  if (wk && bk && Math.max(Math.abs(wk[0] - bk[0]), Math.abs(wk[1] - bk[1])) <= 1) errors.push('Hai Vua đứng kề nhau.');
  if (wk && bk && withBoard(grid, () => attacked(bk[0], bk[1], 'w'))) {
    errors.push('Đen đang bị chiếu nhưng Trắng đi trước, nên thế cờ này không hợp lệ.');
  }
  return errors;
}

function validatePieces(list) {
  const { grid, errors } = buildGrid(list);
  return errors.length ? errors : validateGrid(grid);
}

/* ============================ Preset ============================ */

const allPresets = () => [STANDARD, ...presets];
const activePreset = () => allPresets().find(p => p.name === activeName) || STANDARD;

function loadPresets() {
  try {
    const arr = JSON.parse(localStorage.getItem(PRESET_KEY) || '[]');
    presets = (Array.isArray(arr) ? arr : [])
      .filter(p => p && typeof p.name === 'string' && p.name.trim() && p.name !== STANDARD.name
        && Array.isArray(p.pieces) && validatePieces(p.pieces).length === 0)
      .map(p => ({ name: p.name.trim().slice(0, 40), pieces: gridToPieces(buildGrid(p.pieces).grid) }));
  } catch (e) {
    presets = [];
  }
}
function savePresets() {
  try { localStorage.setItem(PRESET_KEY, JSON.stringify(presets)); }
  catch (e) { msg('Không lưu được preset vào trình duyệt (có thể bị chặn lưu trữ).'); }
}
// Dạng chuẩn để so sánh hai bố cục (không phụ thuộc thứ tự quân trong danh sách)
const canon = pieces => JSON.stringify(gridToPieces(buildGrid(pieces).grid));

// Thêm bố cục nhập vào: nếu trùng bố cục có sẵn thì chọn lại cái đó, không tạo bản sao
function addOrSelectPreset(name, pieces) {
  if (canon(pieces) === canon(STANDARD.pieces)) { activeName = STANDARD.name; return; }
  const same = presets.find(p => canon(p.pieces) === canon(pieces));
  if (same) { activeName = same.name; return; }
  const n = uniqueName(name);
  presets.push({ name: n, pieces: gridToPieces(buildGrid(pieces).grid) });
  activeName = n;
}

function uniqueName(base) {
  let name = base, i = 2;
  while (name === STANDARD.name || presets.some(p => p.name === name)) name = `${base} (${i++})`;
  return name;
}

/* ============================ Trận đấu ============================ */

function reset() {
  deck = []; victories = 0; gameEnded = false; phase = 'hub';
  board = emptyGrid(); log = []; undo = []; sel = null; inspected = null;
  pendingWarrior = null; convert = null; winner = null;
  msg('Dungeon bắt đầu. Chọn Boss hoặc Core.');
  render();
}

function begin(mode) {
  if (phase !== 'hub' || gameEnded) return;
  const preset = activePreset();
  const { grid, errors } = buildGrid(preset.pieces);
  const problems = errors.length ? errors : validateGrid(grid);
  if (problems.length) { msg('Không thể bắt đầu: ' + problems[0]); render(); return; }

  battleType = mode; winner = null; convert = null; ply = 0; quietPlies = 0; sel = null; inspected = null;
  pendingWarrior = null; dead = { w: [], b: [] }; undo = []; board = grid;

  // Form đặt sẵn trong bố cục -> trạng thái trận (Tốt chờ hàng cuối, Chiến binh chờ 5 bước)
  for (const { p } of piecesOf('w').concat(piecesOf('b'))) {
    if (p.form === 'warrior') { p.form = null; p.warriorReady = true; }
    else if (p.form === 'secondking') { p.form = null; p.secondkingReady = true; }
  }

  // Form đặt sẵn trên quân Trắng: chỉ giữ nếu bạn đã sở hữu; còn lại gắn ngẫu nhiên
  const owned = [...deck];
  for (const { p } of piecesOf('w')) {
    const f = placedFormOf(p);
    if (!f) continue;
    const i = owned.indexOf(f);
    if (i >= 0) owned.splice(i, 1);
    else { clearForm(p); msg(`Bạn chưa sở hữu ${FORMS[f][1]}: bỏ khỏi bố cục.`); }
  }
  for (const f of owned) {
    const cand = shuffle(piecesOf('w').map(o => o.p)
      .filter(p => p.t === FORMS[f][0] && !placedFormOf(p)));
    if (!cand.length) { msg(`Không có quân ${LABEL[FORMS[f][0]]} để gắn ${FORMS[f][1]}.`); continue; }
    applyForm(cand[0], f);
  }

  // Quân Đen: giữ form đặt sẵn, thêm ngẫu nhiên cho đủ số lượng
  const want = Math.min(16, deck.length + (mode === 'core' ? 2 : 0));
  let given = formsOf('b').length;
  const enemies = shuffle(piecesOf('b').map(o => o.p).filter(p => p.t !== 'k' && !placedFormOf(p)));
  for (const p of enemies) {
    if (given >= want) break;
    const have = formsOf('b');
    const opts = Object.keys(FORMS).filter(f => FORMS[f][0] === p.t && have.filter(x => x === f).length < maxOf(f));
    if (!opts.length) continue;
    applyForm(p, opts[Math.floor(Math.random() * opts.length)]);
    given++;
  }

  mergeEmperors();
  turn = 'w'; phase = 'battle';
  msg(`Bắt đầu ${mode === 'boss' ? 'Boss' : 'Core'} (bố cục: ${preset.name}). Đối thủ có ${given} quân đã biến hình.`);
  startTurn();
}

function snapshot() { return JSON.stringify({ board, turn, dead, ply, log, quietPlies }); }
function restore(json) {
  const s = JSON.parse(json);
  board = s.board; turn = s.turn; dead = s.dead; ply = s.ply; log = s.log; quietPlies = s.quietPlies;
  winner = null; convert = null; pendingWarrior = null; sel = null;
}

function undoMove() {
  if (phase !== 'battle' || turn !== 'w' || pendingWarrior || convert || !undo.length) return;
  restore(undo.pop());                                  // hoàn tác nước của máy
  if (turn === 'b' && undo.length) restore(undo.pop()); // rồi nước của mình
  msg('Đã hoàn tác nước đi.');
  render();
}

function eliminate(p) {
  dead[p.c].push({ ...p });
  if (p.form === 'secondking' && p.linkId) {          // Vua thứ hai chết: quân liên kết cũng chết
    for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) {
      const a = board[y][x];
      if (a && a.id === p.linkId) {
        dead[a.c].push({ ...a });
        board[y][x] = null;
        msg('Vua thứ hai bị bắt: quân liên kết cũng chết.');
        return;
      }
    }
  }
  if (p.t === 'k' || p.form === 'emperor') winner = other(p.c);
}

function makeMove(x, y, tx, ty) {
  if (!isMoveLegal(x, y, tx, ty)) return;
  const p = get(x, y);
  undo.push(snapshot());
  let taken = 0;

  const target = get(tx, ty);
  if (target) { eliminate(target); taken++; }

  if (p.t === 'k' && !p.form && Math.abs(tx - x) === 2) {
    const sx = tx > x ? 7 : 0, rook = get(sx, y);
    board[y][sx] = null;
    board[y][tx > x ? tx - 1 : tx + 1] = rook;
    rook.moved = true;
    msg('Nhập thành ' + sideName(p.c));
  }

  board[y][x] = null;
  board[ty][tx] = p;
  p.moved = true; p.steps++;

  if (p.form === 'charger') {                            // xuyên đồng minh, bắt địch trên đường
    const sx = Math.sign(tx - x), sy = Math.sign(ty - y), n = Math.max(Math.abs(tx - x), Math.abs(ty - y));
    for (let i = 1; i < n; i++) {
      const xx = x + i * sx, yy = y + i * sy, a = get(xx, yy);
      if (a && a.c !== p.c && a.form !== 'fortress') { eliminate(a); board[yy][xx] = null; taken++; }
    }
  }
  if (p.form === 'gargoyle') {                           // nổ: bắt địch trong 8 ô quanh
    for (let yy = Math.max(0, ty - 1); yy <= Math.min(7, ty + 1); yy++)
      for (let xx = Math.max(0, tx - 1); xx <= Math.min(7, tx + 1); xx++) {
        if (xx === tx && yy === ty) continue;
        const a = get(xx, yy);
        if (a && a.c !== p.c && a.form !== 'fortress') { eliminate(a); board[yy][xx] = null; taken++; }
      }
  }
  p.kills += taken;
  quietPlies = (taken || p.t === 'p') ? 0 : quietPlies + 1;

  const name = p.form ? FORMS[p.form][1] : LABEL[p.t];
  msg(`${sideName(p.c)} ${name} ${sqName(x, y)} → ${sqName(tx, ty)}${taken ? ' · bắt ' + taken + ' quân' : ''}`);
  sel = null; ply++;

  if (p.form === 'priest' && p.steps % 3 === 0 && p.resurrect < 2 && dead[p.c].length) {
    const spot = freeNear(tx, ty);
    if (spot) {
      const revived = { ...dead[p.c].pop(), moved: true };
      board[spot[1]][spot[0]] = revived;
      p.resurrect++;
      msg('Mục sư hồi sinh ' + LABEL[revived.t]);
    }
  }
  if (p.form === 'summoner' && p.kills >= 2) {
    const spot = freeNear(tx, ty);
    if (spot) {
      const sp = unit(p.c, 'p');
      sp.base = true; sp.moved = true;
      board[spot[1]][spot[0]] = sp;
      p.kills -= 2;
      msg('Hậu triệu hồi Tốt cơ bản');
    }
  }

  if (winner) { finishBattle(winner); return; }

  if (p.warriorReady && p.steps >= 5) {                 // Tốt đủ 5 bước: chọn hình thái
    p.warriorReady = false; p.form = 'warrior';
    if (p.c === 'w') {
      pendingWarrior = p.id;
      openModal('Tốt tiến hóa thành Chiến binh', '<p>Tốt đã hoàn thành 5 lần di chuyển. Chọn một dạng biến hình:</p>', [
        { label: 'Mã', action: () => selectWarrior('n') },
        { label: 'Tượng', action: () => selectWarrior('b') },
        { label: 'Xe', action: () => selectWarrior('r') },
      ]);
    } else {
      p.warriorType = ['n', 'b', 'r'][Math.floor(Math.random() * 3)];
    }
  }

  // Tốt phong cấp (luật cờ vua): Vua thứ hai nếu có form, còn lại thành Hậu
  if (p.t === 'p' && !p.base && !p.form && (ty === 0 || ty === 7)) {
    if (p.secondkingReady) {
      p.secondkingReady = false; p.form = 'secondking';
      convert = { x: tx, y: ty, c: p.c };
      msg('Tốt lên hàng cuối: chọn quân địch để thu phục.');
    } else {
      const q = unit(p.c, 'q');
      q.moved = true;
      board[ty][tx] = q;
      msg('Tốt phong thành Hậu.');
    }
  }

  turn = other(turn);
  afterAction();
}

function freeNear(tx, ty) {
  const free = [];
  for (let yy = ty - 1; yy <= ty + 1; yy++) for (let xx = tx - 1; xx <= tx + 1; xx++) {
    if (within(xx, yy) && !get(xx, yy)) free.push([xx, yy]);
  }
  return free.length ? free[Math.floor(Math.random() * free.length)] : null;
}

function selectWarrior(type) {
  if (!pendingWarrior) return;
  const pos = posOf(pendingWarrior);
  if (pos) board[pos[1]][pos[0]].warriorType = type;
  pendingWarrior = null;
  closeModal();
  msg('Chiến binh chọn hình thái ' + LABEL[type]);
  afterAction();
}

// Sau mỗi nước: xử lý tương tác đang chờ, rồi đến lượt bên kế tiếp
function afterAction() {
  if (phase !== 'battle') { render(); return; }
  if (winner) { finishBattle(winner); return; }
  if (pendingWarrior) { render(); return; }
  if (convert) {
    render();
    if (convert.c === 'b') setTimeout(botConvert, 450);
    return;
  }
  startTurn();
}

function startTurn() {
  if (phase !== 'battle' || winner) { render(); return; }
  if (quietPlies >= 100) { endDungeon('Hòa (50 nước không ăn quân, không đi Tốt)'); return; }
  if (!hasLegal(turn)) { render(); noLegalMove(); return; }
  render();
  if (turn === 'b') setTimeout(botMove, 500);
}

function noLegalMove() {
  if (inCheck(turn)) {
    msg(`${sideName(turn)} bị chiếu hết.`);
    finishBattle(other(turn));
  } else {
    msg('Bế tắc (hòa cờ).');
    endDungeon('Hòa cờ (bế tắc)');
  }
}

function convertAt(x, y) {
  if (!convert) return false;
  const enemy = get(x, y), c = convert, king = get(c.x, c.y);
  if (!enemy || !king || enemy.c === c.c || enemy.t === 'k' || enemy.form === 'emperor') return false;
  board[y][x] = { ...enemy, c: c.c, form: null };
  king.linkId = enemy.id;
  convert = null;
  msg('Vua thứ hai thu phục ' + LABEL[enemy.t]);
  return true;
}

function botConvert() {
  if (!convert || phase !== 'battle') return;
  const opts = [];
  for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) {
    const p = board[y][x];
    if (p && p.c !== convert.c && p.t !== 'k' && p.form !== 'emperor') opts.push([x, y]);
  }
  if (opts.length) {
    const [x, y] = opts[Math.floor(Math.random() * opts.length)];
    convertAt(x, y);
  } else {
    convert = null;
  }
  startTurn();
}

function botMove() {
  if (phase !== 'battle' || turn !== 'b' || winner || convert || pendingWarrior) return;
  const all = [];
  for (const { x, y } of piecesOf('b')) {
    for (const [tx, ty] of legalMoves(x, y)) {
      const dest = get(tx, ty);
      let score = Math.random() * 2 + (dest ? ({ p: 2, n: 4, b: 4, r: 6, q: 10, k: 100 }[dest.t] || 4) : 0);
      if (dest?.form === 'emperor') score += 100;
      all.push({ x, y, tx, ty, score });
    }
  }
  if (!all.length) { startTurn(); return; }
  all.sort((a, b) => b.score - a.score);
  const m = all[0];
  makeMove(m.x, m.y, m.tx, m.ty);
}

function finishBattle(c) {
  phase = 'result'; sel = null; winner = c;
  if (c === 'w') {
    victories++;
    prizeCount = battleType === 'boss' ? 1 : 2;
    picks = 0;
    pool = drawOffers();
    msg(`Thắng ${battleType.toUpperCase()} · Chọn ${prizeCount} form.`);
    if (!pool.length) { endDungeon('Không còn form hợp lệ'); return; }
  } else {
    endDungeon('Thua trận');
    return;
  }
  render();
}

function drawOffers() {
  const remaining = Object.keys(FORMS).filter(f => deck.filter(d => d === f).length < maxOf(f));
  return shuffle(remaining).slice(0, 3);
}

function chooseForm(f) {
  if (phase !== 'result' || !pool.includes(f)) return;
  deck.push(f); picks++;
  pool = pool.filter(s => s !== f);
  msg(`Đã chọn ${FORMS[f][1]} (${deck.length}/6).`);
  if (deck.length >= 6) { endDungeon('Đủ 6 quân biến hình'); return; }
  if (picks >= prizeCount || pool.length === 0) { phase = 'hub'; pool = []; }
  render();
}

function endDungeon(reason) {
  phase = 'finished'; gameEnded = true; winner = null;
  msg(`Dungeon kết thúc: ${reason}. Xuất đội hình JSON để lưu lại.`);
  render();
  openModal('Kết thúc dungeon',
    `<p>${reason}. Bạn đã thắng <b>${victories}</b> trận và thu thập <b>${deck.length}</b> form.</p>
     <p>Xuất đội hình JSON để giữ lại thành tích và dùng cho PvP sau này.</p>`,
    [
      { label: 'Xuất JSON', gold: true, action: () => { exportLineup(); closeModal(); } },
      { label: 'Đóng', action: closeModal },
    ]);
}

function onCell(x, y) {
  if (phase !== 'battle') return;
  const p = get(x, y);
  if (p) { inspected = { id: p.id }; updatePieceInfo(); }
  if (pendingWarrior) return;
  if (convert && convert.c === 'w') {
    if (convertAt(x, y)) startTurn();
    else render();
    return;
  }
  if (turn !== 'w') { render(); return; }
  if (sel && isMoveLegal(sel[0], sel[1], x, y)) {
    makeMove(sel[0], sel[1], x, y);
    return;
  }
  sel = p?.c === 'w' ? [x, y] : null;
  render();
}

/* ============================ Trình chỉnh bố cục ============================ */

function openEditor() {
  if (phase !== 'hub') return;
  const src = activePreset();
  editor = {
    grid: buildGrid(src.pieces).grid,
    tool: { c: 'w', t: 'p' },
    mode: 'piece',            // 'piece' đặt quân | 'form' gắn form lên quân đã có
    formTool: null,           // form đang chọn (null = bỏ form)
    name: src.builtin ? '' : src.name,
    note: '',
  };
  phase = 'editor';
  render();
}

function closeEditor() {
  editor = null;
  phase = 'hub';
  render();
}

function editorPaint(x, y) {
  if (editor.mode === 'form') {
    const p = editor.grid[y][x];
    const f = editor.formTool;
    if (!p) editor.note = 'Chọn một quân trên bàn trước khi gắn form.';
    else if (f && FORMS[f][0] !== p.t) editor.note = `${FORMS[f][1]} chỉ gắn được lên quân ${LABEL[FORMS[f][0]]}.`;
    else { p.form = f; editor.note = ''; }
    render();
    return;
  }
  editor.grid[y][x] = editor.tool ? unit(editor.tool.c, editor.tool.t) : null;
  editor.note = '';
  render();
}

function saveEditor() {
  const name = ($('presetName').value || '').trim().slice(0, 40) || 'Bố cục ' + (presets.length + 1);
  const errs = validateGrid(editor.grid);
  if (name === STANDARD.name) errs.push('Tên "Bố cục chuẩn" dành riêng cho bố cục mặc định.');
  if (errs.length) { renderEditorErrors(errs, ''); return; }
  const entry = { name, pieces: gridToPieces(editor.grid) };
  const i = presets.findIndex(p => p.name === name);
  if (i >= 0) presets[i] = entry; else presets.push(entry);
  activeName = name;
  savePresets();
  editor = null; phase = 'hub';
  msg(`Đã lưu bố cục "${name}". Trận tiếp theo sẽ dùng bố cục này.`);
  render();
}

function renderEditorErrors(errs, note = '') {
  const box = $('editorErrors');
  box.innerHTML = '';
  box.className = 'errors' + (errs.length ? '' : ' ok');
  const lines = errs.length ? errs.map(t => '• ' + t) : ['✓ Bố cục hợp lệ theo luật cờ vua.'];
  if (note) lines.unshift('⚠ ' + note);
  for (const t of lines) {
    const d = document.createElement('div');
    d.textContent = t;
    box.append(d);
  }
}

function renderPalette() {
  const box = $('palette');
  box.innerHTML = '';
  const tools = [...['w', 'b'].flatMap(c => ['p', 'n', 'b', 'r', 'q', 'k'].map(t => ({ c, t }))), null];
  for (const tool of tools) {
    const same = tool === null ? editor.tool === null : (editor.tool && editor.tool.c === tool.c && editor.tool.t === tool.t);
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'palette-btn' + (same ? ' on' : '');
    if (tool) {
      const img = document.createElement('img');
      img.src = artUrl(artFile({ c: tool.c, t: tool.t, form: null }));
      img.alt = sideName(tool.c) + ' ' + LABEL[tool.t];
      b.append(img);
      b.title = sideName(tool.c) + ' · ' + LABEL[tool.t];
    } else {
      b.textContent = 'Xóa';
      b.title = 'Bỏ quân khỏi ô';
    }
    b.onclick = () => { editor.tool = tool; editor.mode = 'piece'; render(); };
    box.append(b);
  }
}

function renderFormPalette() {
  const box = $('formPalette');
  box.innerHTML = '';
  for (const f of [null, ...Object.keys(FORMS)]) {
    const b = document.createElement('button');
    b.type = 'button';
    const on = editor.mode === 'form' && editor.formTool === f;
    b.className = 'palette-btn form-btn' + (on ? ' on' : '');
    b.textContent = f ? FORMS[f][1] : 'Bỏ form';
    b.title = f ? `Gắn lên quân ${LABEL[FORMS[f][0]]}` : 'Bỏ form khỏi quân';
    b.onclick = () => { editor.mode = 'form'; editor.formTool = f; render(); };
    box.append(b);
  }
}

/* ============================ Preset: danh sách, xuất/nhập ============================ */

function deletePreset() {
  if (activeName === STANDARD.name || phase !== 'hub') return;
  presets = presets.filter(p => p.name !== activeName);
  activeName = STANDARD.name;
  savePresets();
  msg('Đã xóa preset.');
  render();
}

function exportPreset() {
  const pr = activePreset();
  download(`chess-dungeon-preset-${pr.name}.json`.replace(/[\\/:*?"<>|]/g, '_'), {
    format: 'chess-dungeon-preset', version: 1, name: pr.name, pieces: pr.pieces,
  });
}

function importPreset(data) {
  if (data?.format !== 'chess-dungeon-preset' || !Array.isArray(data.pieces)) throw new Error('Không phải file preset Chess Dungeon');
  const errs = validatePieces(data.pieces);
  if (errs.length) throw new Error('Bố cục không hợp lệ: ' + errs[0]);
  const base = String(data.name || 'Preset nhập').trim().slice(0, 40) || 'Preset nhập';
  addOrSelectPreset(base, data.pieces);
  savePresets();
  msg(`Đã nhập preset "${activePreset().name}".`);
}

/* ============================ Đội hình: xuất / nhập (v3, tương thích v2) ============================ */

function exportLineup() {
  const pr = activePreset();
  download('chess-dungeon-lineup.json', {
    format: 'chess-dungeon-lineup',
    version: 3,
    rules: 'dungeon-boss-core-v3',
    exportedAt: new Date().toISOString(),
    completed: gameEnded,
    wins: victories,
    forms: deck.map((f, i) => ({ slot: i + 1, id: f, base: FORMS[f][0], name: FORMS[f][1] })),
    preset: { name: pr.name, pieces: pr.pieces },
    signature: null,            // dành cho PvP: chữ ký/ xác thực phía máy chủ
  });
}

function importLineup(data) {
  if (!data || !['chess-dungeon-forms', 'chess-dungeon-lineup'].includes(data.format) || !Array.isArray(data.forms)) {
    throw new Error('Không phải file đội hình Chess Dungeon');
  }
  if (phase === 'battle' || phase === 'result' || phase === 'editor') throw new Error('Hãy kết thúc trận hiện tại trước khi nhập.');
  const ids = data.forms.map(x => x?.id);
  if (ids.length > 6) throw new Error('Đội hình tối đa 6 form');
  if (ids.some(id => !FORMS[id])) throw new Error('Có form không tồn tại trong game');
  for (const f of new Set(ids)) {
    if (ids.filter(x => x === f).length > maxOf(f)) throw new Error('Vượt giới hạn form ' + FORMS[f][1]);
  }
  let preset = null;
  if (data.preset) {
    const errs = validatePieces(data.preset.pieces);
    if (errs.length) throw new Error('Bố cục đi kèm không hợp lệ: ' + errs[0]);
    preset = data.preset;
  }
  deck = ids;
  victories = Number(data.wins) || 0;
  gameEnded = false;
  phase = 'hub';
  winner = null; board = emptyGrid(); sel = null; undo = []; convert = null; pendingWarrior = null;
  if (preset) {
    addOrSelectPreset(String(preset.name || 'Bố cục nhập').trim().slice(0, 40) || 'Bố cục nhập', preset.pieces);
    savePresets();
  }
  msg(`Đã nhập đội hình (${deck.length} form).`);
  render();
}

/* ============================ Hiển thị ============================ */

function render() {
  renderBoard();
  renderPanels();
}

function renderBoard() {
  const grid = $('board');
  grid.innerHTML = '';
  let view;
  if (phase === 'editor') view = editor.grid;
  else if (phase === 'hub') view = buildGrid(activePreset().pieces).grid;
  else view = board;
  const interactive = phase === 'editor' || phase === 'battle';
  const moves = (phase === 'battle' && sel && board[sel[1]]?.[sel[0]]?.c === 'w') ? legalMoves(sel[0], sel[1]) : [];

  for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) {
    const p = view[y][x];
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'sq ' + ((x + y) % 2 ? 'dark' : 'light');
    b.disabled = !interactive;
    b.setAttribute('aria-label', sqName(x, y) + (p ? ' ' + LABEL[p.t] : ''));
    if (phase === 'battle' && sel && sel[0] === x && sel[1] === y) b.classList.add('sel');
    if (moves.some(([a, c]) => a === x && c === y)) b.classList.add(p ? 'hit' : 'ok');
    if (interactive) b.onclick = () => (phase === 'editor' ? editorPaint(x, y) : onCell(x, y));
    if (x === 0) {
      const s = document.createElement('span');
      s.className = 'coord';
      s.textContent = 8 - y;
      b.append(s);
    }
    if (p) {
      const img = document.createElement('img');
      img.src = artUrl(artFile(p));
      img.alt = LABEL[p.t];
      b.append(img);
      if (p.form) {
        const flag = document.createElement('span');
        flag.className = 'flag';
        flag.textContent = '✦';
        b.append(flag);
      }
    }
    grid.append(b);
  }
}

function renderPanels() {
  const battle = phase === 'battle';
  const ed = phase === 'editor';
  const hub = phase === 'hub';

  $('battleActions').classList.toggle('hidden', ed);
  $('presetPanel').classList.toggle('hidden', ed);
  $('editorPanel').classList.toggle('hidden', !ed);

  $('headline').textContent = ({
    hub: 'Chọn thử thách', editor: 'Chỉnh sửa bố cục',
    battle: 'Đang đấu ' + battleType.toUpperCase(),
    result: 'Bạn đã chiến thắng!', finished: 'Kết thúc dungeon',
  })[phase];
  $('detail').textContent = ({
    hub: 'Boss: địch có bằng số form của bạn. Core: địch có nhiều hơn 2. Bố cục hiển thị là bố cục sẽ dùng cho trận tiếp theo.',
    editor: 'Chọn quân rồi bấm ô để đặt. Bố cục phải đúng luật cờ vua mới lưu được.',
    battle: 'Bắt Vua/Hoàng đế đối thủ, hoặc chiếu hết, để thắng. Máy tự đi quân Đen.',
    result: 'Chọn phần thưởng để quay lại dungeon.',
    finished: 'Đã kết thúc. Hãy xuất đội hình JSON.',
  })[phase];

  $('formCount').textContent = deck.length + ' / 6';
  $('wins').textContent = victories;
  $('turn').textContent = battle
    ? (turn === 'w' ? 'Bạn (Trắng)' : 'Máy (Đen)') + (inCheck(turn) ? ' · đang bị chiếu!' : '')
    : '—';

  $('boss').disabled = $('core').disabled = !hub;
  $('undo').disabled = !(battle && turn === 'w' && undo.length && !pendingWarrior && !convert);
  for (const id of ['presetSelect', 'editPreset', 'deletePreset', 'importPreset']) $(id).disabled = !hub;
  $('exportPreset').disabled = ed;
  $('deletePreset').disabled = !hub || activeName === STANDARD.name;

  // Danh sách preset
  if (!ed) {
    const sel2 = $('presetSelect');
    sel2.innerHTML = '';
    for (const pr of allPresets()) {
      const o = document.createElement('option');
      o.value = pr.name;
      o.textContent = pr.name + (pr.builtin ? '' : ' (tùy chỉnh)');
      sel2.append(o);
    }
    sel2.value = activePreset().name;
  }

  if (ed) {
    $('presetName').value = editor.name;
    renderPalette();
    renderFormPalette();
    renderEditorErrors(validateGrid(editor.grid), editor.note);
  }

  $('collection').textContent = deck.length
    ? deck.map((f, i) => (i + 1) + '. ' + FORMS[f][1]).join(' · ')
    : 'Chưa có form.';

  $('choiceTitle').textContent = phase === 'result'
    ? 'Chọn ' + (prizeCount - picks) + ' form trong các lựa chọn'
    : 'Form & phần thưởng';
  $('choiceHint').textContent = phase === 'result'
    ? 'Boss nhận 1 form; Core được chọn 2 form trong 3 lựa chọn.'
    : 'Kết thúc khi thua trận, hòa cờ, hoặc thu thập đủ 6 form.';
  $('choices').innerHTML = '';
  if (phase === 'result') {
    for (const f of pool) {
      const b = document.createElement('button');
      b.className = 'choice';
      const h = document.createElement('b');
      h.textContent = FORMS[f][1] + ' · ' + LABEL[FORMS[f][0]];
      const sub = document.createElement('span');
      sub.textContent = FORMS[f][2];
      b.append(h, sub);
      b.onclick = () => chooseForm(f);
      $('choices').append(b);
    }
  }

  updatePieceInfo();

  $('log').innerHTML = '';
  for (const s of log) {
    const d = document.createElement('div');
    d.textContent = s;
    $('log').append(d);
  }
}

function updatePieceInfo() {
  const el = $('pieceInfo');
  const pos = inspected && ['battle', 'result', 'finished'].includes(phase) ? posOf(inspected.id) : null;
  if (!pos) {
    el.textContent = 'Bấm vào quân Trắng hoặc Đen trên bàn để xem loại quân, form và điều kiện kích hoạt.';
    return;
  }
  const [x, y] = pos, p = board[y][x];
  const form = p.form || (p.secondkingReady ? 'secondking' : p.warriorReady ? 'warrior' : null);
  const formName = form ? FORMS[form][1] : 'Chưa tiến hóa';
  const desc = form ? FORMS[form][2] : 'Di chuyển theo luật cờ vua cơ bản.';
  const extras = [];
  if (form === 'warrior') {
    extras.push(p.warriorReady
      ? `Điều kiện: ${p.steps}/5 lần di chuyển. Sau lần thứ 5 chọn Mã, Tượng hoặc Xe.`
      : 'Dạng đã chọn: ' + (p.warriorType ? LABEL[p.warriorType] : 'chờ chọn') + '.');
  }
  if (form === 'secondking') {
    extras.push(p.secondkingReady
      ? 'Chưa kích hoạt: cần đến hàng cuối để trở thành Vua thứ hai.'
      : 'Đã kích hoạt: di chuyển như Vua; bị bắt không thua trận.');
    extras.push('Khi bị bắt: quân địch đã thu phục cũng chết.');
  }
  if (p.form === 'priest') extras.push(`Số lần hồi sinh: ${p.resurrect}/2 · Tiến độ: ${p.steps % 3}/3 nước đi.`);
  if (p.form === 'summoner') extras.push(`Quân đã bắt tích lũy: ${p.kills}/2.`);
  if (p.base) extras.push('Tốt cơ bản được triệu hồi: mỗi lượt đi 1 ô, không phong cấp.');
  el.innerHTML = '';
  const head = document.createElement('div');
  head.className = 'formline';
  const strong = document.createElement('strong');
  strong.textContent = p.c === 'w' ? 'Quân của bạn (Trắng)' : 'Quân đối thủ (Đen)';
  const line = document.createElement('div');
  line.textContent = LABEL[p.t] + ' · Ô ' + sqName(x, y);
  head.append(strong, line);
  const fl = document.createElement('div');
  fl.className = 'formline';
  const badge = document.createElement('span');
  badge.className = 'smallbadge';
  badge.textContent = formName;
  const d = document.createElement('div');
  d.textContent = desc;
  fl.append(badge, d);
  el.append(head, fl);
  for (const t of extras) {
    const e = document.createElement('div');
    e.className = 'formline';
    e.textContent = t;
    el.append(e);
  }
}

/* ============================ Khởi động ============================ */

$('boss').onclick = () => begin('boss');
$('core').onclick = () => begin('core');
$('reset').onclick = () => openModal('Chơi lại dungeon?',
  '<p>Tiến trình hiện tại sẽ bị xóa. Bạn có thể xuất đội hình JSON trước khi bắt đầu lại.</p>',
  [
    { label: 'Xuất JSON', action: exportLineup },
    { label: 'Bắt đầu lại', gold: true, action: () => { closeModal(); reset(); } },
    { label: 'Hủy', action: closeModal },
  ]);
$('undo').onclick = undoMove;
$('export').onclick = exportLineup;
$('import').onclick = () => $('file').click();
$('file').onchange = async e => {
  const f = e.target.files?.[0];
  if (!f) return;
  try { importLineup(JSON.parse(await f.text())); }
  catch (err) { alert('Không thể nhập: ' + err.message); }
  e.target.value = '';
};

$('presetSelect').onchange = e => { activeName = e.target.value; render(); };
$('editPreset').onclick = openEditor;
$('deletePreset').onclick = deletePreset;
$('exportPreset').onclick = exportPreset;
$('importPreset').onclick = () => $('presetFile').click();
$('presetFile').onchange = async e => {
  const f = e.target.files?.[0];
  if (!f) return;
  try { importPreset(JSON.parse(await f.text())); }
  catch (err) { alert('Không thể nhập preset: ' + err.message); }
  e.target.value = '';
  render();
};
$('editorStandard').onclick = () => { editor.grid = buildGrid(STANDARD.pieces).grid; render(); };
$('editorClear').onclick = () => { editor.grid = emptyGrid(); render(); };
$('editorSave').onclick = saveEditor;
$('editorCancel').onclick = closeEditor;

loadPresets();
reset();
