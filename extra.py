"""Check daily values and run exploratory analyses after backtest.py."""
import csv
import math
import statistics
import sys
import backtest as bt

root = bt.ROOT
source = sys.argv[1] if len(sys.argv) > 1 else bt.PROJECT / 'data/SPY_IEF.csv'
dates, prices = bt.load(source)
dates = [day for day in dates if day.year <= 2025]
original = bt.signals(dates, prices)
results = {}
sensitivity = []
stress = []

def monthly_signals(window):
    signals = {}
    for i in range(window, len(dates) - 1):
        day, execution = dates[i:i+2]
        if day.month == execution.month:
            continue
        sample = [prices[d][0] for d in dates[i-window:i+1]]
        returns = [b/a-1 for a,b in zip(sample,sample[1:])]
        vol = statistics.stdev(returns)*math.sqrt(252)
        signals[execution] = day, vol, min(1, .10/vol) if vol else 1
    return signals

for window in (10,20,30,60):
    sig = monthly_signals(window)
    if window == 20:
        assert sig == original
    dev, history, _ = bt.simulate(bt.DEV,bt.DYN,10,dates,prices,sig)
    weight = dev['mean_spy']
    test, daily, _ = bt.simulate(bt.TEST,bt.DYN,10,dates,prices,sig)
    reference = bt.simulate(bt.TEST,bt.MATCH,10,dates,prices,sig,weight)[0]
    sensitivity.append(dict(days=window,dev_spy=weight,test_spy=test['mean_spy'],cagr=test['cagr'],
        volatility=test['volatility'],max_drawdown=test['max_drawdown'],sharpe=test['sharpe'],
        matched_sharpe=reference['sharpe'],delta=test['sharpe']-reference['sharpe'],cost=test['total_cost']))
    if window==20:
        for period in (bt.DEV,bt.TEST):
            for name in (bt.DYN,bt.HOLD,bt.BAL,bt.MATCH):
                if period==bt.DEV and name==bt.MATCH:
                    continue
                m,rows,_ = bt.simulate(period,name,10,dates,prices,sig,weight)
                results[period,name]=rows

with (root/'daily_nav.csv').open() as f:
    records=csv.DictReader(f)
    for rows in results.values():
        for row in rows:
            archived=next(records)
            assert archived['date']==str(row['date']) and row['strategy']==archived['strategy']
            assert abs(float(archived['nav'])-row['nav'])<1e-7
    assert next(records,None) is None

for row in sensitivity:
    row['delta_original_fixed']=row['sharpe']-sensitivity[1]['matched_sharpe']
for year in (2008,2020,2022):
    for (period,name),rows in results.items():
        indices=[i for i,row in enumerate(rows) if row['date'].year==year and row['daily_return']!='']
        if not indices:
            continue
        start,end=indices[0]-1,indices[-1]
        base=peak=rows[start]['nav']
        dd=0
        for r in rows[start+1:end+1]:
            peak=max(peak,r['nav'])
            dd=min(dd,r['nav']/peak-1)
        stress.append(dict(year=year,period=period,strategy=name,base=rows[start]['date'],last=rows[end]['date'],
            net_return=rows[end]['nav']/base-1,max_drawdown=dd,
            average_spy=statistics.mean(r['spy_weight'] for r in rows[start+1:end+1])))
for filename,records in [('stress.csv',stress),('sensitivity.csv',sensitivity)]:
    with (root/filename).open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.DictWriter(f,fieldnames=records[0])
        writer.writeheader()
        writer.writerows(records)
    for row in records:
        print(*[round(x,5) if isinstance(x,float) else x for x in row.values()])
