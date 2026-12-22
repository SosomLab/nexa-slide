/* nexa-slide 덱·시트 3-way 병합 - 서버 deckmerge.py 와 같은 규칙(docs/collab.md 1단계). 편집기·시트 화면이 같이 쓴다.
     NexaMerge.merge3(base, ours, theirs, prefer)  → { merged, conflicts }
   화면에서는 "남의 변경을 건드리지 않는 실행 취소"에 쓴다: 되돌릴 내 편집(편집 뒤 → 편집 앞)을 지금 문서 위에 병합한다.
   규칙·사례는 deckmerge.py 머리말과 tests/deckmerge_cases.json(tests/nexa_merge_check.js 가 같은지 확인).
     NexaMerge.ops(saved, now) · applyOps(doc, ops, base)  작업(op) 저장 - 서버 deckops.py 와 같다(tests/deckops_cases.json, nexa_ops_check.js · 동시 편집 3-4). */
(function (root) {
  "use strict";
  const MISSING = { missing: true };  // 없는 키·항목
  const GEOM = ["x", "y", "w", "h", "rot"];  // 요소의 위치·크기 - 한 묶음
  const SKIP_TOP = ["updated"];
  const clone = (x) => (x === undefined ? undefined : JSON.parse(JSON.stringify(x)));
  /** 같은 JSON 값인지 - 객체 키 순서는 상관없다(Python == 과 같게) */
  function eq(a, b) {
    if (a === MISSING || b === MISSING) return a === b;
    if (a === b) return true;
    if (typeof a !== typeof b || a === null || b === null || typeof a !== "object") return false;
    if (Array.isArray(a) !== Array.isArray(b)) return false;
    if (Array.isArray(a)) return a.length === b.length && a.every((x, i) => eq(x, b[i]));
    const ka = Object.keys(a), kb = Object.keys(b);
    return ka.length === kb.length && ka.every((k) => Object.prototype.hasOwnProperty.call(b, k) && eq(a[k], b[k]));
  }
  const isObj = (x) => x && typeof x === "object" && !Array.isArray(x) && x !== MISSING;
  /** 글 조각 → 글자마다 [글자, 댓글 표지를 뺀 서식(열쇠 정렬 JSON), 댓글 id 집합, 그림인가] - 조각 꼴이 아니면 null (deckmerge.py _cm_chars) */
  function cmChars(runs) {
    const out = [];
    for (const r of runs) {
      if (!isObj(r) || typeof r.t !== "string") return null;
      const m = {}; for (const k of Object.keys(r).sort()) if (k !== "t" && k !== "cm") m[k] = r[k];
      const key = JSON.stringify(m), ids = new Set(typeof r.cm === "string" ? r.cm.split(/\s+/).filter(Boolean) : []);
      for (const ch of r.t.split("")) out.push([ch, key, ids, "img" in r]);  // UTF-16 단위로 자른다(합칠 때 다시 잇는다 - 서로게이트도 그대로)
    }
    return out;
  }
  /** 두 쪽이 댓글 표지만 다르게 고친 문단 글을 글자마다 합친다 - 아니면 null (deckmerge.py merge_runs_cm 과 같은 규칙) */
  function mergeRunsCm(b, o, t) {
    if (!Array.isArray(o) || !Array.isArray(t)) return null;
    const co = cmChars(o), ct = cmChars(t), head = (l) => JSON.stringify(l.map((x) => [x[0], x[1]]));
    if (!co || !ct || head(co) !== head(ct)) return null;
    let cb = Array.isArray(b) ? cmChars(b) : null;
    if (!cb || head(cb) !== head(co)) cb = co.map(() => [null, null, new Set(), false]);
    const out = [];
    co.forEach(([ch, key, io, img], k) => {
      const it = ct[k][2], ib = cb[k][2], ids = new Set();
      for (const x of io) if (it.has(x) || !ib.has(x)) ids.add(x);
      for (const x of it) if (!ib.has(x)) ids.add(x);
      const cm = [...ids].sort().join(" "), last = out[out.length - 1];
      if (last && !img && !last[3] && last[1] === key && last[2] === cm) last[0] += ch; else out.push([ch, key, cm, img]);
    });
    return out.map(([s, key, cm]) => ({ t: s, ...JSON.parse(key), ...(cm ? { cm } : {}) }));
  }
  /** 메모 글 → 답글 id(FNV-1a 32비트 · 코드 포인트마다 - xlsx_comments.py note_id 와 같은 값) */
  function noteId(note) {
    let h = 0x811c9dc5;
    for (const ch of String(note)) h = Math.imul(h ^ ch.codePointAt(0), 0x01000193) >>> 0;
    return "note-" + h.toString(16).padStart(8, "0");
  }
  /** 셀 객체에 스레드(cm)와 메모(note)가 함께 있으면 메모를 답글로 접고 note 를 지운다(xlsx_comments.py fold_note 와 같다 - 메모를 버리지 않는다) */
  function foldNote(c) {
    if (!isObj(c) || !isObj(c.cm) || !("note" in c)) return c;
    const note = String(c.note == null ? "" : c.note).trim(); delete c.note;
    if (note) {
      const cm = { ...c.cm }, rid = noteId(note), reps = Array.isArray(cm.replies) ? cm.replies : [];
      if (!reps.some((r) => isObj(r) && r.id === rid)) cm.replies = [...reps, { id: rid, author: "메모", at: String(cm.at || ""), text: note }];
      c.cm = cm;
    }
    return c;
  }
  const get = (d, k) => (isObj(d) && Object.prototype.hasOwnProperty.call(d, k) ? d[k] : MISSING);
  const orNull = (x) => (x === MISSING ? null : x);

  function M(prefer) {
    const conflicts = [];
    function val(path, b, o, t) {
      if (eq(o, t)) return o;
      if (eq(o, b)) return t;
      if (eq(t, b)) return o;
      conflicts.push({ path, kept: prefer, ours: orNull(o), theirs: orNull(t) });
      return prefer === "ours" ? o : t;
    }
    function keys(path, b, o, t, special, groups) {
      special = special || {}; groups = groups || [];
      [b, o, t] = [b, o, t].map((x) => (isObj(x) ? x : {}));
      const out = {}, grouped = new Set(groups.flat());
      for (const g of groups) {
        const pick = (d) => g.map((k) => get(d, k));
        const n = conflicts.length;
        const r = val(`${path}/${g.join("·")}`, pick(b), pick(o), pick(t));
        for (const c of conflicts.slice(n)) {  // 충돌 기록에는 묶음을 {키: 값}(없는 키는 뺌)으로 - deckmerge.py 와 같게
          for (const [side, d] of [["ours", o], ["theirs", t]]) c[side] = Object.fromEntries(g.filter((k) => get(d, k) !== MISSING).map((k) => [k, d[k]]));
        }
        g.forEach((k, n) => { if (r[n] !== MISSING) out[k] = r[n]; });
      }
      const order = [...Object.keys(t), ...Object.keys(o).filter((k) => !(k in t)), ...Object.keys(b).filter((k) => !(k in t) && !(k in o))];
      for (const k of order) {
        if (grouped.has(k) || k in out) continue;
        const bv = get(b, k), ov = get(o, k), tv = get(t, k);
        const r = special[k] ? special[k](`${path}/${k}`, bv, ov, tv) : val(`${path}/${k}`, bv, ov, tv);
        if (r !== MISSING) out[k] = r;
      }
      const res = {};
      for (const k of [...order, ...Object.keys(out).filter((k) => !order.includes(k))]) if (k in out) res[k] = out[k];
      return res;
    }
    function ilist(path, b, o, t, item) {
      const lists = [b, o, t].map((x) => (Array.isArray(x) ? x : []));
      if (lists.some((L) => L.some((x) => !isObj(x) || !x.id))) return val(path, b, o, t);
      const [bi, oi, ti] = lists.map((L) => new Map(L.map((x) => [x.id, x])));
      const kept = new Map();
      const all = [...ti.keys(), ...[...oi.keys()].filter((i) => !ti.has(i)), ...[...bi.keys()].filter((i) => !ti.has(i) && !oi.has(i))];
      for (const i of all) {
        const bx = bi.has(i) ? bi.get(i) : MISSING, ox = oi.has(i) ? oi.get(i) : MISSING, tx = ti.has(i) ? ti.get(i) : MISSING, p = `${path}/${i}`;
        if (bx === MISSING) kept.set(i, ox !== MISSING && tx !== MISSING ? item(p, {}, ox, tx) : (ox !== MISSING ? ox : tx));
        else if (ox === MISSING && tx === MISSING) continue;
        else if (ox === MISSING || tx === MISSING) {
          const other = ox === MISSING ? tx : ox;
          if (eq(other, bx)) continue;
          conflicts.push({ path: p, kept: ox === MISSING ? "theirs" : "ours", ours: ox === MISSING ? null : "(수정)", theirs: tx === MISSING ? null : "(수정)", rule: "삭제 대 수정 - 수정을 남김" });
          kept.set(i, other);
        } else kept.set(i, item(p, bx, ox, tx));
      }
      const [idsB, idsO, idsT] = lists.map((L) => L.map((x) => x.id));
      const common = idsB.filter((i) => oi.has(i) && ti.has(i));
      const rel = (ids) => ids.filter((i) => common.includes(i));
      const movedO = !eq(rel(idsO), common), movedT = !eq(rel(idsT), common);
      const [primary, other] = movedO && !movedT ? [idsO, idsT] : [idsT, idsO];
      const seq = primary.filter((i) => kept.has(i));
      for (const src of [other, idsB]) src.forEach((i, n) => {
        if (!kept.has(i) || seq.includes(i)) return;
        let prev = null; for (let m = n - 1; m >= 0; m--) if (seq.includes(src[m])) { prev = src[m]; break; }
        seq.splice(prev ? seq.indexOf(prev) + 1 : 0, 0, i);
      });
      return seq.map((i) => clone(kept.get(i)));
    }
    const element = (p, b, o, t) => keys(p, b, o, t, null, [GEOM]);
    // 댓글(세 화면 같은 형식 - nexa-comments.js) - 스레드 id 마다, 답글도 id 마다(deckmerge.py thread 와 같다)
    //   다 지워져 빈 목록이 되었고 한쪽이 키를 지웠으면(화면은 빈 목록을 키째 지운다) 키도 뺀다
    const ilst = (item) => (p, b, o, t) => { const r = ilist(p, ...[b, o, t].map((v) => (v === MISSING ? [] : v)), item); return Array.isArray(r) && !r.length && (o === MISSING || t === MISSING) ? MISSING : r; };
    const thread = (p, b, o, t) => keys(p, b, o, t, { replies: ilst((pp, bb, oo, tt) => keys(pp, bb, oo, tt)) });
    const slide = (p, b, o, t) => keys(p, b, o, t, { elements: (pp, ...x) => ilist(pp, ...x.map((v) => (v === MISSING ? [] : v)), element), comments: ilst(thread) });
    function cellParts(raw) {
      if (raw === MISSING || raw == null) return [null, {}];
      const o = isObj(raw) ? raw : { v: raw };
      const fmt = {}; for (const [k, v] of Object.entries(o)) if (k !== "v" && k !== "f") fmt[k] = v;
      if (o.f) return [["f", o.f, o.v === undefined ? null : o.v], fmt];
      return [("v" in o) ? ["v", o.v] : null, fmt];
    }
    // 시트 셀 댓글(cm = 스레드 하나) - 같은 스레드(id)면 thread 규칙(답글 id 마다), 두 쪽이 따로 새 스레드를 달았으면
    //   prefer 쪽이 스레드 · 다른 쪽의 첫 글과 답글은 그 답글로(sheetcmt.js save 와 같다). 그 밖은 값 하나 (deckmerge.py cmcell 과 같다)
    function cmcell(path, b, o, t) {
      const th = (x) => isObj(x) && typeof x.id === "string" && !!x.id;
      if (th(o) && th(t)) {
        if (o.id === t.id) return thread(path, th(b) && b.id === o.id ? b : {}, o, t);
        if (!th(b)) {
          const [main, other] = prefer === "ours" ? [o, t] : [t, o];
          const out = clone(main), have = new Set((out.replies || []).filter(isObj).map((r) => r.id));
          const first = {}; for (const k of ["id", "author", "at", "text"]) if (k in other) first[k] = other[k];
          const add = [first, ...(other.replies || [])].filter((r) => isObj(r) && !have.has(r.id)).map(clone);
          if (add.length) out.replies = [...(out.replies || []), ...add];
          return out;
        }
      }
      if (th(b) && (o === MISSING) !== (t === MISSING)) {  // 한쪽이 스레드를 지움 - 다른 쪽이 고쳤으면 수정이 이긴다(ilist 의 삭제 대 수정과 같다)
        const other = o === MISSING ? t : o;
        if (th(other) && other.id === b.id && !eq(other, b)) {
          conflicts.push({ path, kept: o === MISSING ? "theirs" : "ours", ours: o === MISSING ? null : "(수정)", theirs: t === MISSING ? null : "(수정)", rule: "삭제 대 수정 - 수정을 남김" });
          return clone(other);
        }
      }
      return val(path, b, o, t);
    }
    function cell(path, b, o, t) {
      const [[bc, bf], [oc, of], [tc, tf]] = [b, o, t].map(cellParts);
      const key = (c) => (c == null ? null : c.slice(0, 2));
      const kc = val(`${path}/내용`, key(bc), key(oc), key(tc));
      let content = kc == null ? null : [oc, tc, bc].find((c) => c != null && eq(c.slice(0, 2), kc));
      if (content && content[0] === "f" && oc && tc && eq(oc.slice(0, 2), kc) && eq(tc.slice(0, 2), kc)) {
        // 같은 수식 - 계산값(v)은 캐시라 충돌로 치지 않고, 기준에서 바뀐 쪽(새로 계산한 쪽)을 쓴다
        const bv = bc && eq(bc.slice(0, 2), kc) ? bc[2] : null;
        content = ["f", kc[1], eq(oc[2], bv) ? tc[2] : oc[2]];
      }
      const out = { ...keys(path, bf, of, tf, { cm: cmcell }) };
      if (content) {
        if (content[0] === "f") { out.f = content[1]; if (content[2] != null) out.v = content[2]; } else out.v = content[1];
      }
      if (isObj(out.cm) && "note" in out) foldNote(out);  // 메모와 스레드가 한 칸에 남았다 - 메모를 답글로 접는다
      const ks = Object.keys(out);
      if (!ks.length) return MISSING;
      return ks.length === 1 && ks[0] === "v" ? out.v : out;
    }
    function cells(path, b, o, t) {
      [b, o, t] = [b, o, t].map((x) => (isObj(x) ? x : {}));
      const out = {};
      for (const k of [...Object.keys(t), ...Object.keys(o).filter((k) => !(k in t)), ...Object.keys(b).filter((k) => !(k in t) && !(k in o))]) {
        const r = cell(`${path}/${k}`, get(b, k), get(o, k), get(t, k)); if (r !== MISSING) out[k] = r;
      }
      return out;
    }
    const one = (p, ...x) => keys(p, ...x.map((v) => (v === MISSING ? {} : v)));
    const tab = (p, b, o, t) => keys(p, b, o, t, { cells, cols: one, rows: one });
    // 페이지 문서(kind page) - 블록마다, 표는 행·칸·칸 안 블록까지 id 로 합친다. 문단의 글(runs)은 값 하나(같은 문단의 글을 둘 다 고치면 충돌)
    const plst = (item) => (p, ...x) => ilist(p, ...x.map((v) => (v === MISSING ? [] : v)), item);
    // 문단의 글(runs)은 값 하나 - 다만 두 쪽이 댓글 표지(cm)만 다르게 고쳤으면 글자마다 합친다(deckmerge.py merge_runs_cm 과 같다)
    function pruns(p, b, o, t) {
      if (!eq(o, t) && !eq(o, b) && !eq(t, b)) { const r = mergeRunsCm(b === MISSING ? null : b, o === MISSING ? null : o, t === MISSING ? null : t); if (r) return r; }
      return val(p, b, o, t);
    }
    const pblock = (p, b, o, t) => keys(p, b, o, t, { rows: plst(prow), runs: pruns });
    function prow(p, b, o, t) { return keys(p, b, o, t, { cells: plst(pcell) }); }
    function pcell(p, b, o, t) { return keys(p, b, o, t, { blocks: plst(pblock) }); }
    const ppart = (p, ...x) => keys(p, ...x.map((v) => (v === MISSING ? {} : v)), { blocks: plst(pblock) });
    const ppage = (p, ...x) => keys(p, ...x.map((v) => (v === MISSING ? {} : v)), { header: ppart, footer: ppart });
    function deck(b, o, t) {
      [b, o, t] = [b, o, t].map((x) => (isObj(x) ? x : {}));
      const strip = (d) => { const r = {}; for (const [k, v] of Object.entries(d)) if (!SKIP_TOP.includes(k)) r[k] = v; return r; };
      const lst = (item) => (p, ...x) => ilist(p, ...x.map((v) => (v === MISSING ? [] : v)), item);
      if ([b.kind, o.kind, t.kind].includes("page")) {
        const res = keys("", strip(b), strip(o), strip(t), { blocks: lst(pblock), objects: lst(element), page: ppage, styles: one, comments: ilst(thread) });
        for (const k of SKIP_TOP) if (k in o) res[k] = o[k];
        return res;
      }
      const res = keys("", strip(b), strip(o), strip(t), { slides: lst(slide), sheets: lst(tab) });
      for (const k of SKIP_TOP) if (k in o) res[k] = o[k];
      return res;
    }
    return { deck, conflicts };
  }

  function merge3(base, ours, theirs, prefer) {
    const m = M(prefer || "ours");
    const merged = m.deck(clone(base), clone(ours), clone(theirs));
    m.conflicts.forEach((c) => { c.path = c.path.replace(/^\/+/, ""); });
    return { merged, conflicts: m.conflicts };
  }
  function describe(conflicts, limit = 8) {
    const out = conflicts.slice(0, limit).map((c) => `${c.path}: ${c.rule || "양쪽이 다르게 고침"} → ${c.kept === "ours" ? "보낸 쪽" : "파일 쪽"} 값을 남김`);
    if (conflicts.length > limit) out.push(`… 외 ${conflicts.length - limit}건`);
    return out;
  }
  // ---------------------------------------------------------------- 화면 도우미 - 편집기(studio.js)와 시트(sheet.js)가 같은 방식으로 쓴다
  // 실행 취소 기록은 "편집 앞" 문서 JSON 문자열의 쌓기다. 남의 변경이 들어오면 seal() 로 각 항목에 "편집 뒤"(a)를 붙여 {b, a} 로 바꾸고,
  // 되돌릴 때 undoTarget() 이 (편집 뒤 → 편집 앞) 차이만 지금 문서 위에 병합한다 - 그래서 Ctrl+Z 가 남의 변경을 되돌리지 않는다.
  /** 남의 변경을 받기 직전 - undo 기록의 항목마다 편집 뒤 상태를 붙인다(now = 받기 직전의 내 문서 JSON). redo 는 비운다 */
  function seal(undo, redo, now) {
    for (let k = 0; k < undo.length; k++) {
      if (typeof undo[k] !== "string") continue;
      const next = undo[k + 1];
      undo[k] = { b: undo[k], a: k + 1 < undo.length ? (typeof next === "string" ? next : next.b) : now };
    }
    if (redo) redo.length = 0;
  }
  /** 되돌린 뒤 문서 - 봉인 안 된 항목이면 그 문서 그대로, 봉인된 항목이면 지금 문서 위에 내 편집만 거꾸로 */
  function undoTarget(entry, nowJson) {
    if (typeof entry === "string") return JSON.parse(entry);
    return merge3(JSON.parse(entry.a), JSON.parse(entry.b), JSON.parse(nowJson), "ours").merged;
  }
  /** 병합 저장 응답을 받아 화면에 둘 문서 - 저장하는 사이 더 고친 것(now ≠ sent)이 있으면 병합 결과 위에 그것도 얹는다 */
  function afterSave(sentJson, nowJson, merged) {
    if (nowJson === sentJson) return merged;
    return merge3(JSON.parse(sentJson), JSON.parse(nowJson), merged, "ours").merged;
  }
  /** 병합 저장 알림 문구 - 충돌이 없으면 짧게, 있으면 몇 건·어느 쪽이 남았는지 */
  function notice(conflicts) {
    const n = (conflicts || []).length;
    if (!n) return { text: "그 사이 다른 곳(다른 창·AI)에서 바뀐 내용과 합쳐 저장했습니다", detail: "" };
    const mine = conflicts.filter((c) => c.kept === "ours").length;
    return { text: `그 사이 바뀐 내용과 합쳐 저장했습니다 · 같은 곳을 함께 고친 ${n}건은 ${mine === n ? "내 값" : mine ? `내 값 ${mine}건·상대 값 ${n - mine}건` : "상대 값"}으로 정했습니다`, detail: describe(conflicts, 12).join("\n") };
  }
  // ---------------------------------------------------------------- 작업(op) - 동시 편집 3-4. 서버 deckops.py 와 같은 규칙(골든 tests/deckops_cases.json)
  //   ops(old, new)              마지막 저장본 → 지금 문서의 차이를 작업 목록으로 - applyOps(old, ops(old, new)).doc 이 new 와 같다
  //   applyOps(doc, ops, base)   작업을 차례로 → { doc, applied, dropped: [{i, op, why}] } (서버가 지금 파일에 하는 것과 같다)
  const kindOf = (d) => (isObj(d) && d.kind === "sheet" ? "sheets" : "slides");
  const items = (l) => (Array.isArray(l) ? l.filter((x) => isObj(x) && x.id !== undefined && x.id !== null) : []);
  function props(o, n, skip) {
    o = isObj(o) ? o : {}; n = isObj(n) ? n : {};
    const keys = [...new Set([...Object.keys(n), ...Object.keys(o)])].sort();
    return keys.filter((k) => !skip.includes(k) && !eq(get(o, k), get(n, k))).map((k) => [k, get(n, k)]);
  }
  function setOp(b, k, v) { const o = { ...b, key: k }; if (v === MISSING) o.del = true; else o.value = clone(v); return o; }
  function listOps(old, nw, pre, idk, addOp, delOp, orderOp, inner) {
    const ops = [], oi = new Map(items(old).map((x) => [x.id, x])), ni = new Map(items(nw).map((x) => [x.id, x]));
    const nids = items(nw).map((x) => x.id);
    for (const x of items(old)) if (!ni.has(x.id)) ops.push({ op: delOp, ...pre, [idk]: x.id });
    const co = items(old).map((x) => x.id).filter((i) => ni.has(i)), cn = nids.filter((i) => oi.has(i));
    if (!eq(co, cn)) ops.push({ op: orderOp, ...pre, ids: cn });
    nids.forEach((i, n) => {
      if (!oi.has(i)) ops.push({ op: addOp, ...pre, [idk]: i, after: n ? nids[n - 1] : null, value: clone(ni.get(i)) });
      else ops.push(...inner(oi.get(i), ni.get(i)));
    });
    return ops;
  }
  function ops(old, nw) {
    old = isObj(old) ? old : {}; nw = isObj(nw) ? nw : {};
    const out = props(old, nw, ["updated", "slides", "sheets"]).map(([k, v]) => setOp({ op: "deck-set" }, k, v));
    if (kindOf(nw) === "sheets") {
      const tab = (a, b) => {
        const t = { tab: a.id };
        const o = props(a, b, ["id", "cells", "cols", "rows"]).map(([k, v]) => setOp({ op: "tab-set", ...t }, k, v));
        for (const [part, op] of [["cells", "cell"], ["cols", "cols"], ["rows", "rows"]]) o.push(...props(a[part] || {}, b[part] || {}, []).map(([k, v]) => setOp({ op, ...t }, k, v)));
        return o;
      };
      out.push(...listOps(old.sheets, nw.sheets, {}, "tab", "tab-add", "tab-del", "tabs-order", tab));
      if (!eq(old.slides || [], nw.slides || [])) out.push(setOp({ op: "deck-set" }, "slides", get(nw, "slides")));
      return out;
    }
    const slide = (a, b) => {
      const s = { slide: a.id };
      const o = props(a, b, ["id", "elements"]).map(([k, v]) => setOp({ op: "slide-set", ...s }, k, v));
      const el = (x, y) => {
        const e = { slide: a.id, el: x.id }, r = []; let geo = false;
        for (const [k, v] of props(x, y, ["id"])) { if (GEOM.includes(k)) geo = true; else r.push(setOp({ op: "set", ...e }, k, v)); }
        if (geo) r.unshift({ op: "set", ...e, key: "geom", value: Object.fromEntries(GEOM.filter((k) => k in y).map((k) => [k, y[k]])) });
        return r;
      };
      return o.concat(listOps(a.elements, b.elements, s, "el", "add", "del", "order", el));
    };
    return out.concat(listOps(old.slides, nw.slides, {}, "slide", "slide-add", "slide-del", "slides-order", slide));
  }
  const findId = (l, i) => (Array.isArray(l) ? l.find((x) => isObj(x) && x.id === i) : undefined) || null;
  function insertAfter(l, v, after) {
    const ids = l.map((x) => (isObj(x) ? x.id : undefined)); if (ids.includes(v.id)) return;
    l.splice(ids.includes(after) ? ids.indexOf(after) + 1 : after === null || after === undefined ? 0 : l.length, 0, v);
  }
  function reorder(l, ids) {
    const rank = new Map(ids.map((i, n) => [i, n])), has = (x) => isObj(x) && rank.has(x.id);
    const known = l.filter(has).sort((a, b) => rank.get(a.id) - rank.get(b.id)); let k = 0;
    return l.map((x) => (has(x) ? known[k++] : x));
  }
  function put(o, t) { if (o.del) delete t[o.key]; else t[o.key] = clone(o.value); }
  function applyOps(doc, list, base) { return applyIn(clone(isObj(doc) ? doc : {}), list, base); }
  /** applyOps 의 몸 - out 을 그 자리에서 고친다(사본을 만들지 않는다 · 부르는 쪽이 막 읽어 다른 데 쓰지 않는 객체일 때만 - planSave) */
  function applyIn(out, list, base) {
    const key = kindOf(out), dropped = []; let applied = 0;
    (list || []).forEach((o, i) => { const why = apply1(out, key, o, base); if (why) dropped.push({ i, op: o.op, why }); else applied++; });
    return { doc: out, applied, dropped };
  }
  function revive(out, key, base, sid) {
    const bl = items((base || {})[key]), b = findId(bl, sid); if (!b) return null;
    const n = bl.map((x) => x.id).indexOf(sid);
    insertAfter(out[key] = out[key] || [], clone(b), n ? bl[n - 1].id : null);
    return findId(out[key], sid);
  }
  function apply1(out, key, o, base) {
    const op = o.op;
    if (op === "deck-set") { put(o, out); return null; }
    const unit = key === "sheets" ? "tab" : "slide";
    const lst = out[key] = Array.isArray(out[key]) ? out[key] : [];
    if (op === "slide-add" || op === "tab-add") { insertAfter(lst, clone(o.value), o.after); return null; }
    if (op === "slide-del" || op === "tab-del") { out[key] = lst.filter((x) => !(isObj(x) && x.id === o[unit])); return null; }
    if (op === "slides-order" || op === "tabs-order") { out[key] = reorder(lst, o.ids || []); return null; }
    let cur = findId(lst, o[unit]);
    if (!cur) { cur = revive(out, key, base, o[unit]); if (!cur) return `${key === "sheets" ? "탭" : "장"} ${o[unit]} 없음`; }  // 수정 > 삭제
    if (op === "slide-set" || op === "tab-set") { put(o, cur); return null; }
    if (key === "sheets") {
      const part = { cell: "cells", cols: "cols", rows: "rows" }[op]; if (!part) return `모르는 작업 ${op}`;
      put(o, cur[part] = isObj(cur[part]) ? cur[part] : {}); return null;
    }
    const els = cur.elements = Array.isArray(cur.elements) ? cur.elements : [];
    if (op === "add") { insertAfter(els, clone(o.value), o.after); return null; }
    if (op === "del") { cur.elements = els.filter((x) => !(isObj(x) && x.id === o.el)); return null; }
    if (op === "order") { cur.elements = reorder(els, o.ids || []); return null; }
    if (op !== "set") return `모르는 작업 ${op}`;
    let e = findId(els, o.el);
    if (!e) {  // 그 사이 지운 요소를 고쳤다 - 기준본에서 되살린다
      const bs = findId(items((base || {}).slides), o.slide), be = bs && findId(bs.elements, o.el);
      if (!be) return `요소 ${o.el} 없음`;
      const bel = bs.elements.filter(isObj).map((x) => x.id), n = bel.indexOf(o.el);
      insertAfter(els, clone(be), n ? bel[n - 1] : null); e = findId(els, o.el);
    }
    if (o.key === "geom") { for (const k of GEOM) { if (isObj(o.value) && k in o.value) e[k] = o.value[k]; else delete e[k]; } }
    else put(o, e);
    return null;
  }

  // ---------------------------------------------------------------- 저장 방식 고르기(3-4 다) - 화면 저장(studio.js·sheet.js)이 부른다
  //   planSave(saved, now, opt)  마지막 저장본·지금 문서(JSON 문자열) → { mode: "none" | "ops" | "put", ops?, bytes, why }
  //     작업 저장은 문서가 크고(opt.minBytes, 기본 200KB) 작업이 적을 때(opt.maxOps, 기본 200)만. 시트 행·열 구조 작업(opt.struct)이 있으면 PUT(__struct).
  //     작업을 저장본에 얹은 결과가 지금 문서와 다르면(같은 id 가 둘 등) PUT - 작업으로 잃는 것이 없게.
  //   saveOps(api, deckId, base, ops)  POST /api/ops → 응답 data, 서버가 모르거나(404·405) 거절하면(400) null - 그러면 화면은 PUT ?merge=1 로
  function planSave(saved, now, opt = {}) {
    PARSED = null;  // 앞 주기 것을 쥐고 있지 않게(아래 take)
    const bytes = new TextEncoder().encode(now || "").length;  // 보내는 크기(UTF-8) - 글자 수(.length)로 재면 한글 덱은 문턱이 두세 배로 늦게 걸린다
    if (!saved) return { mode: "put", bytes, why: "저장본 없음" };
    if (saved === now) return { mode: "none", bytes, why: "같음" };
    if (opt.struct && opt.struct.length) return { mode: "put", bytes, why: "구조 작업" };
    if (/"kind"\s*:\s*"page"/.test((now || "").slice(0, 400))) return { mode: "put", bytes, why: "페이지 문서" };  // 작업이 본문 블록을 모른다 - 병합 저장으로
    if (bytes < (opt.minBytes ?? 200000)) return { mode: "put", bytes, why: "작은 문서" };
    let a, b;
    try { a = JSON.parse(saved); b = JSON.parse(now); } catch (e) { return { mode: "put", bytes, why: "읽기 실패" }; }
    const list = ops(a, b);  // 작업 값은 사본(clone) - a · b 를 가리키지 않는다
    PARSED = { s: now, o: b };  // 아래는 b 를 읽기만 한다 - 저장기가 저장 뒤 저장본을 만들 때 now 를 다시 읽지 않게(take)
    if (!list.length) return { mode: "none", bytes, why: "같음" };
    if (list.length > (opt.maxOps ?? 200)) return { mode: "put", bytes, why: `작업 ${list.length}개` };
    if (!eq((isObj(a) ? applyIn(a, list) : applyOps(a, list)).doc, b)) return { mode: "put", bytes, why: "작업으로 같아지지 않음" };  // a 는 방금 읽어 여기서만 쓰는 객체 - 사본 없이 그 자리에서 얹는다
    return { mode: "ops", ops: list, bytes, why: `작업 ${list.length}개` };
  }
  // planSave 가 마지막으로 읽은 지금 문서 {s: 글, o: 객체} - take(s) 가 한 번 꺼내 준다(같은 글일 때만 · 꺼내면 비운다). 객체는 그 뒤 꺼낸 쪽 것
  let PARSED = null;
  function take(s) { const p = PARSED; PARSED = null; return p && typeof s === "string" && p.s === s ? p.o : null; }
  async function saveOps(api, deckId, base, list) {
    const r = await api("POST", `/api/ops/${encodeURIComponent(deckId)}`, { base: base || "", ops: list });
    if (r.ok && r.data && r.data.ok) return r.data;
    if ([400, 404, 405].includes(r.status)) return null;
    return { ok: false, status: r.status, error: (r.data && r.data.error) || r.status };
  }

  /** 화면 저장의 작업 저장 시도(3-4 다) - 작업으로 보낼 만하면 POST /api/ops 로 보내고 PUT 응답과 같은 꼴 { ok, status, data, viaOps } 로 돌려준다.
   *  null 이면 화면은 예전처럼 PUT ?merge=1 로 저장한다(작은 문서·작업이 많음·구조 작업·서버가 모름·거절·오류 - 어느 경우든 PUT 이 다시 합친다).
   *  서버가 deck 을 주면(오래된 판 위에 얹었거나 버린 작업이 있음) 병합 저장의 merged 응답과 같게 만든다 - 화면은 afterSave(보낸 것, 지금, deck) 로 받는다.
   *  시험은 window.__nxOpsMin(바이트)으로 문턱을 낮춘다. */
  async function trySaveOps(api, deckId, base, saved, now, opt = {}) {
    const o = { ...opt };
    if (o.minBytes == null && typeof root.__nxOpsMin === "number") o.minBytes = root.__nxOpsMin;
    const plan = planSave(saved, now, o);
    if (plan.mode !== "ops") return null;
    const d = await saveOps(api, deckId, base, plan.ops);
    if (!d || d.ok === false || !d.version) return null;
    return { ok: true, status: 200, viaOps: true, data: d.deck ? { ...d, merged: true, conflicts: [] } : d };
  }
  /** 작업 저장에서 서버가 버린 작업(대상이 그 사이 지워짐) 알림 문구 - 없으면 "" */
  function droppedNotice(data) {
    const n = ((data && data.dropped) || []).length;
    return n ? `그 사이 지워진 곳이라 반영되지 않은 변경 ${n}건` : "";
  }

  root.NexaMerge = { merge3, describe, eq, seal, undoTarget, afterSave, notice, ops, applyOps, planSave, take, saveOps, trySaveOps, droppedNotice };
})(typeof window !== "undefined" ? window : globalThis);
