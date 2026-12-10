"""Compute gold answers (and intermediates) from data/gold/inputs.json using config/policy.json rules."""
import json
from pathlib import Path
R = Path(__file__).resolve().parent.parent
PREMIUM = 1.5

def compute(c):
    offer = round(c["period_close"] * PREMIUM, 4)
    basic = c["basic_shares"]["value"]
    opt = sum(r["n"] * (offer - r["strike"]) / offer for r in c["option_rows"] if r["strike"] < offer)
    rsu = sum(r["n"] for r in c["rsu_psu"])
    conv = 0.0
    for s in c["converts"]:
        C = 1000 / s["rate_per_1000"] if s.get("rate_per_1000") else s["conversion_price"]
        if offer > C:
            conv += s["principal"] / C - s["principal"] / offer
    debt = sum(s["principal"] for s in c["converts"]) + sum(d["principal"] for d in c["other_debt"])
    cash = c["cash"] + c["st_investments"]
    fd = basic + opt + rsu + conv
    ev = offer * fd + debt + c["preferred"] + c["nci"] - cash
    m = lambda x, d: round(x / 1e6, d)
    return {"offer_price": round(offer, 2), "basic_shares_m": m(basic, 3), "option_dilution_m": m(opt, 3),
            "rsu_dilution_m": m(rsu, 3), "convert_dilution_m": m(conv, 3), "fully_diluted_shares_m": m(fd, 3),
            "total_debt_musd": m(debt, 2), "cash_and_sti_musd": m(cash, 2), "ev_musd": m(ev, 2)}

if __name__ == "__main__":
    inp = json.loads((R / "data/gold/inputs.json").read_text())
    gold = {tk: compute(c) for tk, c in inp.items()}
    (R / "data/gold/gold.json").write_text(json.dumps(gold, indent=1))
    for tk, g in gold.items():
        print(tk, g)
