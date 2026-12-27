# -*- coding: utf-8 -*-
"""낚시 타이밍 앱의 공식 자료 받기 → official.json
쓰는 법: python fishing_official.py <지난 결과.json> <새 결과.json>   (인증키: 환경변수 DATA_GO_KR_KEY)
- 특보: 기상청 기상특보 조회서비스(지금 발효 중인 특보 글을 읽어 부산·거제만 고른다)
- 만조·간조: 국립해양조사원 조석예보(고, 저조), 없는 날짜만
- 낚시지수: 국립해양조사원 바다낚시지수(갯바위)
한 가지가 실패하면 그 자료만 지난 값을 그대로 두고, 받은 시각(at)도 그대로 둔다(앱이 오래된 것을 알 수 있게).
"""
import datetime as dt, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

KEY = urllib.parse.unquote(os.environ.get("DATA_GO_KR_KEY", "").strip().lstrip("\ufeff"))
BASE = "https://apis.data.go.kr/"
KST = dt.timezone(dt.timedelta(hours=9))
NOW = dt.datetime.now(KST)

# 앱 index.html 의 SPOTS(tide·fish·zone)와 이름을 맞춘다
TIDE = ["SO_0553", "SO_0581", "DT_0005", "DT_0063", "SO_0571", "DT_0029", "SO_0578", "SO_0552"]
FISH_PLACE = ["부산동부", "부산남부", "부산서부", "거제도"]
FISH_KIND = ["볼락", "감성돔", "벵에돔"]
# 특보 구역: (이름, 그 구역을 품은 큰 구역들)
SEA_UP = ["남해동부앞바다", "남해동부전해상", "남해앞바다", "남해전해상", "전해상"]
ZONES = {
    "busan": [("부산앞바다", SEA_UP), ("부산", ["부산광역시"])],
    "geojeE": [("거제시동부앞바다", SEA_UP), ("거제", ["경상남도", "경남"])],
    "geojeW": [("거제시동부앞바다", SEA_UP), ("경남중부남해앞바다", SEA_UP), ("거제", ["경상남도", "경남"])],
}


def call(path, wait=8, tries=6, **p):
    """성공하면 item 목록, 자료 없음이면 [], 실패하면 예외(키는 어디에도 찍지 않는다)"""
    url = BASE + path + "?" + urllib.parse.urlencode({"serviceKey": KEY, "pageNo": 1, **p})
    why = ""
    for n in range(tries):
        time.sleep(0.5 if n == 0 else 1.2)
        try:
            with urllib.request.urlopen(url, timeout=wait) as r:
                j = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            why = "HTTP %d" % e.code
            if e.code in (401, 403):
                break
            continue
        except Exception as e:  # 시간 초과·끊김·JSON 아님
            why = type(e).__name__
            continue
        j = j.get("response", j)
        code = str(j.get("header", {}).get("resultCode", ""))
        if code == "03":
            return []
        if code != "00":
            why = "결과코드 " + code
            continue
        it = ((j.get("body") or {}).get("items") or {})
        it = it.get("item", []) if isinstance(it, dict) else it
        return it if isinstance(it, list) else [it]
    raise RuntimeError(path.split("/")[-1] + " " + why)


# ---------- 특보 글 읽기 ----------
def split_top(s):
    out, dep, cur = [], 0, ""
    for ch in s:
        dep += (ch == "(") - (ch == ")")
        if ch == "," and dep == 0:
            out.append(cur); cur = ""
        else:
            cur += ch
    return [x.strip() for x in out + [cur] if x.strip()]


def covers(area_text, name, ups):
    """'남해동부앞바다(부산앞바다, 거제시동부앞바다), 부산' 같은 글에 name 이 들어 있나"""
    for tok in split_top(area_text):
        m = re.match(r"([^(]+)(?:\((.*)\))?\s*$", tok, re.S)
        if not m:
            continue
        base, inner = m.group(1).strip(), m.group(2)
        if base == name:
            return True  # 부산(부산동부)처럼 일부만이어도 안전하게 있는 것으로 본다
        if base in ups:
            if not inner:
                return True
            if "제외" in inner:
                if name not in [x.strip() for x in inner.replace("제외", "").split(",")]:
                    return True
            elif any(x.strip().startswith(name) for x in inner.split(",")):
                return True
    return False


def read_lines(text):
    """'o 풍랑주의보 : …' 줄들 → [(머리, 구역 글)]. 한 항목이 여러 줄로 나뉘어도 이어 붙인다."""
    out = []
    for part in re.split(r"(?:^|\n)\s*[oㅇ○]\s+", "\n" + (text or "").replace("\r", "")):
        if ":" in part:
            h, a = part.split(":", 1)
            out.append((h.strip(), re.split(r"\n\s*\(\d+\)", a)[0].replace("\n", " ").strip()))
    return out


def iso(v):
    v = str(v)
    return "%s-%s-%sT%s:%s" % (v[:4], v[4:6], v[6:8], v[8:10], v[10:12]) if re.fullmatch(r"\d{12}", v) else None


KIND = {1: "강풍", 2: "호우", 3: "한파", 4: "건조", 5: "폭풍해일", 6: "풍랑", 7: "태풍", 8: "대설", 9: "황사", 12: "폭염"}


def warn_zones(status, hist, now_iso=None):
    """status: getPwnStatus 한 건, hist: getPwnCd 최근 목록(시작·해제 시각 찾기용)"""
    res, now_iso = {}, now_iso or NOW.strftime("%Y-%m-%dT%H:%M")
    now_l = read_lines(status.get("t6"))
    pre_l = []
    for blk in re.split(r"\(\d+\)\s*", (status.get("t7") or "").replace("\r", "")):
        kind = blk.strip().split("\n")[0].replace("예비특보", "").strip()
        pre_l += [(kind, h, a) for h, a in read_lines(blk)]
    for zid, zs in ZONES.items():
        now, pre = [], []
        for name, ups in zs:
            for h, a in now_l:
                if covers(a, name, ups) and not any(w["name"] == h and w["zone"] == name for w in now):
                    st = [iso(x.get("startTime")) for x in hist
                          if x.get("areaName") == name and h.startswith(KIND.get(x.get("warnVar"), "?")) and str(x.get("command")) == "1"]
                    now.append({"name": h, "zone": name, "from": max([s for s in st if s] or [None], key=lambda s: s or "")})
            for x in hist:  # 해제 발표는 났지만 해제 시각이 아직 안 된 특보는 그때까지 살려 둔다
                end, k = iso(x.get("endTime")), KIND.get(x.get("warnVar"))
                if x.get("areaName") == name and str(x.get("command")) == "2" and k and end and end > now_iso \
                        and iso(x.get("tmFc")) <= now_iso and not any(w["name"].startswith(k) and w["zone"] == name for w in now):
                    now.append({"name": k + ("경보" if x.get("warnStress") == 1 else "주의보"), "zone": name, "from": None, "until": end})
            for kind, h, a in pre_l:
                if covers(a, name, ups) and not any(w["name"] == kind for w in pre):
                    pre.append({"name": kind, "when": re.sub(r"\(.*?\)", "", h).strip(), "zone": name})
        res[zid] = {"now": now, "pre": pre}
    return res


def get_warn():
    st = call("1360000/WthrWrnInfoService/getPwnStatus", dataType="JSON", numOfRows=1)
    if not st or not st[0].get("t6"):
        raise RuntimeError("특보 현황이 비어 있음")
    try:
        hist = call("1360000/WthrWrnInfoService/getPwnCd", dataType="JSON", numOfRows=999,
                    fromTmFc=(NOW - dt.timedelta(days=6)).strftime("%Y%m%d"), toTmFc=NOW.strftime("%Y%m%d"))
    except RuntimeError:
        hist = []  # 시작 시각만 못 적는다
    return {"at": NOW.isoformat(timespec="minutes"), "issued": iso(st[0].get("tmFc")), "zones": warn_zones(st[0], hist)}


# ---------- 만조·간조, 낚시지수 ----------
def get_tide(prev, budget=60, budget_near=300):
    """이미 받은 날은 두고 없는 날만 받는다(예측 시각은 바뀌지 않는다). 시간이 모자라면 다음 번에 이어 받는다.
    서버가 가끔 멈추므로 막힌 칸은 뒤로 돌려 다른 칸부터 받는다. 오늘부터 사흘 안이 비어 있으면 더 오래 받는다."""
    old, t0 = (prev or {}).get("st") or {}, time.time()
    days = [str(NOW.date() + dt.timedelta(days=i)) for i in range(-1, 11)]
    out = {c: {"name": (old.get(c) or {}).get("name", ""), "list": [r for r in (old.get(c) or {}).get("list", []) if r[0][:10] in days]} for c in TIDE}
    near = days[1:4]
    todo = [(d, c, 0) for d in near + days[:1] + days[4:] for c in TIDE if not any(r[0][:10] == d for r in out[c]["list"])]
    miss, end = [], t0 + budget
    while todo:
        now = time.time()
        if any(d in near for d, _, _ in todo):
            end = max(end, now + budget)  # 가까운 날을 다 채운 뒤에 먼 날 몫의 시간을 준다
            if now - t0 > budget_near:
                break
        elif now > end:
            break
        d, c, n = todo.pop(0)
        try:
            for x in call("1192136/tideFcstHghLw/GetTideFcstHghLwApiService", 3, 1, type="json", numOfRows=10, obsCode=c, reqDate=d.replace("-", "")):
                v = list(x.values())  # 지점명, 경도, 위도, 예측일시, 예측조위값, 극치구분
                out[c]["name"] = v[0]
                out[c]["list"].append([str(v[3]).replace(" ", "T")[:16], 1 if str(v[5]) in ("1", "3") else 0])
        except RuntimeError:
            if n < 9:
                todo.insert(min(8, len(todo)), (d, c, n + 1))
            else:
                miss.append((d, c, n))
    for c in TIDE:
        out[c]["list"].sort()
    miss += todo
    print("만조·간조 못 받은 칸", len(miss), "/ 그 가운데 오늘부터 사흘", sum(d in near for d, _, _ in miss), "/ 걸린 초", round(time.time() - t0))
    if not any(v["list"] for v in out.values()):
        raise RuntimeError("만조·간조가 모두 비어 있음")
    return {"at": NOW.isoformat(timespec="minutes"), "st": out}


def get_fish(prev):
    out, yday = {}, str(NOW.date() - dt.timedelta(days=1))
    for p in FISH_PLACE:
        rows = call("1192136/fcstFishingv2/GetFcstFishingApiServicev2", 5, type="json", numOfRows=300, gubun="갯바위",
                    reqDate=NOW.strftime("%Y%m%d"), placeName=p)
        d = {}
        for x in rows:
            if x.get("seafsPstnNm") == p and x.get("seafsTgfshNm") in FISH_KIND and x.get("totalIndex"):
                d.setdefault(x["seafsTgfshNm"], {}).setdefault(x["predcYmd"], {})[x["predcNoonSeCd"]] = x["totalIndex"]
        if not d:
            raise RuntimeError(p + " 낚시지수가 비어 있음")
        for k, days in (((prev or {}).get("place") or {}).get(p) or {}).items():  # 자정 넘어 밤낚시 중에도 어제 값이 보이게
            if k in d and yday in days:
                d[k].setdefault(yday, days[yday])
        out[p] = d
    return {"at": NOW.isoformat(timespec="minutes"), "place": out}


def main(prev_path, out_path):
    try:
        prev = json.load(open(prev_path, encoding="utf-8")) if os.path.exists(prev_path) else {}
    except ValueError:
        print("::error::지난 자료가 깨져 있어 덮지 않고 멈춤"); return 1
    if not KEY:
        print("인증키(DATA_GO_KR_KEY)가 아직 없습니다. 아무것도 쓰지 않습니다."); return 0
    res, bad = {}, 0
    for k, f in (("warn", get_warn), ("fish", lambda: get_fish(prev.get("fish"))), ("tide", lambda: get_tide(prev.get("tide")))):
        try:
            res[k] = f(); print(k, "받음")
        except Exception as e:
            bad += 1; res[k] = prev.get(k); print("::warning::%s 실패(%s) — 지난 값 유지" % (k, e if isinstance(e, RuntimeError) else type(e).__name__))
    json.dump(res, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    return 1 if bad == 3 else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
