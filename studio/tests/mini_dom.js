// mini_dom.js - 단위 검사용 작은 DOM(브라우저 · jsdom 없이). HTML 읽기는 저장소의 NexaRich.parse(nexa-rich.js - Word 조건부 주석까지 다루는 파서)를 그대로 쓰고,
// 그 나무를 HTML 표 읽기들(NexaClip.htmlTable · htmlGrid · page.js parseHtmlGrid · sheet.js parseHtmlTable · nexa-htmlgrid.js)이 쓰는 DOM 의 부분만 흉내 낸 객체로 감싼다.
//   DOMParser.parseFromString(html) → 문서(querySelector · querySelectorAll(단순 태그 선택자 · 쉼표 목록) · createTreeWalker(뿌리, 4 = 글 노드))
//   요소: tagName · nodeName · nodeType · getAttribute · classList · textContent · childNodes · parentNode · ownerDocument · cloneNode · replaceWith · rows(표) · cells(행) · colSpan · rowSpan
// 브라우저와 다른 점(알고 쓴다): tbody 를 끼워 넣지 않는다(rows 는 표 · thead · tbody · tfoot 바로 아래 행을 다 본다) · 잘못 닫힌 태그의 고침은 NexaRich.parse 규칙.
// 쓰임: 특성 고정 시험(html_grid_check.js) - 읽기를 바꾸기 전 · 뒤에 같은 가짜 DOM 으로 돌려 출력이 글자 그대로 같은지 본다.
"use strict";
const path = require("path");
if (!global.NexaRich) require(path.join(__dirname, "..", "nexa-rich.js"));
const R = global.NexaRich;

// HTML 의 음이 아닌 정수 읽기(앞 빈칸 · 숫자 앞부분) - 못 읽으면 null
const nonNeg = (v) => { const m = /^[\s]*\+?(\d+)/.exec(String(v == null ? "" : v)); return m ? parseInt(m[1], 10) : null; };

class MText {
  constructor(v, doc) { this.nodeType = 3; this.nodeName = "#text"; this.nodeValue = v; this.parentNode = null; this.ownerDocument = doc; this.childNodes = []; }
  get textContent() { return this.nodeValue; }
  cloneNode() { return new MText(this.nodeValue, this.ownerDocument); }
  replaceWith(x) { replaceIn(this, x); }
}
class MEl {
  constructor(tag, attrs, doc) { this.nodeType = 1; this.localName = tag; this.tagName = tag.toUpperCase(); this.nodeName = this.tagName; this._a = { ...attrs }; this.parentNode = null; this.ownerDocument = doc; this.childNodes = []; }
  getAttribute(k) { k = String(k).toLowerCase(); return Object.prototype.hasOwnProperty.call(this._a, k) ? this._a[k] : null; }
  hasAttribute(k) { return this.getAttribute(k) !== null; }
  get classList() { return String(this._a.class || "").split(/[\s]+/).filter(Boolean); }
  get textContent() { let t = ""; const walk = (n) => { for (const k of n.childNodes) { if (k.nodeType === 3) t += k.nodeValue; else walk(k); } }; walk(this); return t; }
  get children() { return this.childNodes.filter((k) => k.nodeType === 1); }
  get colSpan() { const n = nonNeg(this.getAttribute("colspan")); return n == null || n < 1 ? 1 : Math.min(1000, n); }
  get rowSpan() { const n = nonNeg(this.getAttribute("rowspan")); return n == null ? 1 : Math.min(65534, n); }
  get rows() {
    if (this.localName !== "table") return undefined;
    const out = [];
    for (const k of this.children) { if (k.localName === "tr") out.push(k); else if (/^(thead|tbody|tfoot)$/.test(k.localName)) for (const j of k.children) if (j.localName === "tr") out.push(j); }
    return out;
  }
  get cells() { return this.localName === "tr" ? this.children.filter((k) => k.localName === "td" || k.localName === "th") : undefined; }
  querySelectorAll(sel) {
    const tags = String(sel).split(",").map((x) => x.trim().toLowerCase());
    for (const t of tags) if (!/^[a-z][\w:-]*$/.test(t)) throw new Error("mini_dom: 단순 태그 선택자만 - " + sel);
    const out = [], set = new Set(tags);
    const walk = (n) => { for (const k of n.childNodes) if (k.nodeType === 1) { if (set.has(k.localName)) out.push(k); walk(k); } };
    walk(this); return out;
  }
  querySelector(sel) { return this.querySelectorAll(sel)[0] || null; }
  cloneNode(deep) { const e = new MEl(this.localName, this._a, this.ownerDocument); if (deep) for (const k of this.childNodes) { const c = k.cloneNode(true); c.parentNode = e; e.childNodes.push(c); } return e; }
  replaceWith(x) { replaceIn(this, x); }
}
function replaceIn(node, x) {
  const p = node.parentNode; if (!p) return;
  const nx = typeof x === "string" ? new MText(x, node.ownerDocument) : x; nx.parentNode = p;
  const i = p.childNodes.indexOf(node); if (i >= 0) p.childNodes[i] = nx; node.parentNode = null;
}
class MDoc {
  constructor(tree) {
    this.nodeType = 9; this.nodeName = "#document"; this.childNodes = [];
    const conv = (n, parent) => {
      const x = n.text != null ? new MText(n.text, this) : new MEl(n.tag, n.attrs || {}, this);
      x.parentNode = parent;
      if (n.text == null) for (const k of n.kids || []) x.childNodes.push(conv(k, x));
      return x;
    };
    for (const k of tree.kids || []) this.childNodes.push(conv(k, this));
  }
  querySelectorAll(sel) { return MEl.prototype.querySelectorAll.call(this, sel); }
  querySelector(sel) { return this.querySelectorAll(sel)[0] || null; }
  createTreeWalker(rootNode, what) {
    const list = []; const show = what == null ? 0xffffffff : what;
    const walk = (n) => { for (const k of n.childNodes) { if ((k.nodeType === 3 && show & 4) || (k.nodeType === 1 && show & 1)) list.push(k); if (k.nodeType === 1) walk(k); } };
    walk(rootNode); let i = -1;
    return { nextNode: () => (++i < list.length ? list[i] : null) };
  }
}
class DOMParser { parseFromString(html) { return new MDoc(R.parse(String(html == null ? "" : html))); } }
module.exports = { DOMParser, MDoc, MEl, MText };
