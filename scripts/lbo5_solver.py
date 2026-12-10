"""Hard LBO solver ('Level 5' structure): convertible preferred investor, management options, add-on acquisition.

Structure:
  entry: offer price = current price x (1 + premium); FDSO = share classes + options and warrants by treasury stock method
         at the offer price; EV = equity value - cash + debt
  sources: bank debt and senior notes as multiples of LTM EBITDA, our convertible preferred (fixed $), other investor common (plug)
  uses: purchase equity + refinanced net debt (debt - cash) + cash to B/S + financing fees + transaction expenses
  post-deal shares: preferred converts into amount / issue price shares; common investor gets plug / issue price shares;
         management options at the issue price, counted by treasury stock method at the implied exit price
  forecast: base company grows; D&A, capex, NWC are % of base revenue only. Add-on bought at the start of year acq_year
         for acq_mult x prior-year add-on EBITDA, consolidated from acq_year, funded by revolver and excess cash
  interest on average balances (circular), floating = max(LIBOR, floor) + spread, interest income on average cash
  cash sweep: cash above minimum repays revolver, then bank debt, then senior notes; shortfall is drawn on the revolver
  exit: LTM EBITDA x exit multiple; equity = EV - net debt
  preferred payoff = max(accrued value with PIK, conversion shares x implied share price if converted)

Switches for points the instructions leave open:
  acq_draw_full_year: the add-on is bought on Jan 1, so the revolver draw could bear a full year of interest
                      (True) or the template's average-balance convention (False, default)
  options_in_price:   count management options by TSM in the implied exit share price (default True)
"""
import datetime as dt
from dataclasses import dataclass, field


@dataclass
class Case5:
    price: float = 10.0
    premium: float = 0.20
    classes: list = field(default_factory=lambda: [200.0, 100.0])
    dilutive: list = field(default_factory=lambda: [(20.0, 5.0), (2.0, 2.0)])  # (number, strike) options and warrants
    cash0: float = 200.0
    debt0: float = 1500.0
    rev0: float = 1500.0
    growth: float = 0.03
    gm: float = 0.45
    sga: float = 0.10
    rnd: float = 0.10
    da_pct: float = 0.02
    capex_pct: float = 0.02
    nwc_pct: float = 0.01
    exit_mult: float = 13.5
    tax: float = 0.38
    min_cash: float = 100.0
    cash_rate: float = 0.01
    txn_exp: float = 45.0
    bank_x: float = 4.0
    bank_spread: float = 0.04
    bank_floor: float = 0.01
    notes_x: float = 2.0
    notes_rate: float = 0.085
    fee_pct: float = 0.02
    fee_years: int = 7
    revolver_cap: float = 1500.0
    rev_spread: float = 0.04
    rev_floor: float = 0.01
    libor: list = field(default_factory=lambda: [0.015, 0.017, 0.019, 0.021, 0.024])
    pref_amount: float = 600.0
    issue_price: float = 12.0          # preferred conversion price
    common_price: float = None         # price new common is issued at; None = issue_price
    pik: float = 0.08
    mgmt_options: float = 10.0
    mgmt_strike: float = 12.0
    # add-on
    addon: bool = True
    cust0: float = 5.0          # thousands
    cust_add: float = 5.0
    rev_per_cust: float = 25.0  # $ thousands, so revenue in $m = customers(k) x rev/cust(k) / 1000 x 1000
    rpc_growth: float = 0.0     # yearly growth in revenue per customer
    addon_gm: float = 0.70
    addon_sga: float = 0.10
    addon_rnd: float = 0.10
    acq_year: int = 3           # 1 = 2021, so 3 = start of 2023
    acq_mult: float = 8.0
    years: int = 5
    close_date: str = "2020-12-31"
    acq_draw_full_year: bool = False
    options_in_price: bool = True


def tsm(n, k, p):
    return max(n - n * k / p, 0.0) if p > k else 0.0


def solve5(c: Case5):
    n = c.years
    offer = c.price * (1 + c.premium)
    fdso = sum(c.classes) + sum(tsm(m, k, offer) for m, k in c.dilutive)
    eq_value = offer * fdso
    ev = eq_value - c.cash0 + c.debt0
    ebitda0 = c.rev0 * (c.gm - c.sga - c.rnd)
    bank0, notes0 = c.bank_x * ebitda0, c.notes_x * ebitda0
    fees = c.fee_pct * (bank0 + notes0)
    uses = eq_value + (c.debt0 - c.cash0) + c.min_cash + fees + c.txn_exp
    common_inv = uses - bank0 - notes0 - c.pref_amount
    conv_shares = c.pref_amount / c.issue_price
    common_shares = common_inv / (c.common_price or c.issue_price)
    amort = fees / c.fee_years

    base_rev = [c.rev0 * (1 + c.growth) ** t for t in range(n + 1)]
    a_rev = [(c.cust0 + c.cust_add * t) * c.rev_per_cust * (1 + c.rpc_growth) ** t for t in range(n + 1)]   # $m: k customers x $k
    a_ebitda = [r * (c.addon_gm - c.addon_sga - c.addon_rnd) for r in a_rev]
    acq_value = c.acq_mult * a_ebitda[c.acq_year - 1] if c.addon else 0.0

    rv, bk, nt, cash = 0.0, bank0, notes0, c.min_cash
    rows = []
    for t in range(1, n + 1):
        L = c.libor[t - 1]
        r_rev, r_bank = max(L, c.rev_floor) + c.rev_spread, max(L, c.bank_floor) + c.bank_spread
        owned = c.addon and t >= c.acq_year
        acq = acq_value if (c.addon and t == c.acq_year) else 0.0
        jan1_gap = max(acq - (c.revolver_cap - rv) - (cash - c.min_cash), 0.0) if acq else 0.0
        rev_t = base_rev[t] + (a_rev[t] if owned else 0.0)
        gp = base_rev[t] * c.gm + (a_rev[t] * c.addon_gm if owned else 0.0)
        opex = base_rev[t] * (c.sga + c.rnd) + (a_rev[t] * (c.addon_sga + c.addon_rnd) if owned else 0.0)
        ebitda = gp - opex
        da, capex, nwc = (p * base_rev[t] for p in (c.da_pct, c.capex_pct, c.nwc_pct))
        d_rv = d_bk = d_nt = 0.0   # repayment (+) or draw (-) for revolver; repayments for bank / notes
        end_cash = cash
        for _ in range(500):
            if c.acq_draw_full_year and acq:
                # acquisition draw sits on the revolver all year; only the rest of the movement is averaged
                draw0 = min(max(acq - (cash - c.min_cash), 0.0), c.revolver_cap - rv)
                rv_avg = rv + draw0 - (d_rv + draw0) / 2
            else:
                rv_avg = rv - d_rv / 2
            interest = r_rev * rv_avg + r_bank * (bk - d_bk / 2) + c.notes_rate * (nt - d_nt / 2)
            cash_inc = c.cash_rate * (cash + end_cash) / 2
            ebt = ebitda - da - interest - amort + cash_inc
            ni = ebt * (1 - c.tax)
            fcf = ni + da + amort - acq - capex - nwc
            avail = cash + fcf - c.min_cash
            if avail >= 0:
                new_rv = min(rv, avail)
            else:
                new_rv = -min(-avail, c.revolver_cap - rv)
            left = avail - new_rv
            new_bk = min(bk, max(left, 0.0))
            left -= new_bk
            new_nt = min(nt, max(left, 0.0))
            left -= new_nt
            new_cash = c.min_cash + left
            if abs(new_rv - d_rv) + abs(new_bk - d_bk) + abs(new_nt - d_nt) + abs(new_cash - end_cash) < 1e-11:
                break
            d_rv, d_bk, d_nt, end_cash = new_rv, new_bk, new_nt, new_cash
        rv, bk, nt, cash = rv - d_rv, bk - d_bk, nt - d_nt, end_cash
        net_debt = rv + bk + nt - cash
        exit_ev = c.exit_mult * ebitda
        eq = exit_ev - net_debt
        accrued = c.pref_amount * (1 + c.pik) ** t
        # implied price if preferred converts: E = P*(common + conv + options) - strike*options  (TSM, options ITM)
        base_sh = common_shares + conv_shares
        if c.options_in_price:
            p = (eq + c.mgmt_options * c.mgmt_strike) / (base_sh + c.mgmt_options)
            if p <= c.mgmt_strike:
                p = eq / base_sh
            opt_sh = tsm(c.mgmt_options, c.mgmt_strike, p)
        else:
            p, opt_sh = eq / base_sh, 0.0
        conv_value = conv_shares * p
        pref_value = max(accrued, conv_value)
        if conv_value >= accrued:
            common_px, common_opt = p, opt_sh
        else:  # preferred takes its accrued value; common and options share what is left
            rest = eq - accrued
            common_px = (rest + c.mgmt_options * c.mgmt_strike) / (common_shares + c.mgmt_options) if c.options_in_price else rest / common_shares
            if not c.options_in_price or common_px <= c.mgmt_strike:
                common_px = rest / common_shares
            common_opt = tsm(c.mgmt_options, c.mgmt_strike, common_px) if c.options_in_price else 0.0
        common_value = common_shares * common_px
        options_value = common_opt * common_px
        rows.append(dict(year=2020 + t, revenue=rev_t, ebitda=ebitda, addon_ebitda=a_ebitda[t] if owned else 0.0,
                         acquisition=acq, interest=interest, cash_interest=cash_inc, taxes=ebt * c.tax, net_income=ni,
                         fcf=fcf, revolver=rv, bank=bk, notes=nt, cash=cash, funding_gap=max(c.min_cash - cash, 0.0), jan1_gap=jan1_gap, net_debt=net_debt, exit_ev=exit_ev,
                         equity=eq, accrued_pref=accrued, implied_price=p, conv_value=conv_value,
                         pref_value=pref_value, converts=conv_value > accrued, common_value=common_value,
                         common_price=common_px, options_value=options_value))
    d0 = dt.date.fromisoformat(c.close_date)
    for r in rows:
        t = r["year"] - 2020
        days = (d0.replace(year=d0.year + t) - d0).days
        r["pref_mom"] = r["pref_value"] / c.pref_amount
        r["pref_irr"] = r["pref_mom"] ** (1 / t) - 1
        r["pref_xirr"] = r["pref_mom"] ** (365 / days) - 1
        r["common_mom"] = r["common_value"] / common_inv
        r["common_irr"] = r["common_mom"] ** (1 / t) - 1
        r["common_xirr"] = r["common_mom"] ** (365 / days) - 1
    return dict(offer=offer, fdso=fdso, equity_value=eq_value, ev=ev, ev_ltm=ev / ebitda0, bank0=bank0, notes0=notes0,
                fees=fees, total_uses=uses, common_investment=common_inv, conv_shares=conv_shares,
                common_shares=common_shares, acq_value=acq_value, rows=rows)


if __name__ == "__main__":
    import sys
    s = solve5(Case5(acq_draw_full_year="--full" in sys.argv))
    for k in ("offer", "fdso", "equity_value", "ev", "ev_ltm", "bank0", "notes0", "fees", "total_uses",
              "common_investment", "conv_shares", "common_shares", "acq_value"):
        print(f"{k:18} {s[k]:10.3f}")
    print("\nyear  EBITDA  interest cashInt  NI      FCF      revolver bank     notes   cash   equity   price  pref    conv? prefIRR prefXIRR commonIRR")
    for r in s["rows"]:
        print(f"{r['year']} {r['ebitda']:7.1f} {r['interest']:8.2f} {r['cash_interest']:6.2f} {r['net_income']:7.2f} {r['fcf']:8.2f} "
              f"{r['revolver']:8.2f} {r['bank']:8.2f} {r['notes']:7.2f} {r['cash']:6.1f} {r['equity']:8.1f} {r['implied_price']:6.2f} "
              f"{r['pref_value']:7.1f} {str(r['converts']):5} {r['pref_irr']:7.2%} {r['pref_xirr']:7.2%} {r['common_irr']:7.2%}")
    r = s["rows"][-1]
    print(f"\n5-year: preferred IRR {r['pref_irr']:.2%} (XIRR {r['pref_xirr']:.2%}), MoM {r['pref_mom']:.2f}x;"
          f" common IRR {r['common_irr']:.2%}, MoM {r['common_mom']:.2f}x")
