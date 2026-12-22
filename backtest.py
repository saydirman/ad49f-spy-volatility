"""AD49F historical simulation. Python 3.9+."""
import csv
import math
import statistics as st
import sys
from datetime import date
from pathlib import Path

PROJECT = Path(__file__).resolve().parent
ROOT = PROJECT / 'results'
DEV, TEST = '2005-2019', '2020-2025'
DYN, HOLD, BAL, MATCH = 'Dinamik', 'SPY', '60/40', 'Eşleşmiş'
notes = []


def load(path):
    prices = {}
    with open(path, encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        for col in ('date', 'SPY', 'IEF'):
            if reader.fieldnames.count(col) != 1:
                raise ValueError(col)
        for row in reader:
            try:
                d = date.fromisoformat(row['date'])
            except (ValueError, TypeError):
                raise ValueError(f"Satır {reader.line_num} date {row['date']}")
            if d in prices:
                raise ValueError(f'{d} date tekrarlı')
            pair = []
            for k in ('SPY', 'IEF'):
                try:
                    p = float(row[k])
                    if not math.isfinite(p) or p <= 0:
                        raise ValueError()
                except (ValueError, TypeError):
                    raise ValueError(f'{d} {k} geçersiz {row[k]!r}')
                pair.append(p)
            prices[d] = tuple(pair)
    dates = sorted(prices)
    notes.append(f'{dates[0]} – {dates[-1]}, {len(dates)} kayıt. Tekrar ve hatalı fiyat yok.')
    for y in range(2004, 2027):
        notes.append(f'{y} | {sum(d.year == y for d in dates)}')
    return dates, prices


def signals(ds, px):
    out = {}
    for i, d in enumerate(ds[:-1]):
        if d.month == ds[i+1].month:
            continue
        if i < 20:
            notes.append(f'{d} yetersiz geçmiş')
            continue
        r = [px[ds[j]][0]/px[ds[j-1]][0]-1 for j in range(i-19, i+1)]
        vol = st.stdev(r)*math.sqrt(252)
        out[ds[i+1]] = (d, vol, min(1, .10/vol) if vol else 1)
    return out


def check(ok, message):
    if not ok:
        raise ArithmeticError(message)
    notes.append('GEÇTİ | ' + message)


def simulate(period, name, bp, ds, px, sig, fixed=None):
    start, end = map(int, period.split('-'))
    days = [d for d in ds if start <= d.year <= end]
    base = max(d for d in ds if d.year < start)
    meta = dict(period=period, strategy=name, bp=bp)
    cash = prev = peak = 10000.
    a = b = dd = 0.
    daily = [dict(**meta, date=base, nav=cash, daily_return='', spy_weight=0)]
    trades = []
    rate = bp/10000
    for i, d in enumerate(days):
        p, q = px[d]
        x, y = a*p, b*q
        pre = x+y+cash
        if d in sig and (name != HOLD or i == 0):
            s, vol, w = sig[d]
            if name != DYN:
                w = {HOLD: 1., BAL: .6, MATCH: fixed}[name]
            # Fixed point contraction with Lipschitz constant <= 0.005.
            v = pre
            for _ in range(12):
                v = pre-rate*(abs(w*v-x)+abs((1-w)*v-y))
            dx, dy = w*v-x, (1-w)*v-y
            buy = max(dx, 0)+max(dy, 0)
            sell = max(-dx, 0)+max(-dy, 0)
            cost = rate*(buy+sell)
            residual = cash+sell-buy-cost
            if abs(residual) > 1e-8 or not 0 <= w <= 1:
                raise ArithmeticError(d)
            a, b, cash = w*v/p, (1-w)*v/q, 0.
            trades.append(dict(**meta, signal_date=s, trade_date=d, sigma=vol,
                target_spy=w, pre_spy=x/pre, pre_ief=y/pre, pre_nav=pre,
                spy_order=dx, ief_order=dy, buy=buy, sell=sell, cost=cost,
                commission=cost/2, slippage=cost/2, post_nav=v, cash_error=residual))
        if i == 0 and not trades:
            raise ValueError(f'{d} ilk sinyal yok')
        nav = a*p+b*q+cash
        peak = max(peak, nav)
        dd = min(dd, nav/peak-1)
        daily.append(dict(**meta, date=d, nav=nav, daily_return=nav/prev, spy_weight=a*p/nav))
        daily[-1]['daily_return'] -= 1
        prev = nav
    years = (days[-1]-base).days/365.25
    returns = [t['daily_return'] for t in daily[1:]]
    sd = st.stdev(returns)
    m = dict(**meta, base=base, first=days[0], last=days[-1], days=len(days),
        final_nav=nav, total_return=nav/10000-1, cagr=(nav/10000)**(1/years)-1,
        volatility=sd*math.sqrt(252), sharpe=math.sqrt(252)*st.mean(returns)/sd if sd else 'NA',
        max_drawdown=dd, mean_spy=st.mean(t['spy_weight'] for t in daily[1:]),
        trade_days=sum(t['buy']+t['sell'] > 1e-8 for t in trades[1:]),
        total_cost=sum(t['cost'] for t in trades),
        annual_gross=sum((t['buy']+t['sell'])/t['pre_nav'] for t in trades[1:])/years,
        matched_target=fixed if name == MATCH else '')
    return m, daily, trades


def save(file, rows):
    with (ROOT/file).open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def verify(ds, px, sig, daily, trades):
    t = next(t for t in trades[1:] if t['buy'] > 1 and t['sell'] > 1)
    s, d = t['signal_date'], t['trade_date']
    j = ds.index(s)
    prices = [px[k][0] for k in ds[j-20:j+1]]
    r = [(b-a)/a for a,b in zip(prices, prices[1:])]
    vol = math.sqrt(252*sum((v-sum(r)/20)**2 for v in r)/19)
    check(abs(vol-t['sigma']) < 1e-12, f'{s} bağımsız σ {vol:.10%}, sinyal {t["sigma"]:.10%}')
    old = next(u for u in daily if u['date']==s)
    w = old['spy_weight']
    marked = old['nav']*(w*px[d][0]/px[s][0]+(1-w)*px[d][1]/px[s][1])
    check(ds[j+1]==d and abs(marked-t['pre_nav'])<1e-8,
          f"{s} {old['nav']:.6f} → {d} eski paylarla {marked:.6f}")
    fee = .001*(t['buy']+t['sell'])
    post = marked-fee
    weights = sum((marked*t['pre_'+k]+t[k+'_order'])/post for k in ('spy','ief'))
    check(abs(post-t['post_nav'])<1e-8 and abs(weights-1)<1e-12 and abs(t['cash_error'])<1e-8,
          f'{t}, ağırlık toplamı {weights:.12f}')
    alt = {k: ((v[0]*(1+k.day/100), v[1]*2) if k>s else v) for k,v in px.items()}
    changed = signals(ds, alt)
    check(all(changed[k]==v for k,v in sig.items() if v[0]<=s) and changed!=sig,
          f'{s} sonrası fiyat değişimi geçmiş sinyalleri etkilemedi')


def run(path):
    ROOT.mkdir(exist_ok=True)
    ds, px = load(path)
    hist = [d for d in ds if d.year < 2020]
    sig = signals(hist, px)
    dev = [simulate(DEV,n,10,hist,px,sig) for n in (DYN,HOLD,BAL)]
    m, daily, trades = dev[0]
    verify(hist, px, sig, daily, trades)
    fixed = m['mean_spy']
    check(all(2005<=u['date'].year<=2019 for u in daily[1:]) and
          abs(sum(u['spy_weight'] for u in daily[1:])/m['days']-fixed)<1e-12,
          f"Eşleşme {m['first']} – {m['last']} | {m['days']} gün | {fixed:.12%}")
    ds = [d for d in ds if d.year <= 2025]
    sig = signals(ds,px)
    test = [simulate(TEST,n,bp,ds,px,sig,fixed) for bp in (0,5,10,25,50)
            for n in (DYN,HOLD,BAL,MATCH)]
    h = test[1][0]
    formula = 10000*px[h['last']][0]/px[h['first']][0]
    check(abs(formula-h['final_nav'])<1e-8, f"SPY {formula:.9f} = {h['final_nav']:.9f}")
    main = [row for row in test if row[0]['bp']==10]
    save('metrics.csv',[row[0] for row in dev+test])
    for i,file in enumerate(('daily_nav.csv','trades.csv'),1):
        save(file,[u for row in dev+main for u in row[i]])
    notes.append(f"Δ Sharpe {main[0][0]['sharpe']-main[3][0]['sharpe']}")
    (ROOT/'checks.txt').write_text('\n'.join(notes),encoding='utf8')
    print(*notes,sep='\n')
    charts(main)


def charts(main):
    colors = ['#006c77','#c25420','#6f56b1','#253752']
    start, end = main[0][1][0]['date'], main[0][1][-1]['date']
    def x(d):
        return 90+865*(d-start).days/(end-start).days
    for target in (False,True):
        title = 'Uygulanan SPY hedefi (%)' if target else 'Portföy değeri (USD)'
        top = 100 if target else math.ceil(max(u['nav'] for _,rows,_ in main for u in rows)/5000)*5000
        def y(v):
            return 445-340*v/top
        svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 500" width="1000" height="500">',
               '<rect width="100%" height="100%" fill="white"/><g font-family="Arial,sans-serif" fill="#20354a">',
               f'<text x="90" y="40" font-size="26" font-weight="bold">{title} · 2020–2025</text>']
        for v in range(0,top+1,20 if target else 5000):
            svg.append(f'<path d="M90 {y(v)}h865" stroke="#dce3e9"/><text x="78" text-anchor="end" y="{y(v)+5}">{v}</text>')
        for year in range(2020,2026):
            svg.append(f'<text x="{x(date(year,1,1))}" y="475">{year}</text>')
        for i,(m,rows,ts) in enumerate(main[:1] if target else main):
            svg.append(f'<text x="{90+i*195}" y="78" font-weight="bold" fill="{colors[i]}">{m["strategy"]} · 10 bp</text>')
            if target:
                path = 'M'+' '.join(f'{x(t["trade_date"]):.2f} {y(t["target_spy"]*100):.2f}' if not j else
                      f'H{x(t["trade_date"]):.2f}V{y(t["target_spy"]*100):.2f}' for j,t in enumerate(ts))+'H955'
            else:
                path = 'M'+' '.join(f'{x(u["date"]):.2f},{y(u["nav"]):.2f}' for u in rows)
            svg.append(f'<path d="{path}" fill="none" stroke="{colors[i]}" stroke-width="{2.5 if not i else 1.6}" stroke-linejoin="round"/>')
        svg.append('</g></svg>')
        (ROOT/('target.svg' if target else 'nav.svg')).write_text('\n'.join(svg),encoding='utf8')


if __name__ == '__main__':
    source = sys.argv[1] if len(sys.argv) > 1 else PROJECT / 'data/SPY_IEF.csv'
    run(source)
