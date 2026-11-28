#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v58_report.py -- renders results/REPORT_AR_v58.md (v56 money math)
+ Stage-1 forensics tables + leverage preview on the best v58 arm."""
from __future__ import annotations
import json
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
WINS = ("W1", "W2", "OLD7", "MOD_Y1", "MOD_Y2")
COST = 0.001
BOOKS = {
    "B0": ("B0", lambda w: RES / f"trades_v37_B0_{w}.csv"),
    "V51": ("V51", lambda w: RES / "v51_engine" / f"v51_p1_knife__{w}__0.csv"),
    "m5_kz": ("m5_kz (بطل v52)", lambda w: RES / "v52_engine" / f"m5_kz__{w}__0.csv"),
    "s3_unfreeze": ("s3_unfreeze (مرشّح v55)", lambda w: RES / "v55_engine" / f"s3_unfreeze__{w}__0.csv"),
    "u1_stop_streak": ("u1_stop_streak (بطل تراكم v57)", lambda w: RES / "v57_engine" / f"u1_stop_streak__{w}__0.csv"),
}
ARMS = ["x1_lock_25r", "x2_s3_fast24", "x3_free_seat", "x4_p1_shield", "x5_full_option_spot"]
for m in ARMS:
    BOOKS[m] = (m, lambda w, m=m: RES / "v58_engine" / f"{m}__{w}__0.csv")
BASES = ("m5_kz", "s3_unfreeze", "u1_stop_streak")


def load(p):
    d = pd.read_csv(p)
    if not len(d):
        return d.assign(entry_time=pd.Series(dtype="datetime64[ns, UTC]"))
    d["entry_time"] = pd.to_datetime(d.entry_time, utc=True, format="mixed")
    return d.sort_values("entry_time").reset_index(drop=True)


def with_ret(p):
    d = load(p)
    if not len(d):
        d["ret"] = pd.Series(dtype=float); return d
    cash = 100.0; rets = []
    for n in d.net_pnl:
        rets.append(float(n) / cash if cash > 0 else 0.0); cash += float(n)
    d["ret"] = rets; return d


def allw(a):
    return pd.concat([with_ret(BOOKS[a][1](w)) for w in WINS], ignore_index=True).sort_values("entry_time").reset_index(drop=True)


def causal(d, slip_bps=2):
    if not len(d):
        return 0.0
    slip = slip_bps * 1e-4; cash0 = cash = 100.0
    for _, t in d.iterrows():
        scale = cash / cash0 if cash0 > 0 else 0.0
        net = float(t.net_pnl) * scale
        if str(t.exit_reason) != "END_OF_DATA":
            net -= slip * float(t.exit_price) * float(t.qty0) * (1 - COST) * scale
        cash += net; cash0 += float(t.net_pnl)
    return round(cash - 100.0, 2)


def true_compound(d):
    cap = 100.0
    for r in d.ret:
        cap *= (1 + float(r))
    return round(cap, 2)


def withdraw_plan(d):
    bal = 100.0; pocket = 0.0; rows = []
    d = d.assign(ym=d.entry_time.dt.strftime("%Y-%m"))
    for ym, g in d.groupby("ym", sort=True):
        start = bal
        for r in g.ret:
            bal *= (1 + float(r))
        profit = bal - start; wd = 0.0
        if profit > 0:
            wd = 0.5 * profit; bal -= wd; pocket += wd
        rows.append({"month": ym, "withdrawn": round(wd, 2), "pocket_cum": round(pocket, 2), "balance": round(bal, 2)})
    return rows, round(pocket, 2), round(bal, 2)


def stats(d):
    if not len(d):
        return dict(n=0, net=0.0, pf=0.0, wr=0.0, dd=0.0, mo="0/43", bw="0/86", wk="0/187", months={})
    w_, l_ = d[d.net_pnl > 0], d[d.net_pnl < 0]
    pf = w_.net_pnl.sum() / -l_.net_pnl.sum() if len(l_) else float("inf")
    eq = 100 + d.net_pnl.cumsum()
    dd = float(((eq.cummax() - eq) / eq.cummax()).max() * 100) if len(eq) else 0.0
    mo = d.assign(ym=d.entry_time.dt.strftime("%Y-%m")).groupby("ym").net_pnl.sum()
    bw = d.assign(bw=d.entry_time.dt.strftime("%Y-%m") + ["-H1" if x.day <= 15 else "-H2" for x in d.entry_time]).groupby("bw").net_pnl.sum()
    wk = d.assign(wk=d.entry_time.dt.strftime("%G-W%V")).groupby("wk").net_pnl.sum()
    return dict(n=len(d), net=round(float(d.net_pnl.sum()), 2), pf=round(float(pf), 3),
                wr=round(float((d.net_pnl > 0).mean() * 100), 1), dd=round(dd, 1),
                mo=f"{int((mo>0).sum())}/43", bw=f"{int((bw>0).sum())}/86", wk=f"{int((wk>0).sum())}/187",
                months={k: round(float(v), 2) for k, v in mo.items()})


def ready(a):
    return all(BOOKS[a][1](w).exists() for w in WINS)


def gate_ready(a):
    return all((RES / "v58_engine" / f"{a}__{w}__0.csv").exists() for w in ("W1", "MOD_Y2"))


def lev_table(book_df, title):
    import audit_v58_out_of_box as A58
    out = A58.lev_preview(book_df, title)
    rows = ["| الرافعة \\ رأس المال | متوسط الشهر $ | متوسط الشهر % | شهر رابح $ | صفقة رابحة $ | صفقة خاسرة $ | أسوأ سلسلة $ | أسوأ سلسلة % | MaxDD% | أسوأ صفقة % | أقصى حركة للستوب ×L % | الرصيد النهائي $ | تصفية |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for L in (1, 2, 3):
        for C in (100, 200, 300, 500):
            r = out[f"{L}x_{C}"]
            rows.append(f"| {L}x \\ ${C} | {r['avg_month_usd']:+.2f} | {r['avg_month_pct']:+.2f} | {r['avg_win_month_usd']:+.2f} | {r['avg_win_trade_usd']:+.2f} | {r['avg_loss_trade_usd']:+.2f} | {r['worst_streak_usd']:+.2f} | {r['worst_streak_pct']:.1f} | {r['maxdd_pct']} | {r['worst_trade_pct']} | {r['max_stop_move_pct_xL']} | {r['final_equity']:,.2f} | 0% |")
    return "\n".join(rows)


def main():
    s1 = json.loads((RES / "_v58_stage1.json").read_text()) if (RES / "_v58_stage1.json").exists() else {}
    full = [a for a in BOOKS if ready(a)]
    tot, per, c2, comp, plans = {}, {}, {}, {}, {}
    for a in full:
        d = allw(a)
        tot[a] = stats(d); per[a] = {w: stats(load(BOOKS[a][1](w))) for w in WINS}
        c2[a] = round(sum(causal(load(BOOKS[a][1](w))) for w in WINS), 2)
        comp[a] = true_compound(d); plans[a] = withdraw_plan(d)
    gate = {}
    for a in ARMS:
        if gate_ready(a):
            gate[a] = round(sum(stats(load(BOOKS[a][1](w)))["net"] for w in ("W1", "MOD_Y2")), 2)
    surv = [a for a in ARMS if a in full]
    L = []; A = L.append
    A("# تقرير v58 — ماكينة السبوت الحلال الفول أوبشن: قفل +2.5R/+3.0R، إنذار s3 بفك 24h، تحرير مقعد SOL/BTC، وتوسيع P1\n")
    A("**المجلد** `بوت الاستثمار/` فقط (`halal_spot/` و`نسخة_محفوظة_v55/` مجمّدان ونظيفان) · الأسس: `m5_kz` = ‎+502.40$ (تراكم حقيقي 1,906.23$)؛ `s3_unfreeze` = ‎+559.63$ (1,568.00$)؛ `u1_stop_streak` = ‎+524.91$ (1,940.65$ — بطل التراكم) · 100$ · مقعد واحد · خروج 100% · عملية واحدة · `V58_MODE=\"off\"` و`V57_MODE=\"off\"` افتراضياً (= m5_kz بتّياً). الحفظ النهائي: `نسخة_سبوت_فول_اوبشن_v58/`.\n")
    A("\n---\n## 1. التشريح (دفاتر محفوظة + إعادة تشغيل 5m حيث يلزم)\n")
    A("\n### جدول 1 — فضيحة الـ101: صفقات BREAKEVEN لمست ≥+2.5R ثم أغلقت $0.00\n")
    A("| الدفتر | BE الكلي | ≥+2.5R | ≥+2.8R | ≥+3.0R | ≥+3.5R | ≥+4.0R | وسيط أدنى R بعد +2.5R | % هبطت تحت +1.0R | ربح القفل الصلب الافتراضي $ |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|\n")
    for key, nm in (("t1_m5", "m5_kz"), ("t1_u1", "u1_stop_streak")):
        t = s1.get(key, {}); lv = t.get("levels", {}); bl = t.get("blown_BE", {})
        A(f"| {nm} | {t.get('be_n')} | {lv.get('2.5')} | {lv.get('2.8')} | {lv.get('3.0')} | {lv.get('3.5')} | {lv.get('4.0')} | {bl.get('min_r_after_25r_median')} | {bl.get('frac_dipped_below_1.0_after_25r')} | {bl.get('hypo_ratchet_extra_usd')} |")
    g = s1.get("t1_m5", {}).get("golden", {})
    A(f"\nمقارنة الذهبيات (m5_kz): وسيط أدنى R بعد اختراق +2.5R = **{g.get('min_r_after_25r_median')}R** (العُشر الأسوأ {g.get('min_r_after_25r_p10')}R) ولا تهبط تحت +1.0R إلا في {g.get('frac_dipped_below_1.0_after_25r')} من الحالات — بينما المنفوخة تهبط للصفر (وسيط 0.0R) في 93.5% منها. القفل الصلب (+1.0R عند 2.5R، +1.6R عند 3.0R) كان سيستعيد افتراضياً **+73.74$** في m5_kz و**+57.18$** في u1 خلال 43 شهراً — جائزة حقيقية لكنها ليست ثروة، والبوابة تحسم.\n")
    t2 = s1.get("t2", {})
    A("\n### جدول 2 — الـ435 ستوباً كاملاً ودرع P1 الموسّع\n")
    A(f"STOP_BLUE+EMERGENCY بخسارة فعلية = **{t2.get('n_stop')}**: منها mfe بين +0.30R و+0.80R (أبطلت شرط P1 القديم دون بلوغ +0.80R) = **{t2.get('mid_030_080')}**؛ mfe<0.30R = {t2.get('lt030')}؛ mfe≥0.80R = {t2.get('ge080')}. تطبيق P1 عند الشمعة 6 على كل من لم يبلغ +0.80R (للصفقات الحيّة عند الشمعة 6 فقط) كان سيطلق على {t2.get('p1_fired')} صفقة بنتيجة صافية **{t2.get('p1_saving_usd'):+.2f}$** — أي أن التوسيع ساكناً يكاد لا يساوي شيئاً (بل سالباً طفيفاً)؛ كلمته للبوابة عبر x4.\n")
    A("\n### جدول 3 — سرقة المقعد الوحيد حسب العملة\n")
    A("| العملة | صفقات m5 | ساعات مقعد m5 | صافي m5 $ | PF m5 | صافي u1 $ | PF u1 | سطحي u1 (d<0.35) $ | عميق u1 (d≥0.35) $ |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|\n")
    t3m, t3u = s1.get("t3_m5", {}), s1.get("t3_u1", {})
    for sym in sorted(t3m):
        m, u = t3m[sym], t3u.get(sym, {})
        A(f"| {sym} | {m['n']} | {m['seat_h']} | {m['net']:+.2f} | {m['pf']} | {u.get('net')} | {u.get('pf')} | {u.get('shallow_net')} | {u.get('deep_net')} |")
    A("\nفي m5_kz: ‏SOLUSDT ‏(165 صفقة، PF ‏1.006، +0.61$ فقط) وBTCUSDT ‏(88 صفقة، +9.30$) يسرقان المقعد من ADA/AVAX (PF ‏3.58/2.86). ملاحظة صادقة: الدخول العميق d≥0.35 نادر أصلاً (يحدث فقط أثناء تفعيل الدرع)، ففرض العمق الدائم على SOL/BTC (x3) يعني عملياً شبه-استبعادهما — البوابة تقرر.\n")
    A("\n### جدول 4 — معاينة الرافعة على دفتر m5_kz (حجم ثابت = الرافعة × رأس المال، عمولة فيوتشر 0.04%/جهة)\n")
    import audit_v58_out_of_box as A58
    m5df = A58.book("v52_engine", "m5_kz")
    A(lev_table(m5df, "m5_kz"))
    A("\nخطر التصفية لكل صفقة = 0% (أقصى حركة سعر حتى الستوب 8.51% ×3 = 25.5% من الهامش)، لكن انتبه: عند 3x أسوأ سلسلة خسائر = −105% من رأس المال بالحجم الثابت — أي إفلاس حسابي تراكمي رغم غياب تصفية الصفقة الواحدة. الرافعة لا تخلق حافة؛ تضخّم نفس المنحنى.\n")
    A("\n---\n## 2. بوابة 1: W1+MOD_Y2 عند 0bps (التأهل ≥ +110.00؛ m5 = +129.33، u1 = +117.51)\n")
    A("| الذراع | بوابة $ | الحكم |\n|---|---:|---|\n")
    for a, v in sorted(gate.items(), key=lambda x: -x[1]):
        A(f"| {a} | **{v:+.2f}** | {'**يتأهل**' if v >= 110.0 else 'مُقصاة'} |")
    A(f"\nالمتأهلون لإكمال الـ43 شهراً (من تجاوز +110، وإلا أفضل ذراعين): {', '.join(surv) if surv else '—'}.\n")
    A("\n---\n## 3. مصفوفة الـ43 شهراً (0bps و2bps السببي)\n")
    A("| الذراع | صفقات | 0bps $ | سببي 2bps $ | Δ عن m5 | Δ عن s3 | Δ عن u1 | للصفقة | WR% | PF | MaxDD% | شهر+ | نصف+ | أسبوع+ | تراكمي حقيقي $ | سحب للجيب $ | رصيد نهائي $ |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|\n")
    for a in full:
        s = tot[a]; _, pocket, bal = plans[a]
        A(f"| {BOOKS[a][0]} | {s['n']} | **{s['net']:+.2f}** | {c2[a]:+.2f} | {s['net']-tot['m5_kz']['net']:+.2f} | {s['net']-tot['s3_unfreeze']['net']:+.2f} | {s['net']-tot['u1_stop_streak']['net']:+.2f} | {s['net']/max(s['n'],1):+.3f} | {s['wr']} | {s['pf']} | {s['dd']} | {s['mo']} | {s['bw']} | {s['wk']} | {comp[a]:,.2f} | {pocket:,.2f} | {bal:,.2f} |")
    A("\n(MaxDD على منحنى الكتاب الكلي مرتباً زمنياً؛ التراكمي الحقيقي بنسب ret لكل صفقة دون تراكم مزدوج؛ خطة السحب: 50% من ربح كل شهر رابح للجيب و50% يبقى.)\n")
    A("\n---\n## 4. نافذةً بنافذة وشهراً بشهر\n")
    A("| الذراع | " + " | ".join(WINS) + " |\n|---|" + "---:|" * 5)
    for a in full:
        A(f"| {BOOKS[a][0]} | " + " | ".join(f"{per[a][w]['net']:+.2f} ({per[a][w]['n']})" for w in WINS) + " |")
    months = sorted(tot["B0"]["months"]) if "B0" in tot else []
    A("\n| الشهر | " + " | ".join(BOOKS[a][0] for a in full) + " |\n|---|" + "---:|" * len(full))
    for m in months:
        A(f"| {m} | " + " | ".join(f"{tot[a]['months'].get(m, 0):+.2f}" for a in full) + " |")
    focus = [a for a in ("m5_kz", "s3_unfreeze", "u1_stop_streak") + tuple(surv) if a in plans]
    A("\n### خطة السحب 50/50 شهراً بشهر (سحب الشهر / الجيب التراكمي / رصيد المحفظة)\n")
    A("| الشهر | " + " | ".join(BOOKS[a][0] for a in focus) + " |\n|---|" + "---|" * len(focus))
    rows_by = {a: {r["month"]: r for r in plans[a][0]} for a in focus}
    for m in months:
        A(f"| {m} | " + " | ".join(f"{rows_by[a][m]['withdrawn']:.2f} / {rows_by[a][m]['pocket_cum']:,.2f} / {rows_by[a][m]['balance']:,.2f}" if m in rows_by[a] else "—" for a in focus) + " |")
    ranked = sorted(surv, key=lambda a: -tot[a]["net"]) if surv else []
    if ranked:
        best = ranked[0]
        A(f"\n### معاينة الرافعة على أفضل ذراع v58 ‏({best})\n")
        bdf = A58.book("v58_engine", best)
        A(lev_table(bdf, best))
        A("\nنفس التحذير: تصفية الصفقة الواحدة 0% (الستوب يسبقها دائماً)، لكن 3x بالحجم الثابت قد يمحو الحساب تراكمياً في أسوأ سلسلة.\n")
    A("\n---\n## 5. الحكم الصادق والخطوة التالية\n")
    for a in ranked:
        beats_all = all(tot[a]["net"] > tot[b]["net"] and comp[a] > comp[b] for b in BASES)
        A(f"- `{a}`: {tot[a]['net']:+.2f}$ ({tot[a]['net']-tot['m5_kz']['net']:+.2f} عن m5، {tot[a]['net']-tot['s3_unfreeze']['net']:+.2f} عن s3، {tot[a]['net']-tot['u1_stop_streak']['net']:+.2f} عن u1)، {tot[a]['n']} صفقة، سببي ‏{c2[a]:+.2f}$، PF ‏{tot[a]['pf']}، تراكمي حقيقي ‏{comp[a]:,.2f}$. {'**تتفوق على الأسس الثلاثة في القياسين معاً — مرشّحة فول أوبشن للترقية بقرار المالك الصريح فقط**' if beats_all else 'لا تتفوق على الأسس الثلاثة في القياسين معاً — تُحفظ كذراع موثقة بلا ترقية.'}\n")
    knocked = [a for a in ARMS if a not in surv]
    if knocked:
        A(f"- مُقصاة عند البوابة 1 (< +110): {', '.join(knocked)}.\n")
    A("\n**القاعدة المعتمدة منذ v56:** لا تُعلن ذراع فائزة ولا تُرقّى إلا بتفوقها في مجموع النوافذ القياسي **وفي** التراكم المستمر الحقيقي معاً على الأسس الثلاثة (m5_kz وs3_unfreeze وu1_stop_streak). كل الأكواد `off` افتراضياً؛ البطل الرسمي m5_kz حتى قرار المالك. نسخة السبوت الفول أوبشن محفوظة في `نسخة_سبوت_فول_اوبشن_v58/` استعداداً لمشروع الفيوتشر القادم. OLD7 معروضة كما هي دائماً.\n")
    (RES / "REPORT_AR_v58.md").write_text("\n".join(L), encoding="utf-8")
    print("rendered", len(full), "full | gate:", gate)


if __name__ == "__main__":
    main()
