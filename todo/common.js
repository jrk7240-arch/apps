// 우리 집 할 일 상황판: 아이 화면(index.html)과 부모 화면(parent.html)이 함께 쓰는 부분
(function () {
  // 서버(구글 Apps Script) 주소. 비어 있으면 이 기기 안에만 저장한다.
  const API = "https://script.google.com/macros/s/AKfycbypyO3rvs2RxNN93gXpyAfaZ1IBFHK6aXM6Ur2whXtZh7KGe2ifT2nBApATuMpEdlK8yg/exec";
  const ALL = [1, 2, 3, 4, 5, 6, 0];
  const it = (id, t, sub) => ({ id, t, sub: sub || "", days: ALL.slice() });
  // 처음 들어가는 할 일: 종이 스케줄표 그대로
  const DEF_KIDS = {
    ujun: { title: "의준이 할 일", name: "의준", rest: "휴식이다!!!", items: [
      it("u1", "책가방 정리"), it("u2", "학교 숙제", "일기, 독서록, 학습지"), it("u3", "학원 숙제"),
      it("u4", "수학 연산 문제"), it("u5", "비타민, 영양제 먹기"), it("u6", "내일 학교 책가방 준비"),
      it("u7", "베타 챙기기"), it("u8", "스트레칭, 운동 30분"), it("u9", "샤워, 이 닦기")] },
    yuju: { title: "유주 할 일", name: "유주", rest: "휴식이다!!!", items: [
      it("y1", "책가방 정리"), it("y2", "학교 숙제", "일기, 독서록, 학습지"), it("y3", "피아노 연습"),
      it("y4", "수학 연산 문제"), it("y5", "내일 학교 책가방 준비"), it("y6", "비타민, 영양제 먹기"),
      it("y7", "책 2권 읽기"), it("y8", "영어앱 하기"), it("y9", "샤워, 이 닦기")] }
  };
  const WD = ["일", "월", "화", "수", "목", "금", "토"];
  const pad = n => String(n).padStart(2, "0");
  const ymd = d => d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate());
  // 새벽 4시에 새 날로 바뀐다(밤늦게 한 체크가 그날 것으로 남도록)
  function dayKey(plus) { const d = new Date(Date.now() - 4 * 3600e3); d.setDate(d.getDate() + (plus || 0)); return ymd(d); }
  const toDate = s => { const p = s.split("-").map(Number); return new Date(p[0], p[1] - 1, p[2]); };
  const dow = s => toDate(s).getDay();
  const fmtDate = s => { const d = toDate(s); return (d.getMonth() + 1) + "월 " + d.getDate() + "일 " + WD[d.getDay()] + "요일"; };
  const fmtShort = s => { const d = toDate(s); return (d.getMonth() + 1) + "/" + d.getDate() + " " + WD[d.getDay()]; };
  const kidsOf = cfg => (cfg && cfg.kids) || DEF_KIDS;
  // 그날 그 아이가 할 일: 오늘만 하는 일이 먼저, 그다음 매일 하는 일 중 그 요일 것
  function itemsFor(cfg, kid, date) {
    const once = ((cfg && cfg.once) || []).filter(o => o.date === date && (o.kid === kid || o.kid === "both"))
      .map(o => ({ id: "o" + o.id, t: o.t, sub: "", once: true }));
    const w = dow(date);
    return once.concat(kidsOf(cfg)[kid].items.filter(i => (i.days || ALL).indexOf(w) >= 0));
  }
  const hash = pin => { let h = 5381; const s = "todo:" + pin; for (let i = 0; i < s.length; i++) h = ((h << 5) + h + s.charCodeAt(i)) >>> 0; return h.toString(36); };
  const get = (k, d) => { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; } };
  const set = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} };
  function mergeChecks(a, b) { const o = Object.assign({}, a || {}); for (const k in (b || {})) if (!o[k] || (b[k].t || 0) > (o[k].t || 0)) o[k] = b[k]; return o; }

  // 서버가 없을 때(주소가 비었을 때) 같은 일을 이 기기 안에서 해 주는 흉내 서버
  const local = {
    cfg() { return get("todo-srv-cfg", { v: 0, kids: null, once: [], pin: "" }); },
    put(c) { c.v = Date.now(); set("todo-srv-cfg", c); return c; },
    sync(a) { const k = "todo-srv-" + a.kid + "-" + a.date; const m = mergeChecks(get(k, {}), a.checks); set(k, m);
      const h = get("todo-srv-hist", {}); h[a.date + "|" + a.kid] = { date: a.date, kid: a.kid, done: a.done, total: a.total }; set("todo-srv-hist", h);
      return { cfg: this.cfg(), checks: m }; },
    parent(a) { const h = get("todo-srv-hist", {}); const from = dayKey(-7);
      return { cfg: this.cfg(), today: { ujun: get("todo-srv-ujun-" + a.date, {}), yuju: get("todo-srv-yuju-" + a.date, {}) },
        hist: Object.keys(h).map(k => h[k]).filter(r => r.date >= from) }; },
    saveKids(a) { const c = this.cfg(); c.kids = a.kids; return this.put(c); },
    addOnce(a) { const c = this.cfg(); const old = dayKey(-7); c.once = (c.once || []).filter(o => o.date >= old);
      c.once.push({ id: Date.now().toString(36), kid: a.kid, date: a.date, t: a.t }); return this.put(c); },
    delOnce(a) { const c = this.cfg(); c.once = (c.once || []).filter(o => o.id !== a.id); return this.put(c); },
    setPin(a) { const c = this.cfg(); c.pin = a.pin; return this.put(c); }
  };
  async function call(fn, a) {
    if (!API) return local[fn](a || {});
    for (let i = 0; i < 3; i++) {
      try {
        const r = await fetch(API, { method: "POST", headers: { "Content-Type": "text/plain;charset=utf-8" }, body: JSON.stringify({ fn, a }) });
        const j = await r.json(); if (j.err) throw new Error(j.err); return j.r;
      } catch (e) { if (i === 2) throw e; await new Promise(r => setTimeout(r, 800 * (i + 1))); }
    }
  }
  const esc = s => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  window.TODO = { API, ALL, WD, DEF_KIDS, dayKey, dow, fmtDate, fmtShort, kidsOf, itemsFor, hash, get, set, mergeChecks, call, esc };
})();
