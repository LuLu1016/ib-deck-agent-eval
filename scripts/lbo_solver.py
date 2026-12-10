"""Paper LBO solver (standard 'Level 1' structure). Used to build Level 5 gold answers.

Conventions (from the standard template):
  entry EV = entry multiple x next-fiscal-year (NFY) EBITDA; equity value = EV - existing debt + existing cash
  uses = purchase equity + refinancing net debt (debt - cash) + cash to B/S + financing fees + transaction expenses
  sources = bank debt + senior notes (multiples of leverageable EBITDA) + sponsor equity (plug)
  interest on average balance (circular, solved by iteration); floating rate = max(LIBOR, floor) + spread
  financing fees amortized straight-line, tax-deductible, added back as non-cash
  cash sweep: all cash above minimum cash repays revolver, then bank debt, then senior notes
  exit at end of year N at exit multiple x NFY EBITDA; equity = EV - (debt - cash)
"""
import datetime as dt
from dataclasses import dataclass, field


@dataclass
class Case:
    rev0: float = 1000.0
    growth: float = 0.10
    margin: float = 0.10
    da_pct: float = 0.02
    capex_pct: float = 0.02
    nwc_pct: float = 0.01
    debt0: float = 200.0
    cash0: float = 25.0
    entry_mult: float = 10.0
    exit_mult: float = 10.0
    min_cash: float = 5.0
    txn_exp: float = 10.0
    tax: float = 0.38
    revolver_cap: float = 100.0
    rev_spread: float = 0.04
    rev_floor: float = 0.01
    bank_x: float = 4.0
    bank_spread: float = 0.04
    bank_floor: float = 0.01
    notes_x: float = 2.0
    notes_rate: float = 0.085
    fee_pct: float = 0.02
    fee_years: int = 7
    libor: list = field(default_factory=lambda: [0.015, 0.017, 0.019, 0.021, 0.024])
    years: int = 5
    close_date: str = "2020-12-31"


def solve(c: Case):
    n = c.years
    rev = [c.rev0 * (1 + c.growth) ** t for t in range(n + 2)]
    ebitda = [r * c.margin for r in rev]
    entry_ev = c.entry_mult * ebitda[1]
    equity_value = entry_ev - c.debt0 + c.cash0
    bank0, notes0 = c.bank_x * ebitda[0], c.notes_x * ebitda[0]
    fees = c.fee_pct * (bank0 + notes0)
    uses = equity_value + (c.debt0 - c.cash0) + c.min_cash + fees + c.txn_exp
    sponsor = uses - bank0 - notes0
    amort = fees / c.fee_years

    rv, bk, nt, cash = 0.0, bank0, notes0, c.min_cash
    rows = []
    for t in range(1, n + 1):
        L = c.libor[t - 1]
        r_rev, r_bank = max(L, c.rev_floor) + c.rev_spread, max(L, c.bank_floor) + c.bank_spread
        da, capex, nwc = c.da_pct * rev[t], c.capex_pct * rev[t], c.nwc_pct * rev[t]
        pay_rv = pay_bk = pay_nt = 0.0
        for _ in range(200):  # iterate the average-balance circularity
            interest = r_rev * (rv - pay_rv / 2) + r_bank * (bk - pay_bk / 2) + c.notes_rate * (nt - pay_nt / 2)
            ebt = ebitda[t] - da - interest - amort
            ni = ebt * (1 - c.tax)
            fcf = ni + da + amort - capex - nwc
            avail = cash + fcf - c.min_cash
            new_rv = min(rv, avail) if avail > 0 else -min(-avail, c.revolver_cap - rv)
            left = avail - new_rv
            new_bk = min(bk, max(left, 0))
            left -= new_bk
            new_nt = min(nt, max(left, 0))
            if abs(new_rv - pay_rv) + abs(new_bk - pay_bk) + abs(new_nt - pay_nt) < 1e-10:
                break
            pay_rv, pay_bk, pay_nt = new_rv, new_bk, new_nt
        left -= new_nt
        rv, bk, nt = rv - pay_rv, bk - pay_bk, nt - pay_nt
        cash = c.min_cash + max(left, 0)
        rows.append(dict(year=t, revenue=rev[t], ebitda=ebitda[t], interest=interest, taxes=ebt * c.tax, net_income=ni,
                         fcf=fcf, revolver=rv, bank=bk, notes=nt, cash=cash))
    exit_ev = c.exit_mult * ebitda[n + 1]
    exit_eq = exit_ev - (rv + bk + nt - cash)
    mom = exit_eq / sponsor
    irr = mom ** (1 / n) - 1
    d0 = dt.date.fromisoformat(c.close_date)
    days = (d0.replace(year=d0.year + n) - d0).days
    irr_xirr = mom ** (365 / days) - 1  # Excel XIRR convention (actual days / 365); answer key uses this
    return dict(irr_xirr=irr_xirr, entry_ev=entry_ev, purchase_equity=equity_value, bank0=bank0, notes0=notes0, fees=fees, total_uses=uses,
                sponsor_equity=sponsor, rows=rows, exit_ev=exit_ev, exit_net_debt=rv + bk + nt - cash, exit_equity=exit_eq,
                irr=irr, mom=mom)


if __name__ == "__main__":
    s = solve(Case())
    for k in ("entry_ev", "purchase_equity", "bank0", "notes0", "fees", "total_uses", "sponsor_equity", "exit_ev", "exit_net_debt", "exit_equity"):
        print(f"{k:16} {s[k]:10.2f}")
    print(f"{'IRR (XIRR)':16} {s['irr_xirr']:10.2%}")
    print(f"{'IRR':16} {s['irr']:10.2%}\n{'MoM':16} {s['mom']:10.2f}x")
    print("year  interest  taxes   NI      FCF     bank     notes   cash")
    for r in s["rows"]:
        print(f"{r['year']:4} {r['interest']:8.2f} {r['taxes']:7.2f} {r['net_income']:7.2f} {r['fcf']:7.2f} {r['bank']:8.2f} {r['notes']:8.2f} {r['cash']:6.2f}")
