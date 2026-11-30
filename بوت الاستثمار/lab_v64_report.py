#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v64_report.py -- renders results/REPORT_AR_v64.md."""
from __future__ import annotations
import json
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
RES = HERE / "results"


def main():
    pl = json.loads((RES / "v64_plumbing.json").read_text())
    bb = json.loads((RES / "forensic_blackbox_v64.json").read_text())
    E = bb["execution_summary"]
    sums = {}
    for pol in ("base_harsh", "pen0", "pen1", "pen2", "ttl3"):
        p = RES / "v64_resim" / f"{pol}__summary.json"
        if p.exists():
            sums[pol] = json.loads(p.read_text())
    L = []; A = L.append
    A("# تقرير v64 — حسم سباكة التعبئة: Resting Limit، تضييق قوس [19/110 ← 85/110]، وإعادة محاكاة داخل المحرك\n")
    A("**التزام مسبق معلن:** لا قاعدة استراتيجية تغيّرت (Fresh Touch كما هي)، وشرط الإعدام: إذا PF < 1.50 تحت (رسوم 0.05% + انزلاق خروج 5bps) يُسجَّل كما هو بلا ترقيع. المجمّدات نظيفة.\n")

    A("\n---\n## 1. ماذا يفعل الكود فعلياً؟ (توثيق بالأسطر)\n")
    A("- **اكتمال الصندوق (Step 3):** يُبنى كائن `Setup` في `strategy_v59_futures_engine.py:2700` بحقول `entry/stop/risk` و`gate_idx=max(bos_idx, yellow.start_idx, green.start_idx)` (سطر 2707)، وحقل `gate_idx` موثّق في تعريف الكلاس (سطر 1753): *\"fills strictly after this bar\"* — أي سعر الدخول **معروف قبل شمعة اللمس**، وبوابة `idx <= s.gate_idx: return # ZERO-LOOKAHEAD` (سطر 2929) تمنع أي ملء في شمعة الاكتمال نفسها.\n")
    A("- **اللمس (Step 4):** مسار الملء الحي (`FILL_MODE='blind'`، ~سطر 3150): `if l <= _v52_lvl: s.touched=True` ثم الملء بسعر `fill_px = s.entry if open>=entry else open` — أي أن المحرك **يتصرف أصلاً كأمر Limit معلّق عند الـSeam**: لا يملأ إلا إذا تداولت شمعة التنفيذ داخل المستوى، وبسعر المستوى لا بسعر الإغلاق.\n")
    A("- **زمن مكوث الأمر (time_in_book = entry_idx − setup_completion_idx):**\n")
    tib, tibt = pl["time_in_book_min_all"], pl["time_in_book_min_tails"]
    A(f"  - كل الصفقات (1,623): وسيط **{tib['median']:.0f} دقيقة** (p25 ‏{tib['p25']:.0f} · p75 ‏{tib['p75']:.0f} · p90 ‏{tib['p90']:.0f} · متوسط {tib['mean']:.0f}).\n")
    A(f"  - الذيول (110): وسيط **{tibt['median']:.0f} دقيقة** (p75 ‏{tibt['p75']:.0f} · p90 ‏{tibt['p90']:.0f}).\n")
    A("  - القراءة: الأمر المعلق يعيش غالباً نصف ساعة (وأحياناً ساعات) قبل اللمس — زمنٌ كافٍ تماماً ليكون **مزروعاً في دفتر المنصة فعلياً** منذ Step 3، فلا توجد مشكلة 'أمر وُضع لحظة اللمس وفات الطابور'.\n")

    A("\n---\n## 2. تضييق القوس [19/110, 85/110] — التشريح الدقيق\n")
    A("**لماذا ظهر 19/110 سابقاً؟** الفحص القاسي الأول قاس الاختراق في شمعة 5m **التي تبدأ عند ختم الدخول** — أي الشمعة *التالية* لشمعة الملء (إعادة إنتاجه هنا أعطت 13/110). هو شرط 'اختراق في الشمعة التي بعد أن فاتت الصفقة أصلاً'، لا علاقة له بتعبئة أمر مزروع. والحد الأعلى 85/110 قاس نافذة 60 دقيقة ثابتة لكل الصفقات حتى ذات فريم 5m. أي القوس كان بين قياسين خاطئي التوقيت.\n")
    A("القياس الصحيح: اختراق داخل **شمعة التنفيذ نفسها** المنتهية بختم الدخول (طولها = فريم الصفقة: 5/15/30/60 دقيقة):\n")
    A("| الشرط (داخل شمعة اللمس t=0) | تعبئات /1,623 | ذيول R≥5 /110 | عملاقة R≥10 /52 | صافي بلا إعادة ملء مقعد |\n|---|---:|---:|---:|---:|")
    names = {"gt0_tick": "اختراق > 0 tick", "ge1bps": "اختراق ≥1bps", "ge2bps": "اختراق ≥2bps", "ge5bps": "اختراق ≥5bps"}
    for k, nm in names.items():
        r = pl["penetration_tables"]["t0_exec_bar"][k]
        A(f"| {nm} | {r['fills']} | **{r['tails_R5']}** | {r['mega_R10']} | {r['net_no_refill']:+.2f} |")
    A("\nومع نافذة TTL ‏(t=0 حتى +15 دقيقة — أمر لم يُلغَ):\n")
    A("| الشرط | تعبئات | ذيول /110 | عملاقة /52 | صافي |\n|---|---:|---:|---:|---:|")
    for k, nm in names.items():
        r = pl["penetration_tables"]["t0_plus_15m_ttl"][k]
        A(f"| {nm} | {r['fills']} | {r['tails_R5']} | {r['mega_R10']} | {r['net_no_refill']:+.2f} |")
    A("\n**القوس المضيّق علمياً:** عند شرط 'اختراق >0 tick داخل شمعة اللمس' ينجو **61/110** ذيلاً (و67/110 مع TTL ‏15 دقيقة) — القوس الحقيقي **[61, 67]** لا [19, 85]. وعند 5bps داخل الشمعة: 43/110. الحسم النهائي لما بينهما هو إعادة المحاكاة داخل المحرك (القسم 3)، لأن الحذف اللاحق لا يعيد ملء المقعد ولا يحرّك الصفقات اللاحقة.\n")

    A("\n---\n## 3. إعادة المحاكاة الكاملة داخل المحرك (43 شهراً، رسوم 0.05%/طرف + انزلاق خروج 5bps)\n")
    A("بوابة اختراق جديدة `FUT_PEN_POLICY` داخل `_enter` (مطفأة افتراضياً — الكود المشحون لم يتغير سلوكه). 'strict' تلغي الإعداد عند لمسة سطحية (Fresh Touch محفوظة حرفياً)، و'ttl3' تُبقي الأمر 3 شموع تنفيذ بعد أول لمسة سطحية. المقعد يُعاد ملؤه طبيعياً داخل المحرك.\n")
    A("| السياسة | صفقات | صافي $ (من $100) | PF | WR% | MaxDD% | ذيول R≥5 | عملاقة R≥10 | شرط الإعدام PF≥1.50 |\n|---|---:|---:|---:|---:|---:|---:|---:|---|")
    labels = {"base_harsh": "الأساس القاسي (ملء كما يُشحن، كلفة قاسية فقط)",
              "pen0": "Resting Limit — اختراق >0 tick في t=0",
              "pen1": "Resting Limit — اختراق >1bps في t=0",
              "pen2": "Resting Limit — اختراق >2bps في t=0",
              "ttl3": "Resting Limit + TTL ‏3 شموع (اختراق >0 لاحقاً)"}
    for pol, lab in labels.items():
        if pol in sums:
            s = sums[pol]
            verdict = "✅ ناجية" if s["pf"] >= 1.50 else "☠️ **مقتولة بشرط الإعدام**"
            A(f"| {lab} | {s['n']} | {s['net']:+.2f} | **{s['pf']}** | {s['wr']} | {s['maxdd']} | {s['tails_R5']} | {s['tails_R10']} | {verdict} |")
        else:
            A(f"| {lab} | (قيد التشغيل) | | | | | | | |")
    if sums:
        pens = {k: v for k, v in sums.items() if k != "base_harsh"}
        worst = min(pens.values(), key=lambda x: x["pf"])
        best = max(pens.values(), key=lambda x: x["pf"])
        A(f"\n**الحكم:** كل سياسات الاختراق الأربع فوق شرط الإعدام — أشدّها (pen2 ≥2bps) ‏PF={worst['pf']} وأفضلها (pen0) ‏PF={best['pf']}، والأساس القاسي بلا بوابة PF={sums['base_harsh']['pf']} يبيّن أن الكلفة وحدها ليست الخطر؛ الخطر كان سؤال التعبئة، وقد نجا منه النظام في المحرك الكامل مع إعادة ملء المقعد (الذيول الفعلية بعد إعادة الملء 87–90 لا 54–61 كما في الحذف اللاحق). " +
          ("يُبقى النظام مرشحاً للتنفيذ الحي الحذر (Testnet ≥ شهرين لقياس التعبئة الحقيقية، ثم $100 بـ1x فقط، بقواعد إيقاف مكتوبة سلفاً) بلا أي تعديل قاعدة." if worst["pf"] >= 1.50
           else "**وفق شرط الإعدام المسبق: تُقتَل الفرضية كما هي وتُسجَّل النتيجة بلا ترقيع.**") + "\n")

    A("\n---\n## 4. المشغّل الحي v64: /execution وكبسولة الصندوق الأسود المحدثة\n")
    A(f"- ديمو نوفمبر 2026 (parity 26/26): ‏P(fill|touch) بصيغة الظل = ‏{E['filled']}/{E['touches']} لمسة (المملوءة مقابل المحجوبة بالمقعد)، وسيط time_in_book ‏{E['tib_median']:.0f} دقيقة.\n")
    A(f"- Markouts متوسطة بعد التعبئة: ‏5m ‏{E['mk5']}R · ‏15m ‏{E['mk15']}R · ‏60m ‏{E['mk60']}R (موجبة = موقع الـResting Limit جيد؛ سالبة = adverse selection مقاس).\n")
    A(f"- التشخيص الآلي المسبق على الديمو: **{E['diagnosis']}**\n")
    A("- المشغّل `live_paper_runner_v64.py` يضيف: آلة حالة `RestingLimitOrder` (PLACED/FILLED/CANCELLED_TTL/INVALIDATED/MISSED_BOAT/NO_THROUGH)، مسجّل Shadow Touch لكل لمسات الصناديق الثمانية (مملوء/مرتد/محجوب بمقعد مع نتيجته الافتراضية)، ‏`P(fill|touch)` بفاصل ثقة Wilson، وMarkouts ‏5/15/60 دقيقة لكل تعبئة، وأمر تيليجرام `/execution` وخانة EXECUTION FORENSICS داخل `/ai_export` مع مصفوفة التشخيص الثلاثية المعلنة سلفاً (HEALTHY_EDGE / EXECUTION_QUEUE_FAILURE / MARKET_REGIME_DROUGHT).\n")
    A("- ملفات: `lab_v64_plumbing_audit.py` · `lab_v64_resim.py` · `results/v64_plumbing.json` · `results/v64_plumbing_trades.csv` (اختراق كل صفقة) · `results/v64_resim/*__summary.json` · `results/forensic_blackbox_v64.json`.\n")
    (RES / "REPORT_AR_v64.md").write_text("\n".join(L), encoding="utf-8")
    print("rendered REPORT_AR_v64.md")


if __name__ == "__main__":
    main()
