"""Repeatable software-only navigation benchmarks; writes CSV and SVG output."""
from __future__ import annotations
import argparse, csv, json, math, statistics
from pathlib import Path
from simulator import NavigationSimulation, SCENARIOS

PLANNERS=('Dijkstra','A*','D* Lite','D*LHACA-inspired')
GNSS=('Nominal GPS','Degraded GPS','GPS outage')

def run_case(scenario,planner,gnss,seed,max_steps,sensor_config,alpha,beta):
    sim=NavigationSimulation(scenario,seed,sensor_config); sim.planner_name=planner; sim.gnss_mode=gnss; sim.alpha=alpha; sim.beta=beta; sim.plan()
    success=False
    for _ in range(max_steps):
        if sim.step():
            success=math.hypot(sim.truth.x-sim.goal[0],sim.truth.y-sim.goal[1])<0.65
            break
    return {'scenario':scenario,'planner':planner,'gnss_mode':gnss,'alpha':alpha,'beta':beta,'seed':seed,'success':int(success),
            'ticks':sim.tick_count,'travel_cells':round(sim.travelled_cells,3),'replans':sim.replans,
            'collisions':sim.collisions,'minimum_clearance_cells':round(sim.minimum_clearance if math.isfinite(sim.minimum_clearance) else 0.0,3),
            'localization_rmse_m':round(sim.localization_rmse*0.25,4),'observed_map_fraction':round(sim.observed_fraction,4),
            'observed_map_iou':round(sim.map_iou,4),'mean_plan_ms':round(statistics.mean([r['planning_time_ms'] for r in sim.log]) if sim.log else 0.0,4),
            'final_route_cells':len(sim.path)}

def write_svg(rows,path):
    names=list(PLANNERS); colors=('#58a5ff','#3dd6c2','#f5b84b','#da8bff'); w,h=980,430
    means=[]
    for planner in names:
        vals=[float(r['localization_rmse_m']) for r in rows if r['planner']==planner]
        means.append(sum(vals)/len(vals) if vals else 0.0)
    maximum=max(means+[0.1]); bar_w=115; baseline=345
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">','<rect width="100%" height="100%" fill="#0a101b"/>','<text x="40" y="38" fill="#e7edf5" font-family="Segoe UI" font-size="22" font-weight="bold">Localization RMSE by global planner</text>','<text x="40" y="62" fill="#91a2b8" font-family="Segoe UI" font-size="13">Mean across selected scenarios/seeds · synthetic data · metres</text>',f'<line x1="75" y1="{baseline}" x2="900" y2="{baseline}" stroke="#607086"/>']
    for i,(n,val,col) in enumerate(zip(names,means,colors)):
        x=115+i*195; bh=240*val/maximum if maximum else 0
        parts.extend([f'<rect x="{x}" y="{baseline-bh}" width="{bar_w}" height="{bh}" rx="6" fill="{col}"/>',f'<text x="{x+bar_w/2}" y="{baseline-bh-10}" text-anchor="middle" fill="#e7edf5" font-family="Segoe UI" font-size="14">{val:.3f}</text>',f'<text x="{x+bar_w/2}" y="{baseline+25}" text-anchor="middle" fill="#c3cfdd" font-family="Segoe UI" font-size="12">{n}</text>'])
    parts.append('</svg>'); Path(path).write_text('\n'.join(parts),encoding='utf-8')

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--trials',type=int,default=1); ap.add_argument('--max-steps',type=int,default=150); ap.add_argument('--seed',type=int,default=2026)
    ap.add_argument('--sensor-config',default='configs/sensors_default.json')
    ap.add_argument('--alpha-values',type=float,nargs='+',default=[1.0]); ap.add_argument('--beta-values',type=float,nargs='+',default=[1.0])
    ap.add_argument('--scenarios',nargs='+',choices=SCENARIOS,default=list(SCENARIOS)); ap.add_argument('--planners',nargs='+',choices=PLANNERS,default=list(PLANNERS)); ap.add_argument('--gnss',nargs='+',choices=GNSS,default=list(GNSS))
    args=ap.parse_args(); out=Path('results'); out.mkdir(exist_ok=True); rows=[]
    sensor_config=json.loads(Path(args.sensor_config).read_text(encoding='utf-8'))
    total=len(args.scenarios)*len(args.planners)*len(args.gnss)*len(args.alpha_values)*len(args.beta_values)*args.trials; index=0
    for si,scenario in enumerate(args.scenarios):
        for planner in args.planners:
            for gnss in args.gnss:
                for alpha in args.alpha_values:
                    for beta in args.beta_values:
                        for trial in range(args.trials):
                            index+=1; seed=args.seed+si*10000+trial
                            print(f'[{index}/{total}] {scenario} | {planner} | {gnss} | alpha {alpha:g} beta {beta:g} | seed {seed}',flush=True)
                            rows.append(run_case(scenario,planner,gnss,seed,args.max_steps,sensor_config,alpha,beta))
    csv_path=out/'navigation_experiments.csv'
    with csv_path.open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    write_svg(rows,out/'localization_rmse_by_planner.svg')
    success=sum(r['success'] for r in rows)/max(1,len(rows))*100
    summary=['# Onboard UGV Simulation Experiment Results','','These are generated simulation results. They are not physical vehicle measurements.','','',f'- Cases: {len(rows)}',f'- Overall simulated goal success: {success:.1f}%',f'- Scenario set: {", ".join(args.scenarios)}',f'- Alpha values: {args.alpha_values}',f'- Beta values: {args.beta_values}',f'- Seed base: {args.seed}',f'- Step cap per run: {args.max_steps}','','See `navigation_experiments.csv` for each run and `localization_rmse_by_planner.svg` for a summary chart.','','Planner means:','', '| Planner | Success (%) | Mean travel (cells) | Mean collisions | Mean localization RMSE (m) | Mean planning time (ms) |','|---|---:|---:|---:|---:|---:|']
    for planner in args.planners:
        group=[r for r in rows if r['planner']==planner]
        if not group: continue
        mean=lambda key:sum(float(r[key]) for r in group)/len(group)
        summary.append(f"| {planner} | {mean('success')*100:.1f} | {mean('travel_cells'):.2f} | {mean('collisions'):.2f} | {mean('localization_rmse_m'):.3f} | {mean('mean_plan_ms'):.3f} |")
    (out/'EXPERIMENT_SUMMARY.md').write_text('\n'.join(summary)+'\n',encoding='utf-8')
    print(f'Wrote {csv_path}, summary, and SVG chart.')

if __name__=='__main__': main()

