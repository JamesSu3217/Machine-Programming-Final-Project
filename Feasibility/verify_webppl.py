"""Execute each WebPPL reference and compare with Python exact fractions."""
from pathlib import Path
import json, shutil, subprocess, time

HERE=Path(__file__).resolve().parent

def main():
    tasks=json.loads((HERE/'results/pilot_tasks.json').read_text(encoding='utf-8'))
    node=shutil.which('node')
    if not node: raise RuntimeError('node must be on PATH')
    cli=HERE/'runtime/node_modules/webppl/webppl'
    package=json.loads((cli.parent/'package.json').read_text())
    results=[]
    for t in tasks:
        start=time.perf_counter()
        p=subprocess.run([node,str(cli),str(HERE/'webppl'/(t['id']+'.wppl'))],capture_output=True,text=True,timeout=30)
        if p.returncode: raise RuntimeError(p.stderr)
        value=json.loads(next(line for line in p.stdout.splitlines() if line.startswith(('{','['))))
        if t['family']=='poker_river_bayes':
            expected={k:v['value'] for k,v in t['reference']['distribution'].items()}
            expected['call_ev']=t['reference']['call_ev']['value']
            errors=[abs(value[k]-v) for k,v in expected.items()]
            assert value['best_action']==t['reference']['best_action']
        else:
            expected={o['discard']:o['probability']['value'] for o in t['reference']['options']}
            assert {o['discard'] for o in value}==set(expected)
            errors=[abs(o['probability']-expected[o['discard']]) for o in value]
        error=max(errors)
        assert error<1e-10, (t['id'],error)
        results.append({'id':t['id'],'passed':True,'max_absolute_error':error,'seconds_including_node_startup':round(time.perf_counter()-start,4),'output':value})
        print(t['id'],'PASS',error,flush=True)
    output={'webppl_version':package['version'],'node_version':subprocess.check_output([node,'--version'],text=True).strip(),'tolerance':1e-10,'tasks_passed':len(results),'results':results}
    (HERE/'results/webppl_verification.json').write_text(json.dumps(output,indent=2),encoding='utf-8')
    p=HERE/'results/pilot_results.json';data=json.loads(p.read_text(encoding='utf-8'))
    data['webppl_execution']=f"All {len(results)} references passed against Python at absolute tolerance 1e-10; WebPPL {package['version']}"
    p.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')

if __name__=='__main__': main()
