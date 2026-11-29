"""Summarize measured range bias/noise from sensor,ground_truth_m,measured_m CSV."""
import argparse,csv,statistics
from collections import defaultdict

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('csv_file'); args=p.parse_args()
    groups=defaultdict(list)
    with open(args.csv_file,newline='',encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            if not row.get('measured_m'): continue
            truth=float(row['ground_truth_m']); measured=float(row['measured_m']); groups[row['sensor']].append((truth,measured))
    if not groups: raise SystemExit('No measurement rows found; fill the measured_m column first.')
    print('Sensor | N | Mean bias (m) | Error std dev (m) | RMSE (m)')
    for name,rows in sorted(groups.items()):
        errors=[m-t for t,m in rows]; bias=statistics.mean(errors); sd=statistics.stdev(errors) if len(errors)>1 else 0.0; rmse=(statistics.mean(e*e for e in errors))**0.5
        print(f'{name} | {len(rows)} | {bias:.4f} | {sd:.4f} | {rmse:.4f}')
    print('\nUse these as starting calibration estimates; repeat across materials, angles, lighting and temperature.')
if __name__=='__main__': main()
