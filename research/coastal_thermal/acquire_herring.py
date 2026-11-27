"""One bounded public-data acquisition; no raw data retained in Git."""
import json
import subprocess
import tempfile
from pathlib import Path
from research.coastal_thermal.halifax_coastal_thermal import screen, source_url


def main():
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        raw_path = Path(tmp) / 'source.csv'
        for year in range(2018, 2026):
            url = source_url(year).replace('https://www.smartatlantic.ca/', 'https://cioosatlantic.ca/', 1)
            try:
                result = subprocess.run(['curl', '--proto', '=https', '--fail', '--silent', '--show-error', '--max-time', '25', '--max-filesize', '16000000', '--output', str(raw_path), url], capture_output=True, text=True, timeout=30)
                if result.returncode:
                    raise RuntimeError(f'curl {result.returncode}: {result.stderr[:400]}')
                report = screen(raw_path.read_bytes(), year)
                report['source_url'] = url
                results.append(report)
                print(json.dumps({'year': year, 'coverage': report['coverage'], 'overall': report['overall'], 'input_sha256': report['input_sha256']}, allow_nan=False), flush=True)
            except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
                results.append({'year': year, 'source_url': url, 'status': 'BLOCKED', 'reason': str(exc)[:500]})
                print(json.dumps(results[-1]), flush=True)
                break  # no retries or switch of hosts after error/denial
            finally:
                raw_path.unlink(missing_ok=True)
    Path('herring-summary.json').write_text(json.dumps(results, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    if len(results) != 8 or any(r.get('overall', {}).get('n', 0) == 0 for r in results):
        raise SystemExit('Incomplete acquisition; do not infer annual yield')


if __name__ == '__main__':
    main()
