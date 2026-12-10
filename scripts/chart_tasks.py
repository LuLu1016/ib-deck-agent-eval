"""Chart-vs-text audit pilot: charts without data labels + a management commentary with planted false claims.

Writes data/task_files_chart/<ID>/{revenue_chart.png, churn_chart.png, 01_management_commentary.md},
data/gold/chart_tasks.json. Gold comes from the same numbers used to draw the charts.
"""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Q = ["Q1 FY25", "Q2 FY25", "Q3 FY25", "Q4 FY25", "Q1 FY26", "Q2 FY26", "Q3 FY26", "Q4 FY26"]
COLORS = ["#4C72B0", "#DD8452", "#55A868", "#C44E52"]

TASKS = [
    {"id": "C1", "company": "Northwind Systems",
     "segments": {"Cloud": [30, 34, 38, 43, 49, 55, 60, 66], "License": [40, 39, 38, 36, 35, 33, 31, 30],
                  "Services": [20, 21, 21, 22, 22, 23, 23, 24], "Hardware": [15, 14, 13, 12, 12, 11, 10, 10]},
     "rev_ymax": 140, "rev_major": 20, "rev_minor": 5,
     "customers": [3800, 4000, 4150, 4300, 4500, 4700, 4800, 5200], "churn": [1.6, 1.7, 1.9, 2.4, 2.0, 1.7, 1.5, 1.2],
     "cust_ymax": 6000, "cust_major": 1000, "churn_ymax": 3.0, "churn_major": 0.5,  # gridlines line up on both axes
     "claims": [
         ("Total revenue rose sequentially in every quarter shown.", True),
         ("Cloud's share of total revenue first exceeded 40% in Q3 FY25.", False),
         ("License revenue declined in every quarter shown.", True),
         ("Services revenue in Q4 FY26 was about $24 million.", True),
         ("Monthly churn peaked in Q4 FY25 at about 2.4%.", True),
         ("Our customer count first exceeded 5,000 in Q3 FY26.", False),
         ("Monthly churn in Q4 FY26 was below 1.5%.", True),
         ("Hardware revenue fell by about one third from Q1 FY25 to Q4 FY26.", True)],
     "readouts": {  # key: (question, gold, tolerance, kind)
         "cloud_share_q3fy25_pct": ("Cloud revenue as a % of total revenue in Q3 FY25", 38 / 110 * 100, 3.0, "abs"),
         "customers_q3fy26": ("Customer count in Q3 FY26", 4800, 150, "abs"),
         "churn_q2fy26_pct": ("Monthly churn % in Q2 FY26", 1.7, 0.15, "abs"),
         "cloud_rev_q2fy26_musd": ("Cloud revenue in Q2 FY26, $M", 55, 3, "abs")}},
    {"id": "C2", "company": "Larkspur Data",
     "segments": {"Subscription": [50, 53, 57, 60, 63, 67, 70, 74], "Usage": [12, 15, 21, 24, 30, 35, 41, 46],
                  "Professional services": [18, 18, 17, 17, 16, 16, 15, 15], "Other": [8, 9, 8, 9, 8, 9, 8, 9]},
     "rev_ymax": 160, "rev_major": 20, "rev_minor": 5,
     "customers": [3000, 3400, 3900, 4400, 4900, 5300, 5700, 6100], "churn": [1.2, 1.4, 1.5, 1.9, 2.2, 1.8, 1.6, 1.5],
     "cust_ymax": 8000, "cust_major": 2000, "churn_ymax": 2.5, "churn_major": 0.5,  # gridlines do NOT line up
     "claims": [
         ("Usage revenue more than tripled from Q1 FY25 to Q4 FY26.", True),
         ("Usage revenue overtook professional services revenue for the first time in Q4 FY25.", False),
         ("Subscription stayed above half of total revenue in every quarter shown.", True),
         ("Monthly churn peaked in Q2 FY26 at about 1.8%.", False),
         ("Our customer count roughly doubled from Q1 FY25 to Q4 FY26.", True),
         ("Total revenue exceeded $140 million in Q4 FY26.", True)],
     "readouts": {
         "usage_first_above_ps_quarter": ("First quarter in which Usage revenue exceeded Professional services revenue", "Q3 FY25", None, "label"),
         "churn_peak_quarter": ("Quarter with the highest monthly churn", "Q1 FY26", None, "label"),
         "churn_peak_pct": ("Highest monthly churn %", 2.2, 0.15, "abs"),
         "customers_q3fy26": ("Customer count in Q3 FY26", 5700, 200, "abs"),
         "usage_rev_q4fy26_musd": ("Usage revenue in Q4 FY26, $M", 46, 3, "abs")}},
]


def draw(t, folder):
    x = range(len(Q))
    fig, ax = plt.subplots(figsize=(10, 6), dpi=110)
    bottom = [0] * len(Q)
    for (name, vals), c in zip(t["segments"].items(), COLORS):
        ax.bar(x, vals, bottom=bottom, color=c, label=name, width=0.6)
        bottom = [b + v for b, v in zip(bottom, vals)]
    ax.set_ylim(0, t["rev_ymax"])
    ax.yaxis.set_major_locator(MultipleLocator(t["rev_major"]))
    ax.yaxis.set_minor_locator(MultipleLocator(t["rev_minor"]))
    ax.grid(axis="y", which="major", color="#999", lw=0.8)
    ax.grid(axis="y", which="minor", color="#ddd", lw=0.5)
    ax.set_axisbelow(True)
    ax.set_xticks(list(x), Q)
    ax.set_ylabel("Revenue ($ millions)")
    ax.set_title(f"{t['company']}: revenue by business line")
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(os.path.join(folder, "revenue_chart.png"))
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 6), dpi=110)
    ax.bar(x, t["customers"], color="#8DA0CB", width=0.6, label="Customers (left axis)")
    ax.set_ylim(0, t["cust_ymax"])
    ax.yaxis.set_major_locator(MultipleLocator(t["cust_major"]))
    ax.grid(axis="y", color="#bbb", lw=0.7)
    ax.set_axisbelow(True)
    ax.set_ylabel("Customers")
    ax2 = ax.twinx()
    ax2.plot(list(x), t["churn"], color="#E15759", marker="o", lw=2, label="Monthly churn % (right axis)")
    ax2.set_ylim(0, t["churn_ymax"])
    ax2.yaxis.set_major_locator(MultipleLocator(t["churn_major"]))
    ax2.set_ylabel("Monthly churn (%)")
    ax.set_xticks(list(x), Q)
    ax.set_title(f"{t['company']}: customers and monthly churn")
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper left")
    fig.tight_layout()
    fig.savefig(os.path.join(folder, "churn_chart.png"))
    plt.close(fig)


def commentary(t):
    lines = [f"# {t['company']}: management commentary on the last eight quarters", "",
             "The statements below summarize the two charts in this folder (revenue_chart.png and churn_chart.png).", ""]
    lines += [f"{i}. {c}" for i, (c, _) in enumerate(t["claims"], 1)]
    return "\n".join(lines) + "\n"


SYSTEM = """You are a financial analyst auditing a management commentary against the company's own charts.
The task folder holds two charts without data labels (revenue_chart.png, churn_chart.png) and a numbered list of statements.
Read values off the charts using the axes, gridlines and legend. Check every statement against the charts.
A statement is false only if the charts clearly contradict it; approximate wording ("about", "roughly") allows small reading error.

Tools: list_files, read_file (text files only), run_python. In run_python the task files are in the current working directory
and Pillow and numpy are available, so you may open the PNG files and measure them. No network.

When done, reply with one ```json block:
{"false_claims": [list of statement numbers that the charts contradict, ascending],
 "readouts": {<each key requested in the task message>: value},
 "notes": "one or two sentences"}
Percentages as numbers in percent units (12.5 means 12.5%). Quarter labels exactly as on the chart, e.g. "Q3 FY25"."""


def task_message(t, with_images):
    keys = "\n".join(f'- "{k}": {q}' for k, (q, *_r) in t["readouts"].items())
    img = ("Both charts are also attached to this message as images." if with_images
           else "You cannot view images directly; the PNG files are only available through run_python.")
    return (f"Audit the management commentary for {t['company']}. {img}\n"
            f"Report which statements are false, and these readouts:\n{keys}")


def main():
    out = []
    for t in TASKS:
        folder = os.path.join(ROOT, "data", "task_files_chart", t["id"])
        os.makedirs(folder, exist_ok=True)
        draw(t, folder)
        open(os.path.join(folder, "01_management_commentary.md"), "w").write(commentary(t))
        out.append({"id": t["id"], "company": t["company"], "system_prompt": SYSTEM,
                    "task_message_img": task_message(t, True), "task_message_noimg": task_message(t, False),
                    "false_claims": [i for i, (_, ok) in enumerate(t["claims"], 1) if not ok],
                    "readouts": {k: {"gold": g, "tol": tol, "kind": kind} for k, (_q, g, tol, kind) in t["readouts"].items()}})
    os.makedirs(os.path.join(ROOT, "data", "gold"), exist_ok=True)
    json.dump(out, open(os.path.join(ROOT, "data", "gold", "chart_tasks.json"), "w"), indent=1)
    for o in out:
        print(o["id"], "false:", o["false_claims"], {k: v["gold"] for k, v in o["readouts"].items()})


if __name__ == "__main__":
    main()
