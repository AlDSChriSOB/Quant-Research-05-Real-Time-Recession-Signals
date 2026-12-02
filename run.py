import argparse,csv,re
from pathlib import Path
from util import inputs,finish
ROOT=Path(__file__).resolve().parent
RUC='https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/ruc'
USREC='https://fred.stlouisfed.org/series/USREC'
SPEC={'ruc.xlsx':('https://www.philadelphiafed.org/-/media/FRBP/Assets/Surveys-And-Data/real-time-data/data-files/xlsx/rucQvMd.xlsx?hash=A96BC0C2253B04EAEB8C4DC42D4F5CBA&sc_lang=en','6d71ed02af7c0615104702115554c99f52e470a022c461b6acb56d5c8c5c4072'),'usrec.csv':('https://fred.stlouisfed.org/graph/fredgraph.csv?id=USREC&cosd=1970-01-01&coed=2025-12-31','0717e6604573d31e36d1e8fac6e35a42dc88ed890bfd7c4ccbc26a267ac03490')}
def idx(year,month):
    assert 1<=month<=12
    return 12*year+month-1
def iso(i):return f'{i//12:04d}-{i%12+1:02d}'
def vintage(s):
    m=re.fullmatch(r'RUC(\d{2})Q([1-4])',s)
    y,q=map(int,m.groups());return idx(y+(1900 if y>=65 else 2000),3*q-1)
def workbook(path):
    from openpyxl import load_workbook
    w=load_workbook(path,read_only=True,data_only=True);it=iter(w['ruc'].values);h=next(it);assert h[0]=='DATE'
    cols=[vintage(x) for x in h[1:]];assert cols==sorted(set(cols))
    values={v:{} for v in cols}
    for row in it:
        if not row[0]:continue
        mat=re.fullmatch(r'(\d{4}):(\d{2})',str(row[0]))
        if not mat:continue
        y,m=map(int,mat.groups());i=idx(y,m)
        for v,x in zip(cols,row[1:]):
            if isinstance(x,(float,int)):
                assert i<v and 0<=x<=100
                values[v][i]=float(x)
    w.close();return values
def gap(data,last):
    if not all(i in data for i in range(last-14,last+1)):return None
    av=lambda i:(data[i]+data[i-1]+data[i-2])/3
    return av(last)-min(av(i) for i in range(last-12,last))
def eval_rows(vintages,labels):
    revised=vintages[max(vintages)]
    rows=[]
    for asof,series in vintages.items():
        if not idx(1970,1)<=asof<=idx(2025,11) or not series:continue
        last=max(series);assert last<asof
        a=gap(series,last);b=gap(revised,last)
        if a is None or b is None or not all(m in labels for m in range(asof,asof+4)):continue
        av=int(a>=.5-1e-10);bv=int(b>=.5-1e-10)
        rows.append(dict(origin=iso(asof),latest_observation=iso(last),vintage_signal=av,revised_proxy_signal=bv,target_origin_month=labels[asof],target_next_three=int(any(labels[m] for m in range(asof+1,asof+4)))))
    return rows
def score(pred,y):
    tp=sum(a==b==1 for a,b in zip(pred,y));tn=sum(a==b==0 for a,b in zip(pred,y))
    fp=sum(a==1 and b==0 for a,b in zip(pred,y));fn=sum(a==0 and b==1 for a,b in zip(pred,y))
    def ratio(a,b):return round(a/b,5) if b else ''
    return dict(tp=tp,fp=fp,tn=tn,fn=fn,precision=ratio(tp,tp+fp),recall=ratio(tp,tp+fn),specificity=ratio(tn,tn+fp))
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--download',action='store_true');a=ap.parse_args()
    p=inputs(ROOT,SPEC,a.download)
    with (p/'usrec.csv').open(newline='') as f:
        labels={idx(int(r['observation_date'][:4]),int(r['observation_date'][5:7])):int(r['USREC']) for r in csv.DictReader(f)}
    rows=eval_rows(workbook(p/'ruc.xlsx'),labels)
    with (ROOT/'vintage_signals.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    out=[]
    for name,start,end in [('Overall','1970','2025'),('1970–1989','1970','1989'),('1990–2009','1990','2009'),('2010–2025','2010','2025')]:
        s=[r for r in rows if start<=r['origin'][:4]<=end]
        for target in ['target_origin_month','target_next_three']:
            y=[r[target] for r in s]
            for signal in ['vintage_signal','revised_proxy_signal','never_alert']:
                x=[r[signal] if signal!='never_alert' else 0 for r in s]
                out.append(dict(window=name,target=target,signal=signal,origins=len(s),**score(x,y)))
    flip=sum(r['vintage_signal']!=r['revised_proxy_signal'] for r in rows)
    finish(ROOT,'Recession signal under real-time data vintages','Quarterly decision dates · Philadelphia Fed archived unemployment snapshots · 1970–2025','Signal applies a fixed 0.50 pp unemployment-gap rule retrospectively. USREC recession dates are ex-post scoring labels, not contemporaneous training features. The revised comparison deliberately changes information vintages. This is neither a monthly Sahm Rule replication nor a live recession declaration.',out,dict(origins=len(rows),first_origin=rows[0]['origin'],last_origin=rows[-1]['origin'],vintage_vs_revised_alert_flips=flip,nowcast_vintage=out[0],forward_vintage=out[3]),{'Philadelphia Fed RUC':RUC,'FRED USREC':USREC,'Derived vintage flags':'vintage_signals.csv'})
if __name__=='__main__':main()
