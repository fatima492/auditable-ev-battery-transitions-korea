#!/usr/bin/env python3
"""Supporting audit analyses for the planning layer.

Produces six audit-focused outputs without altering the base experiment:
  1) conventional time-indexed availability-mask equivalence;
  2) source-data repair sensitivity;
  3) joint Latin-hypercube stress test of Korean end-of-life forecast assumptions;
  4) transparent second-life energy-equivalent scenario envelope;
  5) stock-to-gross-inflow sensitivity under declared deregistration scenarios;
  6) lognormal instead of Weibull lifetime, with the same mean and variance.

All scenario ranges are declared inputs, not estimated confidence intervals.
"""
from __future__ import annotations

import math, sys, time
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import lognorm, qmc, spearmanr

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'scripts'))

from devbrsc import params as P
from devbrsc import rules as R
from devbrsc.flowlp import FlowLP
from devbrsc.objectives import chebyshev, evaluate, mean_attainment
from devbrsc.experiments import BALANCED, compute_bounds, market_options, objective_optimal
from devbrsc.register import build_register
from devbrsc.topology import load_registrations, eol_forecast, EOLAssumptions, load_instance

OUT = ROOT / 'results'
CASE = OUT / 'casestudy'
DATA = ROOT / 'data' / 'casestudy'
SEED = 20260827


def structural_tuples(c: P.Configuration):
    s = {('BCC', h, e) for h, e in c.active_h()}
    s |= {('BEC', m, 'active') for m in c.active_m()}
    s |= {('BRP', n, w) for n, w in c.active_n()}
    return s


def respects_mask(c: P.Configuration, a: R.ActiveSet) -> bool:
    return structural_tuples(c).issubset(a.tuples)


def best_over_pool(pool, a, bounds):
    best = None
    for c in pool:
        sol = FlowLP(c, a.period, allow_on=a.on_allowed).solve()
        if not sol.feasible:
            continue
        for mk in market_options():
            cm = P.Configuration(c.bcc, c.bec, c.brp, mk)
            o = evaluate(cm, a.period, sol=sol, allow_on=a.on_allowed)
            r = chebyshev(bounds.mu(o), BALANCED)
            if best is None or r > best[0]:
                best = (r, cm, o)
    return best


def availability_mask_ablation():
    traj = R.run_rules()
    bounds, _, _ = compute_bounds(traj=traj)
    master = P.enumerate_configurations()
    master_structural = ({('BCC', h, e) for h in P.H for e in P.E} |
                         {('BEC', m, 'active') for m in P.M} |
                         {('BRP', n, w) for n in P.N for w in P.W})
    rows = []
    for a in traj:
        # Candidate-domain construction overhead, measured independently of LP solves.
        t0 = time.perf_counter()
        dhss_pool = R.configurations_within(a)
        dhss_ms = 1e3 * (time.perf_counter() - t0)
        t0 = time.perf_counter()
        mask_pool = [c for c in master if respects_mask(c, a)]
        mask_ms = 1e3 * (time.perf_counter() - t0)

        labels_d = sorted(c.label() for c in dhss_pool)
        labels_m = sorted(c.label() for c in mask_pool)
        t0 = time.perf_counter(); d = best_over_pool(dhss_pool, a, bounds); dsec = time.perf_counter()-t0
        t0 = time.perf_counter(); m = best_over_pool(mask_pool, a, bounds); msec = time.perf_counter()-t0
        active_struct = len(master_structural & a.tuples)
        rows.append({
            'period': a.period,
            'A_t_total_tuples': a.size(),
            'active_structural_tuples': active_struct,
            'master_structural_tuples': len(master_structural),
            'availability_mask_constraints': len(master_structural)-active_struct,
            'dhss_configurations': len(dhss_pool),
            'mask_configurations': len(mask_pool),
            'feasible_set_equal': labels_d == labels_m,
            'dhss_selected': d[1].label(), 'mask_selected': m[1].label(),
            'selected_equal': d[1].label() == m[1].label(),
            'score_diff': float(d[0]-m[0]),
            'cost_diff': float(d[2].cost-m[2].cost),
            'ghg_diff': float(d[2].ghg-m[2].ghg),
            'dhss_domain_ms': dhss_ms, 'mask_domain_ms': mask_ms,
            'dhss_selection_s': dsec, 'mask_selection_s': msec,
            'r5_on_allowed': bool(a.on_allowed),
            'provenance_note': 'Equivalent feasible set; DHSS stores active-domain/rule provenance explicitly. A conventional mask can retain the same provenance only if a_it and its generating rule are separately persisted.'
        })
    pd.DataFrame(rows).to_csv(OUT/'availability_mask_ablation.csv', index=False)
    return rows


def data_repair_sensitivity():
    canon = build_register(DATA, sum_duplicates=False)
    summed = build_register(DATA, sum_duplicates=True)
    def summ(d):
        arcs=d[d.entity_type=='arc']
        elig=arcs[arcs.change_class=='ELIGIBILITY']
        return int((arcs.delta_mu==1).sum()), int((arcs.delta_mu==-1).sum()), len(elig), float(elig.flow_after.sum())
    ca = summ(canon); su=summ(summed)
    rows = [
        {'data_convention':'Canonical: one duplicated h2->m2 row removed', 'activations':ca[0], 'deactivations':ca[1], 'r5_flagged':ca[2], 'r5_tonnes':ca[3], 'mass_balance_status':'Sejong repair balances h2/m2; separate 19 t m5 residual remains', 'used_in_main_results':True},
        {'data_convention':'Duplicate retained and aggregated by arc identity', 'activations':su[0], 'deactivations':su[1], 'r5_flagged':su[2], 'r5_tonnes':su[3], 'mass_balance_status':'Preserves 1,500 t mass creation at Sejong; headline transition counts unchanged', 'used_in_main_results':False},
        {'data_convention':'Duplicate retained as repeated rows', 'activations':su[0], 'deactivations':su[1], 'r5_flagged':su[2], 'r5_tonnes':su[3], 'mass_balance_status':'Not a distinct physical-arc convention; same unique-arc transitions, with 1,500 t Sejong mass creation', 'used_in_main_results':False},
        {'data_convention':'Alternative MO_Answers T2 table', 'activations':np.nan, 'deactivations':np.nan, 'r5_flagged':np.nan, 'r5_tonnes':np.nan, 'mass_balance_status':'Non-canonical and not repairable: o1 emits 40,000 t against 1,402 t received with no T1 companion table', 'used_in_main_results':False},
    ]
    pd.DataFrame(rows).to_csv(CASE/'data_repair_sensitivity.csv', index=False)
    return rows


def eol_lhs(n=512):
    reg = pd.read_csv(DATA/'registrations_clean.csv', parse_dates=['date'])
    # Deliberately broad scenario ranges around the declared baseline; not fitted CIs.
    ranges = {
        'weibull_shape': (2.5,3.5),
        'weibull_scale_years': (9.0,13.0),
        'pack_mass_t_nmc': (0.40,0.50),
        'pack_mass_t_lfp': (0.35,0.45),
        'share_nmc': (0.50,0.80),
    }
    keys=list(ranges)
    sample=qmc.LatinHypercube(d=len(keys), seed=SEED).random(n)
    lo=np.array([ranges[k][0] for k in keys]); hi=np.array([ranges[k][1] for k in keys])
    vals=qmc.scale(sample,lo,hi)
    rows=[]
    for i,v in enumerate(vals):
        kw=dict(zip(keys,v))
        f=eol_forecast(reg,EOLAssumptions(**kw),horizon_years=15)
        rec={'draw':i,**kw}
        for y in (2030,2035,2040):
            z=f.loc[f.year==y,'eol_tonnes_total']
            rec[f'eol_t_{y}']=float(z.iloc[0]) if len(z) else np.nan
        rows.append(rec)
    d=pd.DataFrame(rows); d.to_csv(CASE/'eol_lhs.csv',index=False)
    qs=[]
    for y in (2030,2035,2040):
        s=d[f'eol_t_{y}']
        qs.append({'year':y,'p05_t':s.quantile(.05),'median_t':s.quantile(.5),'p95_t':s.quantile(.95),'baseline_t':float(eol_forecast(reg, horizon_years=15).loc[lambda x:x.year==y,'eol_tonnes_total'].iloc[0])})
    pd.DataFrame(qs).to_csv(CASE/'eol_lhs_quantiles.csv',index=False)
    sr=[]
    for y in (2030,2035,2040):
        for k in keys:
            rho,p=spearmanr(d[k],d[f'eol_t_{y}'])
            sr.append({'year':y,'parameter':k,'spearman_rho':rho,'p_value':p})
    pd.DataFrame(sr).to_csv(CASE/'eol_lhs_sensitivity.csv',index=False)
    return qs,sr



def stock_to_gross_inflow_sensitivity():
    """Sensitivity to using net stock additions as a proxy for gross cohorts.

    The archive has no deregistration series. We therefore add declared annual
    attrition scenarios (0%, 1%, 2% of prior year-end stock) to observed annual
    net stock growth before applying the baseline Weibull retirement model.
    These are accounting scenarios, not estimates of Korean deregistration.
    """
    reg = pd.read_csv(DATA/'registrations_clean.csv', parse_dates=['date']).copy()
    reg['net'] = reg['National Total'].diff()
    annual_net = reg.groupby(reg.date.dt.year)['net'].sum().dropna()
    year_end = reg.groupby(reg.date.dt.year)['National Total'].last()
    asm = EOLAssumptions()
    k, lam = asm.weibull_shape, asm.weibull_scale_years
    surv = lambda a: float(np.exp(-((max(a, 0.0) / lam) ** k)))
    pdf = {a: surv(a-1)-surv(a) for a in range(1, 60)}
    pack_mass = asm.share_nmc*asm.pack_mass_t_nmc + (1-asm.share_nmc)*asm.pack_mass_t_lfp
    rows=[]
    for rate in (0.0, 0.01, 0.02):
        cohorts={}
        for year, net in annual_net.items():
            if int(year) < 2014:
                continue
            prior = float(year_end.get(int(year)-1, 0.0))
            cohorts[int(year)] = float(net) + rate*prior
        retire={y:0.0 for y in range(2014, 2041)}
        for cohort,n in cohorts.items():
            for age,prob in pdf.items():
                y=cohort+age
                if y in retire:
                    retire[y] += n*prob
        for y in (2030,2035,2040):
            rows.append({'annual_deregistration_scenario':rate,
                         'year':y,
                         'eol_tonnes':retire[y]*pack_mass})
    df=pd.DataFrame(rows)
    base=df[df.annual_deregistration_scenario==0].set_index('year').eol_tonnes
    df['uplift_vs_net_proxy_pct']=[100*(r.eol_tonnes/base.loc[r.year]-1) for r in df.itertuples()]
    df.to_csv(CASE/'gross_inflow_sensitivity.csv', index=False)
    return rows

def lifetime_distribution_sensitivity():
    """Replace the Weibull lifetime by a lognormal with the same mean and variance.

    Moment matching isolates the effect of the distribution's shape. Reported for
    the central adoption path (all cohorts) and for the observed cohorts alone.
    """
    import project_2040 as p40
    asm = EOLAssumptions()
    k, lam = asm.weibull_shape, asm.weibull_scale_years
    mean = lam*math.gamma(1 + 1/k)
    var = lam**2*math.gamma(1 + 2/k) - mean**2
    s2 = math.log(1 + var/mean**2)
    ln = lognorm(s=math.sqrt(s2), scale=mean*math.exp(-s2/2))
    cdf = {'weibull': lambda a: 1 - math.exp(-((max(a, 0.0)/lam)**k)),
           'lognormal': lambda a: float(ln.cdf(max(a, 0.0)))}
    pack = asm.share_nmc*asm.pack_mass_t_nmc + (1-asm.share_nmc)*asm.pack_mass_t_lfp
    obs = p40.observed_inflow()
    central = {s.name: s for s in p40.SCENARIOS}['central']
    allc = pd.concat([obs, p40.projected_inflow(central, float(obs.loc[p40.LAST_OBS]))])
    rows = []
    for name, inflow in (('all cohorts, central path', allc), ('observed cohorts', obs)):
        for y in (2025, 2030, 2035, 2040):
            t = {d: pack*sum(float(n)*(F(y-int(c)) - F(y-int(c)-1))
                             for c, n in inflow.items() if int(c) < y)
                 for d, F in cdf.items()}
            rows.append({'cohorts': name, 'year': y, 'mean_life_years': mean,
                         'sd_life_years': math.sqrt(var),
                         'weibull_t': t['weibull'], 'lognormal_t': t['lognormal'],
                         'change_pct': 100*(t['lognormal']/t['weibull'] - 1)})
    pd.DataFrame(rows).to_csv(CASE/'lifetime_distribution_sensitivity.csv', index=False)
    return rows


def second_life_envelope():
    carry=pd.read_csv(CASE/'second_life_carryover.csv')
    mass=float(carry['T2_out'].sum())
    rows=[]
    # NMC kWh/t, LFP kWh/t, NMC share of the stock, usable SoH
    scenarios=[('low',120,90,0.50,0.70),('central',150,110,0.65,0.75),('high',180,130,0.80,0.80)]
    for name,e_nmc,e_lfp,share,soh in scenarios:
        esp=share*e_nmc+(1-share)*e_lfp
        usable_gwh=mass*esp*soh/1e6
        for service_y in (0,5,10):
            rows.append({'scenario':name,'second_life_mass_t':mass,'nmc_specific_energy_kWh_per_t':e_nmc,'lfp_specific_energy_kWh_per_t':e_lfp,'nmc_share':share,'pack_specific_energy_kWh_per_t':esp,'usable_SOH_fraction':soh,'usable_energy_GWh':usable_gwh,'service_years_before_recycling':service_y,'critical_mineral_delay_tonne_years':mass*service_y})
    pd.DataFrame(rows).to_csv(CASE/'second_life_energy_envelope.csv',index=False)
    return rows


def main():
    OUT.mkdir(exist_ok=True); CASE.mkdir(exist_ok=True)
    print('availability-mask ablation...'); a=availability_mask_ablation()
    print(pd.DataFrame(a)[['period','dhss_configurations','mask_configurations','feasible_set_equal','selected_equal','score_diff']].to_string(index=False))
    print('data-repair sensitivity...'); print(pd.DataFrame(data_repair_sensitivity()).to_string(index=False))
    print('EOL Latin-hypercube stress test...'); q,s=eol_lhs(); print(pd.DataFrame(q).to_string(index=False))
    print('stock-to-gross-inflow sensitivity...'); print(pd.DataFrame(stock_to_gross_inflow_sensitivity()).to_string(index=False))
    print('lifetime distribution, Weibull against lognormal...'); print(pd.DataFrame(lifetime_distribution_sensitivity()).to_string(index=False))
    print('second-life energy envelope...'); sl=second_life_envelope(); print(pd.DataFrame(sl).query("scenario=='central'").to_string(index=False))

if __name__=='__main__': main()
