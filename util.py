import csv,hashlib,html,json,urllib.request
from pathlib import Path
def inputs(root,spec,download):
    raw=root/'.raw';raw.mkdir(exist_ok=True)
    observed={}
    for name,(url,expected) in spec.items():
        path=raw/name
        if download and not path.exists():
            with urllib.request.urlopen(url,timeout=90) as f:b=f.read()
        else:b=path.read_bytes()
        sha=hashlib.sha256(b).hexdigest()
        if sha!=expected:raise ValueError(f'{name} source bytes differ from evaluated snapshot; see README')
        if not path.exists():path.write_bytes(b)
        observed[name]=dict(url=url,sha256=sha)
    (root/'provenance.json').write_text(json.dumps(observed,indent=2)+'\n')
    return raw
def finish(root,title,subtitle,limitations,rows,summary,links):
    def e(x):return html.escape(str(x))
    (root/'metrics.json').write_text(json.dumps(summary,indent=2)+'\n')
    with (root/'results.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
    tr=''.join('<tr>'+''.join(f'<td>{e(v)}</td>' for v in r.values())+'</tr>' for r in rows)
    th=''.join(f'<th scope=col>{e(k.replace("_"," "))}</th>' for k in rows[0])
    src=' · '.join(f'<a href="{e(url)}">{e(label)}</a>' for label,url in links.items())
    card=''.join(f'<li><b>{e(k.replace("_"," "))}:</b> {e(v)}</li>' for k,v in summary.items() if not isinstance(v,(dict,list)))
    (root/'index.html').write_text(f"""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>{e(title)}</title>
<style>body{{margin:auto;max-width:1000px;padding:1.2rem;font:16px/1.55 system-ui;background:#f1f8f7;color:#12363a}}header,section{{background:white;border:1px solid #cedfdb;border-radius:1em;padding:1em;margin:1em 0}}h1{{line-height:1.15}}div{{overflow:auto}}table{{border-collapse:collapse;width:100%}}td,th{{text-align:left;padding:.5em;border-bottom:1px solid #e0e9e5;white-space:nowrap}}input{{padding:.4em}}a{{color:#07634f}}[hidden]{{display:none!important}}</style>
<header><small>QUANTITATIVE FINANCE RESEARCH PORTFOLIO</small><h1>{e(title)}</h1><p>{e(subtitle)}</p></header>
<section><ul>{card}</ul><p>{e(limitations)}</p><p>{src}</p></section>
<section><label for=q>Filter results</label> <input id=q type=search> <a href="results.csv" download>Export results CSV</a><div><table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div></section>
<script>document.querySelector('#q').addEventListener('input',e=>document.querySelectorAll('tbody tr').forEach(r=>r.hidden=!r.textContent.toLowerCase().includes(e.target.value.toLowerCase().trim())));</script></html>""",encoding='utf8')
