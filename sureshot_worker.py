import time, datetime, gc, requests

SUPABASE_URL = "https://bojumqxqltartxjejfkm.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImJvanVtcXhxbHRhcnR4amVqZmttIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc3MzM4NDQyNCwiZXhwIjoyMDg4OTYwNDI0fQ.CdogoavFizm-1Z4A-UcmxI_wSk98ykwYkg2c9LDK9uQ"
ODDS_API_KEY = "f0b87b5961df60d974a8e5a39e0e20a9845c382d0402bca42397aef9fa9930b9"

BOOKMAKERS = [
    "Bet365", "1xbet", "Unibet", "Betfair Exchange", "Stake",
    "Betano", "Sbobet", "SingBet", "William Hill", "10BET",
    "12bet", "1Win", "8Xbet", "BC.Game", "Betsson",
    "Betway", "Bluechip", "Bwin", "ComeOn", "Coolbet",
    "Crown", "DafaBet", "LeoVegas", "M88", "Marathonbet",
    "NetBet", "Nextbet", "Novibet", "RajBet", "Vbet"
]
BM_PARAM = ",".join(BOOKMAKERS)

HEADERS_SB = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json",
    "Prefer": "resolution=merge-duplicates,return=minimal"
}

TG_TOKEN = "9053568211:AAEtrp4MnyJHywhfEuyCUAoO_Pb_Cpfjfuo"
TG_CHAT = "-1001713328273"
TG_STATE_FILE = "/root/sent_tg.txt"

try:
    with open(TG_STATE_FILE, "r") as f:
        SENT_TG = set(l.strip() for l in f if l.strip())
except Exception:
    SENT_TG = set()

EVENT_CACHE = {}

def get_event_meta(eid):
    eid = str(eid)
    if eid in EVENT_CACHE:
        return EVENT_CACHE[eid]
    try:
        r = requests.get(f"https://api.odds-api.io/v3/events/{eid}", params={"apiKey": ODDS_API_KEY}, timeout=10)
        if r.status_code == 200:
            d = r.json()
            sp, lg = d.get("sport") or {}, d.get("league") or {}
            sport = (sp.get("name") if isinstance(sp, dict) else str(sp or "SPORTS")).upper()
            league = lg.get("name") if isinstance(lg, dict) else str(lg or sport)
            meta = {
                "sport": sport,
                "league": league,
                "match": f"{d.get('home') or 'Home'} vs {d.get('away') or 'Away'}",
                "starts_at": d.get("date") or d.get("startsAt") or datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "is_live": str(d.get("status", "")).lower() in ("live", "in_play", "inplay", "started")
            }
            if len(EVENT_CACHE) > 2500:
                EVENT_CACHE.clear()
            EVENT_CACHE[eid] = meta
            return meta
    except Exception:
        pass
    return None

def parse_href_info(legs, eid):
    match, sport = f"Match #{eid}", "SPORTS"
    for lg in legs:
        href = lg.get("href", "")
        for s in ["football","soccer","basketball","tennis","cricket","baseball","ice-hockey","american-football","volleyball","handball","table-tennis","esports","mma","boxing","rugby","darts","snooker","badminton"]:
            if f"/{s}/" in href.lower():
                sport = s.replace("-", " ").upper()
                break
        for p in reversed([x for x in href.split("/") if x]):
            if "-" in p and not p.isdigit() and len(p) > 5:
                match = p.replace("-", " ").title()
                break
    return sport, match

def push_tg_free(items):
    sent = 0
    for it in items:
        if sent >= 2:
            break
        pv = float(it.get("profit_percent", "0").replace("%", ""))
        uid = it.get("id", "")
        if 1.00 <= pv <= 2.00 and uid not in SENT_TG:
            lgs = it.get("legs", [])
            mn = lgs[0].get("event", "Live Match") if lgs else "Live Match"
            mk = lgs[0].get("market", "Main") if lgs else "Main"
            lt = "\n".join([f"• <b>{x.get('bookmaker','')}</b> - {x.get('side','')} @ <b>{x.get('odds','-')}</b>" for x in lgs])
            msg = (
                f"🔥 <b>SURESHOT FREE LIVE ARBITRAGE (1%-2%)</b> 🔥\n\n"
                f"🏆 <b>Sport:</b> {it.get('sport','')} ({it.get('league','')})\n"
                f"⚽ <b>Match:</b> {mn}\n"
                f"📊 <b>Market:</b> {mk}\n"
                f"📈 <b>Guaranteed Profit:</b> +{pv:.2f}%\n\n"
                f"🏛 <b>Bookmakers &amp; Odds:</b>\n{lt}\n\n"
                f"🚀 <b>Unlock Unlimited % Alerts:</b> https://sureshotworld.com"
            )
            try:
                requests.post(
                    f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage",
                    json={"chat_id": TG_CHAT, "text": msg, "parse_mode": "HTML", "disable_web_page_preview": True},
                    timeout=10
                )
                SENT_TG.add(uid)
                with open(TG_STATE_FILE, "a") as sf:
                    sf.write(uid + "\n")
                sent += 1
            except Exception as e:
                print("TG:", e, flush=True)

def post_chunks(tbl, rows):
    for i in range(0, len(rows), 300):
        r = requests.post(f"{SUPABASE_URL}/rest/v1/{tbl}", headers=HEADERS_SB, json=rows[i:i+300], timeout=20)
        if r.status_code not in (200, 201, 204):
            print(tbl, r.status_code, r.text[:100], flush=True)

bm_idx = 0
while True:
    try:
        now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
        r = requests.get(
            "https://api.odds-api.io/v3/arbitrage-bets",
            params={"apiKey": ODDS_API_KEY, "bookmakers": BM_PARAM, "limit": 10000},
            timeout=25
        )
        raw = r.json() if r.status_code == 200 else []
        if isinstance(raw, dict):
            raw = raw.get("data", [])
        arbs, mf = [], 0
        for it in raw:
            pct = round(float(it.get("profitMargin", 0)), 2)
            if pct < 1.0:
                continue
            eid, rl = it.get("eventId", ""), it.get("legs", [])
            if len(rl) < 2:
                continue
            meta = EVENT_CACHE.get(str(eid))
            if not meta and mf < 40:
                meta = get_event_meta(eid)
                mf += 1
            sh, mh = parse_href_info(rl, eid)
            sp = meta["sport"] if meta else sh
            lg_n = meta["league"] if meta else sp
            mt = meta["match"] if meta else mh
            mo = it.get("market") or {}
            mn = mo.get("name", "Main") if isinstance(mo, dict) else str(mo)
            hdp = mo.get("hdp") if isinstance(mo, dict) else None
            ml = f"{mn} ({hdp})" if hdp is not None else mn
            legs = [
                {
                    "bookmaker": x.get("bookmaker", ""),
                    "event": mt,
                    "market": ml,
                    "odds": round(float(x.get("odds", 1.0)), 3),
                    "side": str(x.get("side", "")).upper(),
                    "href": x.get("href", "")
                }
                for x in rl
            ]
            arbs.append({
                "id": f"oio_{it.get('id', eid)}"[:120],
                "sport": sp,
                "league": lg_n,
                "profit_percent": f"{pct:.2f}%",
                "legs": legs,
                "is_live": meta["is_live"] if meta else False,
                "starts_at": meta["starts_at"] if meta else now_iso,
                "updated_at": now_iso,
                "_p": pct
            })
        arbs.sort(key=lambda x: x["_p"], reverse=True)
        for x in arbs:
            del x["_p"]
        print(f"Scanned -> Found {len(arbs)} surebets (1% to Unlimited)", flush=True)
        if arbs:
            post_chunks("live_surebets", arbs)
            push_tg_free(arbs)

        evs = []
        for bm in [BOOKMAKERS[(bm_idx + k) % len(BOOKMAKERS)] for k in range(5)]:
            rv = requests.get("https://api.odds-api.io/v3/value-bets", params={"apiKey": ODDS_API_KEY, "bookmaker": bm}, timeout=15)
            if rv.status_code == 200 and isinstance(rv.json(), list):
                for v in rv.json():
                    er = float(v.get("expectedValue", 0))
                    ep = round(er - 100.0 if er > 100 else er, 2)
                    if ep < 1.0:
                        continue
                    eid = v.get("eventId", "")
                    meta = EVENT_CACHE.get(str(eid))
                    sh, mh = parse_href_info([v], eid)
                    sd = str(v.get("betSide", "home")).lower()
                    ov = float((v.get("bookmakerOdds") or {}).get(sd, 0))
                    if ov <= 1.0:
                        continue
                    mo = v.get("market") or {}
                    mn = mo.get("name", "ML") if isinstance(mo, dict) else str(mo)
                    evs.append({
                        "id": f"oio_ev_{v.get('id', eid)}"[:120],
                        "sport": meta["sport"] if meta else sh,
                        "league": meta["league"] if meta else sh,
                        "match": meta["match"] if meta else mh,
                        "market": mn,
                        "side": sd.upper(),
                        "bookmaker": bm,
                        "odds": round(ov, 3),
                        "ev_percent": f"{ep:.2f}%",
                        "is_live": meta["is_live"] if meta else False,
                        "starts_at": meta["starts_at"] if meta else now_iso,
                        "updated_at": now_iso,
                        "_p": ep
                    })
        bm_idx = (bm_idx + 5) % len(BOOKMAKERS)
        evs.sort(key=lambda x: x["_p"], reverse=True)
        for x in evs:
            del x["_p"]
        if evs:
            post_chunks("ev_bets", evs)
            print(f"Extra +EV: {len(evs)}", flush=True)
        del arbs, evs, raw
        gc.collect()
    except Exception as e:
        print("Err:", e, flush=True)
    time.sleep(30)
