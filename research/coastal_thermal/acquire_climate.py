"""Bounded one-year public source acquisition; retain derived summaries only."""
import json
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import quote
from research.coastal_thermal.climate_screen import COLS,land,marine,sha,summarize


def fetch(url,path,max_bytes):
    r=subprocess.run(['curl','--proto','=https','--proto-redir','=https','--location','--max-redirs','3','--silent','--show-error','--fail','--max-time','25','--max-filesize',str(max_bytes),'--output',str(path),'--write-out','%{http_code}|%{content_type}|%{url_effective}',url],capture_output=True,text=True,timeout=30)
    receipt={'url':url,'curl_code':r.returncode,'response':r.stdout[:500],'error':r.stderr[:300]}
    if r.returncode or not path.is_file():
        return None,receipt
    raw=path.read_bytes()
    receipt.update(bytes=len(raw),sha256=sha(raw))
    return raw,receipt


def main():
    report={'year':2025,'receipts':[],'atmospheric':None,'marine':None,'paired':None}
    rows={}
    with tempfile.TemporaryDirectory() as temp:
        path=Path(temp)/'source.csv'
        for month in range(1,13):
            url=f'https://climate.weather.gc.ca/climate_data/bulk_data_e.html?format=csv&stationID=47187&Year=2025&Month={month}&Day=1&timeframe=1'
            try:
                raw,r=fetch(url,path,2_000_000); r.update(source='ECCC',month=month)
                report['receipts'].append(r)
                if raw is None: raise ValueError('download unavailable')
                accepted,bad,n=land(raw,month)
                rows.update(accepted);r.update(accepted=len(accepted),distinct_hours=n,rejected=bad)
            except (ValueError,OSError,subprocess.TimeoutExpired) as e:
                report['atmospheric_blocker']=f'month {month}: {str(e)[:400]}'
                break
            finally: path.unlink(missing_ok=True)
        if rows: report['atmospheric']=summarize(rows)
        query=','.join(COLS)+'&time>=2025-01-01T04:00:00Z&time<2026-01-01T04:00:00Z'
        url='https://www.smartatlantic.ca/erddap/tabledap/SMA_halifax.csv?'+quote(query,safe=',&:=')
        # encode comparison signs but not separators; same public dataset, provider's endpoint.
        try:
            raw,r=fetch(url,path,16_000_000);r['source']='SmartAtlantic';report['receipts'].append(r)
            if raw is None: raise ValueError('download unavailable')
            ocean,bad=marine(raw)
            report['marine']={'screened_hours':len(ocean),'coverage':len(ocean)/8760,'rejected':bad}
            if rows and ocean: report['paired']=summarize(rows,ocean)
        except (ValueError,OSError,subprocess.TimeoutExpired) as e:
            report['marine_blocker']=str(e)[:500]
        finally: path.unlink(missing_ok=True)
    print(json.dumps(report,indent=2,allow_nan=False))
    Path('climate-2025-summary.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    if not report['atmospheric'] or report['atmospheric']['hours']==0:
        raise SystemExit('No accepted atmospheric observations')

if __name__=='__main__': main()
